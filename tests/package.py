import importlib.util
import json
import os
from unittest.mock import patch
import plistlib
from pathlib import Path
import tempfile
import subprocess

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('patcher',root/'tools/gather-ko.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
def must_fail(fn):
    try: fn()
    except (ValueError, subprocess.CalledProcessError): return
    raise AssertionError('예상한 중지 동작 누락')

def double_failure(base, command, source, installed_app):
    directory = base/command
    directory.mkdir()
    target = directory/'GatherV2.app'
    state = directory/'.gather-desktop-ko'
    state.mkdir(mode=0o700)
    p.copy(source if command == 'install' else installed_app,target)
    before = p.identity(target)
    if command == 'restore':
        p.copy(source,state/'original.bundle')
        (state/'installed.json').write_text(json.dumps(before))
    actual_swap = p.swap
    count = 0
    def fail_rollback(left,right):
        nonlocal count
        count += 1
        if count == 2:
            raise OSError('역교환 실패 주입')
        actual_swap(left,right)
    def fail_validation(_):
        raise ValueError('교환 후 검증 실패 주입')
    with patch.object(p,'swap',side_effect=fail_rollback), patch.object(
            p,'build',side_effect=lambda _src,dest,_work,_mode: p.copy(installed_app,dest)):
        try:
            p.transact(command,target,state,validate=fail_validation)
        except OSError as error:
            [retained] = state.glob('recovery-*/GatherV2.app')
            assert str(retained) in str(error) and str(target) in str(error)
            assert p.identity(retained) == before
            assert p.identity(target) != before
            assert count == 2
        else:
            raise AssertionError('이중 실패가 성공 처리됨')

def original_filename(base, official, patched):
    directory = base/'renamed-original'
    directory.mkdir()
    app = directory/'Gather.app'
    state = directory/'.gather-desktop-ko'
    state.mkdir(mode=0o700)
    p.copy(official,app)
    with patch.object(p,'build',side_effect=lambda _src,dest,_work,_mode: p.copy(patched,dest)):
        p.transact('install',app,state)
    assert p.restored_name(state) == 'Gather.app'
    p.transact('restore',app,state)
    assert app.exists() and not (directory/'GatherV2.app').exists()
    assert p.identity(app) == p.identity(official)

def archive_previous_version():
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        app = directory/'GatherV2.app'
        state = directory/'.gather-desktop-ko'
        backup = state/'original.bundle'
        for bundle, version in ((app, '0.70.5'), (backup, '0.70.4')):
            (bundle/p.INFO).parent.mkdir(parents=True)
            (bundle/p.INFO).write_bytes(plistlib.dumps({'CFBundleShortVersionString':version}))
            (bundle/p.ARCHIVE).parent.mkdir(parents=True)
            (bundle/p.ARCHIVE).write_bytes(version.encode())
            executable = bundle/'Contents/MacOS/GatherV2'
            executable.parent.mkdir()
            codes = ('01000007', '0100000c')
            executable.write_bytes(bytes.fromhex('cafebabe00000002' + ''.join(code+'00'*16 for code in codes)))
            (bundle/'Contents/_CodeSignature').mkdir()
            (bundle/'Contents/_CodeSignature/CodeResources').write_bytes(b'fixture')
        receipt = state/'installed.json'
        # Two signed upstream releases are not available in this checkout.
        with patch.object(p, 'verify'), patch.object(p, 'verify_publisher'), patch.object(
                p, 'VERSION', '0.70.5'), patch.object(p, 'HASH', p.digest(app/p.ARCHIVE)):
            current = p.identity(app)
            old = p.identity(backup)
            receipt.write_text(json.dumps(old))
            must_fail(lambda: p.transact('reapply',app,state))
            with patch.object(p, 'verify_publisher', side_effect=ValueError('untrusted')):
                must_fail(lambda: p.archive_backup(app,state))
            assert backup.exists()
            (state/'move-pending.json').touch()
            must_fail(lambda: p.archive_backup(app,state))
            (state/'move-pending.json').unlink()
            p.archive_backup(app,state)
            [archived] = directory.glob('.gather-desktop-ko-archive-0.70.4-*')
            assert not state.exists()
            assert json.loads((archived/'installed.json').read_text()) == old
            assert p.identity(archived/'original.bundle') == old and p.identity(app) == current
            assert p.previous_version(app,app) is None
            (app/'Contents/MacOS/GatherV2').write_bytes(bytes.fromhex('cffaedfe'))
            must_fail(lambda: p.official(app))

def main():
    archive_previous_version()
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        target = base/'GatherV2.app'
        state = base/'.gather-desktop-ko'
        state.mkdir(mode=0o700)
        p.copy(Path(os.environ.get('GATHER_KO_OFFICIAL_APP', str(p.OFFICIAL))),target)
        original = p.identity(target)
        def cli(cmd):
            p.run('python3',root/'tools/gather-ko.py',cmd,'--app',target)
        cli('install')
        patched = base/'Gather.app'
        assert not target.exists() and p.restored_name(state) == 'GatherV2.app'
        assert plistlib.loads((patched/p.INFO).read_bytes())['CFBundleDisplayName'] == 'Gather'
        installed = p.identity(patched)
        assert installed != original
        assert p.identity(state/'original.bundle') == original
        subprocess.run(['node',root/'tests/packaged-catalog.mjs'],check=True,env={
            **os.environ, 'GATHER_KO_PREVIEW_APP':str(patched),
            'GATHER_KO_OFFICIAL_APP':str(state/'original.bundle')})
        receipt = state/'installed.json'
        exact_receipt = receipt.read_bytes()
        receipt.write_text(json.dumps({'receipt':'modified'}))
        try:
            p.transact('restore',patched,state)
        except ValueError as error:
            assert '설치 이후 앱이 변경' in str(error)
        else:
            raise AssertionError('영수증만 바뀌었는데 복구됨')
        assert p.identity(patched) == installed
        receipt.write_bytes(exact_receipt)
        original_filename(base,state/'original.bundle',patched)
        for command in ('install','restore'):
            double_failure(base,command,state/'original.bundle',patched)
        cli('status')
        target.mkdir()
        must_fail(lambda:cli('restore'))
        assert target.is_dir() and p.identity(patched) == installed
        target.rmdir()
        must_fail(lambda:cli('install'))
        cli('restore')
        assert original == p.identity(target)
        real_identity = p.identity
        with patch.object(p,'identity',side_effect=lambda path: {'release':'other'} if path == state/'original.bundle' else real_identity(path)):
            try:
                p.transact('reapply',target,state)
            except ValueError as error:
                assert '백업의 신원이 달라' in str(error)
            else:
                raise AssertionError('다른 공식본 재적용 허용')
        cli('reapply')
        assert original != p.identity(patched)
        # Recreate an interruption after exchange and before the name change.
        patched.rename(target)
        journal = state/'move-pending.json'
        journal.write_text(json.dumps(dict(command='reapply',before=original,after=p.identity(target))))
        cli('reapply')
        assert not journal.exists() and not target.exists()
        cli('restore')
        assert original == p.identity(target) and not patched.exists()
        def reject_after_swap(actual):
            assert actual == target and p.identity(actual) != original
            raise ValueError('의도한 교환 직후 시험 실패')
        must_fail(lambda:p.transact('reapply',target,state,validate=reject_after_swap))
        assert p.identity(target) == original
        plist = target/p.INFO
        exact = plist.read_bytes()
        updated = plistlib.loads(exact)
        updated['CFBundleShortVersionString'] = '0.71.0'
        plist.write_bytes(plistlib.dumps(updated))
        must_fail(lambda:cli('reapply'))
        plist.write_bytes(exact)
        sealed = target/'Contents/Resources/app-update.yml'
        content = sealed.read_bytes()
        sealed.write_bytes(content+b'\n')
        must_fail(lambda:cli('reapply'))
        sealed.write_bytes(content)
        assert p.identity(target) == original
        with (target/p.ARCHIVE).open('ab') as file:
            file.write(b'test')
        changed = p.digest(target/p.ARCHIVE)
        must_fail(lambda:cli('reapply'))
        must_fail(lambda:cli('restore'))
        assert p.digest(target/p.ARCHIVE) == changed
        assert p.identity(state/'original.bundle') == original
    print('fixture 설치·중복 방지·복구·재적용·교환 후 실패 롤백·변경 감지 통과')
if __name__ == '__main__': main()
