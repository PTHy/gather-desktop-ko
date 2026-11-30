#!/usr/bin/env python3
import argparse
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile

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

def official(app):
    p = plistlib.loads((app / INFO).read_bytes())
    if p['CFBundleShortVersionString'] != VERSION or digest(app / ARCHIVE) != HASH:
        raise ValueError('지원하지 않는 버전 또는 ASAR입니다. 업데이트된 빌드를 검토해야 합니다.')
    verify(app)
    run('codesign', '--verify', '--all-architectures', '-R=' + REQUIREMENT, app)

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
    (dest / INFO).write_bytes(plistlib.dumps(p))
    run('codesign', '--force', '--sign', '-', '--options', 'runtime', '--entitlements', ent, dest)
    verify(dest)
    run(sys.executable, ROOT/'tools/verify-bundle.py', src, dest, mode)

def check_closed(app):
    paths = run('ps', '-axo', 'comm=').decode().splitlines()
    for line in paths:
        path = line.strip()
        if path.startswith(str(app) + '/') or (app == OFFICIAL and '/AppTranslocation/' in path and '/GatherV2.app/Contents/' in path):
            raise ValueError('대상 앱이 실행 중입니다. 사용자가 종료한 뒤 다시 실행하세요.')

def swap(left, right):
    lib = ctypes.CDLL(None, use_errno=True)
    if lib.renameatx_np(-2, os.fsencode(left), -2, os.fsencode(right), 2):
        raise OSError(ctypes.get_errno(), '원자적 앱 교환 실패')

def publish_new(source, target):
    lib = ctypes.CDLL(None, use_errno=True)
    if lib.renameatx_np(-2, os.fsencode(source), -2, os.fsencode(target), 4):
        raise OSError(ctypes.get_errno(), '기존 출력 경로가 있거나 이동할 수 없습니다')

def transact(command, app, state, validate=identity):
    backup, receipt = state/'original.bundle', state/'installed.json'
    check_closed(app)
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
        if command == 'upgrade' and before[str(ARCHIVE)] != LEGACY_HASH:
            raise ValueError('이전 영어 사전 교체 방식의 설치본만 마이그레이션할 수 있습니다.')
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
                  'upgrade' if command == 'upgrade' else 'production')
            if not backup.exists():
                temp_backup = work/'original.bundle'
                copy(app, temp_backup)
                official(temp_backup)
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
        swap(app, stage)
        try:
            if validate(app) != after:
                raise ValueError('교환 후 검증 실패')
        except BaseException as validation_error:
            try:
                swap(app, stage)
            except BaseException as rollback_error:
                retain_stage = True
                raise OSError(
                    f'교환 후 검증 및 원상 복구 실패. 현재 대상: {app}. '
                    f'보존한 이전 앱: {stage}. 복구 오류: {rollback_error}'
                ) from validation_error
            raise
        if command == 'upgrade':
            pending.replace(receipt)
    finally:
        if not retain_stage:
            shutil.rmtree(work)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['preview','install','restore','reapply','upgrade','check'])
    parser.add_argument('--app', type=Path, default=OFFICIAL)
    parser.add_argument('--output', type=Path, default=ROOT/'dist/Gather Korean Preview.app')
    args = parser.parse_args()
    if args.app.is_symlink():
        raise ValueError('앱 심볼릭 링크는 지원하지 않습니다.')
    app = args.app.resolve(strict=True)
    if args.command == 'check':
        official(app)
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
        if app.name != 'GatherV2.app':
            raise ValueError('대상 이름은 GatherV2.app이어야 합니다.')
        check_closed(app)
        state = app.parent/'.gather-desktop-ko'
        state.mkdir(mode=0o700, exist_ok=True)
        if state.is_symlink() or state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
            raise ValueError('백업 디렉터리 소유권 또는 접근 권한 오류')
        with (state/'lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            transact(args.command, app, state)
    print(args.command + ' 검증 완료')

if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError) as error:
        sys.exit(str(error))
