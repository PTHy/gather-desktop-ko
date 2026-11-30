import ctypes
import errno
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

SOURCE = Path(__file__).with_name('local-native-qa.py')

class LocalQATest(unittest.TestCase):
    def exercise(self, fault=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            tests = root/'tests'
            tests.mkdir()
            script = tests/'local-native-qa.py'
            shutil.copyfile(SOURCE, script)
            (tests/'native.mjs').write_text("const app = process.env.GATHER_KO_PREVIEW_APP || fileURLToPath(new URL('../dist/Gather Korean Preview.app', import.meta.url));")
            dist = root/'dist/Gather Korean Preview.app'
            resources = dist/'Contents/Resources'
            resources.mkdir(parents=True)
            archive = resources/'app.asar'
            archive.write_bytes(b'fixture-asar')
            attrs = {str(dist): b'0081;fixture;local-qa'}
            if fault == 'symlink':
                (root/'outside').mkdir()
                (root/'.local-native-qa').symlink_to(root/'outside', target_is_directory=True)
            def get_attr(path, _name, value, _size, _position, _options):
                if fault == 'metadata-error':
                    ctypes.set_errno(errno.EACCES)
                    return -1
                data = attrs.get(path.decode())
                if data is None:
                    ctypes.set_errno(errno.ENOATTR)
                    return -1
                if value is not None:
                    ctypes.memmove(value, data, len(data))
                return len(data)
            def run(args, **_):
                if args[0] == 'cp':
                    shutil.copytree(args[2], args[3], symlinks=True)
                elif args[0] == 'node':
                    if fault == 'changed-asar':
                        archive.write_bytes(b'changed')
                    elif fault == 'changed-metadata':
                        attrs[str(dist)] = b'changed'
                return subprocess.CompletedProcess(args, 0, 'fixture native passed', '')
            actual_walk = os.walk
            def walk(path, **kwargs):
                if fault == 'walk-error':
                    kwargs['onerror'](PermissionError('fixture directory enumeration failure'))
                return actual_walk(path, **kwargs)
            with patch('os.walk', side_effect=walk), patch('ctypes.CDLL', return_value=SimpleNamespace(getxattr=Mock(side_effect=get_attr))), patch(
                    'subprocess.run', side_effect=run):
                try:
                    runpy.run_path(str(script), run_name='__main__')
                except SystemExit as result:
                    status = result.code
                except (RuntimeError, OSError):
                    if fault not in ('symlink', 'metadata-error', 'walk-error'):
                        raise
                    self.assertFalse((root/'LOCAL-NATIVE-QA.json').exists())
                    return
                else:
                    self.fail('QA 종료 상태 누락')
            record = json.loads((root/'LOCAL-NATIVE-QA.json').read_text())
            self.assertEqual(status, 0 if fault is None else 1)
            self.assertEqual(record['exit_code'], status)
            self.assertFalse(list(tests.glob('.local-native-*.mjs')))
            if fault is None:
                self.assertTrue(record['distribution_quarantine_preserved'])
                self.assertTrue(record['distribution_asar_unchanged'])
                self.assertTrue(record['local_asar_unchanged'])
            else:
                self.assertIn('preservation_error', record)

    def test_success(self):
        self.exercise()

    def test_changed_asar_fails_after_successful_child(self):
        self.exercise('changed-asar')

    def test_changed_metadata_fails_after_successful_child(self):
        self.exercise('changed-metadata')

    def test_symlink_parent_rejected(self):
        self.exercise('symlink')

    def test_metadata_read_error_rejected(self):
        self.exercise('metadata-error')

    def test_directory_enumeration_error_rejected(self):
        self.exercise('walk-error')

if __name__ == '__main__':
    unittest.main()
