#!/usr/bin/env python3
import argparse
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
OFFICIAL = Path('/Applications/GatherV2.app')
ARCHIVE = Path('Contents/Resources/app.asar')
INFO = Path('Contents/Info.plist')
VERSION = '0.70.4'
LEGACY_HASH = '183257a10c45bc096cc8faa73e51d1c4b13ce5c611b8b8b95acdbacb1c47640e'
HASH = 'eeb0773bf29b091b3470ef1a8057de982ccdcaed728851ab5c2cd7b3468e5dfd'
REQUIREMENT = 'anchor apple generic and identifier "com.gather.GatherV2" and certificate leaf[subject.OU] = "W28UKP642P"'

def run(*args):
    return subprocess.check_output(list(map(str, args)))

def verify(app):
    run('codesign', '--verify', '--deep', '--strict', '--all-architectures', app)

def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()

def verify_publisher(app):
    verify(app)
    run('codesign', '--verify', '--all-architectures', '-R=' + REQUIREMENT, app)

def official(app):
    p = plistlib.loads((app / INFO).read_bytes())
    with (app/'Contents/MacOS/GatherV2').open('rb') as executable:
        header = executable.read(8)
        arch_size = {bytes.fromhex('cafebabe'): 20, bytes.fromhex('cafebabf'): 32}.get(header[:4])
        arches = set()
        if arch_size and int.from_bytes(header[4:], 'big') == 2:
            for _ in range(2):
                arches.add(int.from_bytes(executable.read(arch_size)[:4], 'big'))
    if arches != {0x01000007, 0x0100000C}:  # Mach-O CPU_TYPE_X86_64 and CPU_TYPE_ARM64
        raise ValueError('arm64와 x86_64가 함께 들어 있는 Gather universal 배포본만 지원합니다.')
    if p['CFBundleShortVersionString'] != VERSION or digest(app / ARCHIVE) != HASH:
        raise ValueError('지원하지 않는 버전 또는 ASAR입니다. 업데이트된 빌드를 검토해야 합니다.')
    verify_publisher(app)

def identity(app):
    verify(app)
    return {k: digest(app / k) for k in map(str, [ARCHIVE, INFO, Path('Contents/MacOS/GatherV2'), Path('Contents/_CodeSignature/CodeResources')])}

def copy(src, dest):
    # APFS clone, with independent inodes and original bundle attributes.
    run('cp', '-cRp', src, dest)

def build(src, dest, work, mode):
    official(src)
    copy(src, dest)
    official(dest)
    ent = work / 'original.plist'
    ent.write_bytes(run('codesign', '-d', '--entitlements', ':-', dest))
    generated = work / 'app.asar'
    header = run('node', ROOT/'tools/archive.mjs', dest/ARCHIVE, generated, work/'source', mode).decode().strip()
    shutil.copyfile(generated, dest / ARCHIVE)
    p = plistlib.loads((dest / INFO).read_bytes())
    p['ElectronAsarIntegrity']['Resources/app.asar']['hash'] = header
    if mode == 'preview':
        p.update(CFBundleIdentifier='com.gather.GatherV2.KoreanPreviewIsolated', CFBundleDisplayName='Gather Korean Preview', LSUIElement=True)
        p.pop('CFBundleURLTypes', None)
    else:
        p.update(CFBundleName='Gather', CFBundleDisplayName='Gather')
    (dest / INFO).write_bytes(plistlib.dumps(p))
    run('codesign', '--force', '--sign', '-', '--options', 'runtime', '--entitlements', ent, dest)
    verify(dest)
    run(sys.executable, ROOT/'tools/verify-bundle.py', src, dest, mode)

def check_closed(app):
    paths = run('ps', '-axo', 'comm=').decode().splitlines()
    for line in paths:
        path = line.strip()
        if path.startswith(str(app) + '/') or (app.parent == OFFICIAL.parent and '/AppTranslocation/' in path and any(
                f'/{name}/Contents/' in path for name in ('GatherV2.app', 'Gather.app'))):
            raise ValueError('대상 앱이 실행 중입니다. 사용자가 종료한 뒤 다시 실행하세요.')

def swap(left, right):
    lib = ctypes.CDLL(None, use_errno=True)
    if lib.renameatx_np(-2, os.fsencode(left), -2, os.fsencode(right), 2):
        raise OSError(ctypes.get_errno(), '원자적 앱 교환 실패')

def publish_new(source, target):
    lib = ctypes.CDLL(None, use_errno=True)
    if lib.renameatx_np(-2, os.fsencode(source), -2, os.fsencode(target), 4):
        raise OSError(ctypes.get_errno(), '기존 출력 경로가 있거나 이동할 수 없습니다')

def locate(requested):
    if requested.name not in ('GatherV2.app', 'Gather.app'):
        raise ValueError('GatherV2.app 또는 Gather.app 경로를 지정하세요.')
    candidates = [requested.parent / name for name in ('GatherV2.app', 'Gather.app')]
    found = [path for path in candidates if os.path.lexists(path)]
    if len(found) != 1 or found[0].is_symlink():
        raise ValueError(f'{requested.parent}에서 앱 한 개를 확인해야 합니다. 두 이름이 겹치거나 앱이 없거나 심볼릭 링크입니다.')
    return found[0]

def restored_name(state):
    record = state/'original-name.json'
    if not record.exists():
        return OFFICIAL.name
    name = json.loads(record.read_text())
    if name not in (OFFICIAL.name, 'Gather.app'):
        raise ValueError('백업에 기록된 원래 앱 이름을 확인할 수 없습니다.')
    return name

def reconcile(app, state):
    journal = state/'move-pending.json'
    if not journal.exists():
        return None
    data = json.loads(journal.read_text())
    destination = app.with_name(restored_name(state) if data['command'] == 'restore' else 'Gather.app')
    current = identity(app)
    if current == data['after']:
        if app != destination:
            check_closed(app)
            publish_new(app, destination)
        pending = state/'upgrade-pending.json'
        if data['command'] == 'upgrade' and pending.exists():
            pending.replace(state/'installed.json')
        journal.unlink()
        return data['command']
    if current != data['before']:
        raise ValueError('중단된 작업의 서명 기록과 앱이 일치하지 않습니다. 백업과 기록을 보존합니다.')
    journal.unlink()
    return 'retry-install' if data['command'] == 'install' else None

def needs_upgrade(app):
    return app.name != 'Gather.app' or plistlib.loads((app/INFO).read_bytes()).get('CFBundleDisplayName') != 'Gather'

def previous_version(app, backup):
    if backup.is_symlink():
        raise ValueError('백업 심볼릭 링크는 지원하지 않습니다.')
    verify_publisher(backup)
    version = plistlib.loads((backup/INFO).read_bytes())['CFBundleShortVersionString']
    if not re.fullmatch(r'[0-9]+(?:[.][0-9]+){2}', version):
        raise ValueError('공식 백업의 버전을 읽을 수 없습니다.')
    if tuple(map(int, version.split('.'))) > tuple(map(int, VERSION.split('.'))):
        raise ValueError('백업 버전이 현재 앱보다 높습니다.')
    if version == VERSION and digest(backup/ARCHIVE) == digest(app/ARCHIVE):
        return None
    return version

def archive_backup(app, state):
    official(app)
    if any((state/name).exists() for name in ('move-pending.json', 'upgrade-pending.json')):
        raise ValueError('중단된 설치 기록이 있습니다. 해당 패치 버전에서 상태를 확인하세요.')
    backup = state/'original.bundle'
    version = previous_version(app, backup)
    if version is None:
        if identity(backup) != identity(app):
            raise ValueError('현재 공식 앱과 백업의 신원이 다릅니다.')
        raise ValueError('같은 빌드의 공식 백업입니다. reapply를 사용하세요.')
    receipt = json.loads((state/'installed.json').read_text())
    if not isinstance(receipt, dict) or receipt.keys() != identity(app).keys() or not all(
            isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) for value in receipt.values()):
        raise ValueError('이전 설치 기록을 확인할 수 없습니다.')
    archive = state.with_name(f'{state.name}-archive-{version}-{uuid.uuid4().hex[:10]}')
    publish_new(state, archive)
    print(f'이전 버전 백업과 설치 기록을 보관했습니다: {archive}')

def status(app, state):
    print(app)
    if (state/'move-pending.json').exists():
        command = json.loads((state/'move-pending.json').read_text())['command']
        print(f'중단된 작업: {command}. Gather를 종료하고 같은 명령을 다시 실행하세요.')
        return
    current = identity(app)
    receipt = state/'installed.json'
    backup = state/'original.bundle'
    if receipt.exists() and current == json.loads(receipt.read_text()):
        if not backup.exists():
            raise ValueError('설치 기록의 공식 앱 백업이 없습니다.')
        official(backup)
        print('패치 설치됨. ' + ('Gather 이름으로 전환: upgrade' if needs_upgrade(app) else '원복: restore'))
        return
    official(app)
    if backup.exists() and previous_version(app, backup) is not None:
        if not receipt.exists():
            raise ValueError('이전 버전 공식 백업의 설치 기록이 없습니다.')
        print('새 공식 빌드. 이전 백업을 보관한 후 새로 설치하세요: archive-backup, install')
        return
    if backup.exists() and identity(backup) != current:
        raise ValueError('현재 공식 앱과 백업의 신원이 다릅니다.')
    if receipt.exists() and not backup.exists():
        raise ValueError('설치 기록의 공식 앱 백업이 없습니다.')
    print('공식 앱. 적용 명령: ' + ('reapply' if backup.exists() else 'install'))

def transact(command, app, state, validate=identity):
    backup, receipt = state/'original.bundle', state/'installed.json'
    check_closed(app)
    destination = app.with_name(restored_name(state) if command == 'restore' else 'Gather.app')
    if app != destination and os.path.lexists(destination):
        raise ValueError(f'대상 이름이 이미 사용 중입니다: {destination}')
    pending = state/'upgrade-pending.json'
    if pending.exists():
        if identity(app) == json.loads(pending.read_text()):
            pending.replace(receipt)
        else:
            pending.unlink()
    if command in ('restore', 'upgrade'):
        official(backup)
        before = identity(app)
        if before != json.loads(receipt.read_text()):
            raise ValueError('설치 이후 앱이 변경되어 복구를 중지합니다.')
        if command == 'upgrade' and not needs_upgrade(app):
            raise ValueError('이미 Gather 이름으로 설치되어 있습니다.')
    else:
        official(app)
        before = identity(app)
        if command == 'install' and (backup.exists() or receipt.exists()):
            raise ValueError('기존 백업이 있습니다. 공식 앱을 확인한 뒤 reapply를 사용하세요.')
        if command == 'reapply':
            official(backup)
            if identity(backup) != before:
                raise ValueError('현재 공식 앱과 백업의 신원이 달라 재적용을 중지합니다.')
    work = Path(tempfile.mkdtemp(prefix='recovery-', dir=state))
    retain_stage = False
    try:
        stage = work/'GatherV2.app'
        if command == 'restore':
            copy(backup, stage)
            official(stage)
        else:
            build(backup if command == 'upgrade' else app, stage, work,
                  'upgrade' if command == 'upgrade' and before[str(ARCHIVE)] == LEGACY_HASH else 'production')
            if not backup.exists():
                temp_backup = work/'original.bundle'
                copy(app, temp_backup)
                official(temp_backup)
                name_record = state/'original-name.json'
                if name_record.exists():
                    if restored_name(state) != app.name:
                        raise ValueError('중단된 설치 기록과 현재 공식 앱의 이름이 다릅니다.')
                else:
                    name_stage = work/'original-name.json'
                    name_stage.write_text(json.dumps(app.name))
                    publish_new(name_stage, name_record)
                publish_new(temp_backup, backup)
        after = identity(stage)
        if command != 'restore':
            staged_receipt = work/'installed.json'
            staged_receipt.write_text(json.dumps(after))
            # Publish the recovery receipt before exchange so a crash leaves restore available.
            staged_receipt.replace(pending if command == 'upgrade' else receipt)
        check_closed(app)
        if identity(app) != before:
            raise ValueError('준비 중 대상 앱이 변경되었습니다.')
        journal = state/'move-pending.json'
        journal_stage = work/'move-pending.json'
        journal_stage.write_text(json.dumps(dict(command=command, before=before, after=after)))
        publish_new(journal_stage, journal)
        swap(app, stage)
        try:
            if validate(app) != after:
                raise ValueError('교환 후 검증 실패')
            if app != destination:
                publish_new(app, destination)
        except BaseException as validation_error:
            try:
                swap(app, stage)
                journal.unlink()
            except BaseException as rollback_error:
                retain_stage = True
                raise OSError(
                    f'교환 후 검증 및 원상 복구 실패. 현재 대상: {app}. '
                    f'보존한 이전 앱: {stage}. 복구 오류: {rollback_error}'
                ) from validation_error
            raise
        if command == 'upgrade':
            pending.replace(receipt)
        journal.unlink()
    finally:
        if not retain_stage:
            shutil.rmtree(work)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['preview','install','restore','reapply','upgrade','check','status','archive-backup'])
    parser.add_argument('--app', type=Path, default=OFFICIAL)
    parser.add_argument('--output', type=Path, default=ROOT/'dist/Gather Korean Preview.app')
    args = parser.parse_args()
    if args.app.is_symlink():
        raise ValueError('앱 심볼릭 링크는 지원하지 않습니다.')
    requested = args.app.parent.resolve(strict=True)/args.app.name
    if args.command == 'preview' or (args.command == 'check' and requested.name not in ('GatherV2.app', 'Gather.app')):
        app = requested.resolve(strict=True)
    else:
        app = locate(requested)
    if args.command == 'check':
        official(app)
    elif args.command == 'status':
        status(app, app.parent/'.gather-desktop-ko')
        return
    elif args.command == 'preview':
        out = args.output.absolute()
        if out.exists() or out.is_symlink() or app in out.resolve().parents:
            raise ValueError('비어 있는 별도 출력 경로를 선택하세요.')
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            work = Path(tmp)
            stage = work/'Gather Korean Preview.app'
            build(app, stage, work, 'preview')
            publish_new(stage, out)
    else:
        check_closed(app)
        state = app.parent/'.gather-desktop-ko'
        state.mkdir(mode=0o700, exist_ok=True)
        if state.is_symlink() or state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
            raise ValueError('백업 디렉터리 소유권 또는 접근 권한 오류')
        with (state/'lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if not os.path.samestat(os.fstat(lock.fileno()), (state/'lock').stat()):
                raise ValueError('다른 작업에서 설치 상태가 변경되었습니다. status를 다시 실행하세요.')
            app = locate(requested)
            if args.command == 'archive-backup':
                archive_backup(app, state)
                return
            completed = reconcile(app, state)
            if completed != args.command:
                command = 'reapply' if completed == 'retry-install' and args.command == 'install' else args.command
                transact(command, locate(requested), state)
    print(args.command + ' 검증 완료')

if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError) as error:
        sys.exit(str(error))
