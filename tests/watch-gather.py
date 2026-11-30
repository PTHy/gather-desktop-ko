import base64
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


watch = load('watch', 'tools/watch-gather.py')
prepare = load('prepare', 'release/prepare.py')
desktop = json.loads((ROOT / 'release/gather-feed.json').read_text())
web = json.loads((ROOT / 'release/web-feed.json').read_text())


class WatchTest(unittest.TestCase):
    def test_archives_are_deduplicated(self):
        files = [{'url': name, 'sha512': digest} for name, digest in desktop['archives'].items()]
        data = {'version': desktop['version'], 'files': files + files}
        self.assertEqual(watch.fingerprint(data), desktop)
        data['files'].append(dict(files[0], sha512=base64.b64encode(bytes(64)).decode()))
        with self.assertRaises(ValueError):
            watch.fingerprint(data)
        for files in [[], [{'url': files[0]['url'], 'sha512': 'wrong'}]]:
            with self.assertRaises(ValueError):
                watch.fingerprint({'version': desktop['version'], 'files': files})

    def test_web_reads_only_first_party_entry(self):
        page = b'<script src="https://other.test/main.bcd.js"></script><script defer src="/main.c0ffee.js"></script>'
        with patch.object(watch, 'fetch', side_effect=[page, b'script']) as fetch:
            self.assertEqual(watch.web_build(), {
                'script': '/main.c0ffee.js', 'sha256': hashlib.sha256(b'script').hexdigest(),
            })
            self.assertEqual(fetch.call_args.args, (watch.WEB + '/main.c0ffee.js',))
        for page in [b'', b'<script src="//other.test/main.cafe.js"></script>',
                     b'<script src="/main.aaa.js"></script><script src="/main.bbb.js"></script>']:
            with patch.object(watch, 'fetch', return_value=page), self.assertRaises(ValueError):
                watch.web_build()

    def test_single_issue_per_build(self):
        for target, baseline in [('desktop', desktop), ('web', web)]:
            candidate = copy.deepcopy(baseline)
            if target == 'web':
                candidate['sha256'] = '0' * 64
            else:
                candidate['archives'][next(iter(candidate['archives']))] = base64.b64encode(bytes(64)).decode()
            with (self.subTest(target=target), patch.dict(os.environ, GITHUB_REPOSITORY='owner/repo'),
                  patch.object(watch.subprocess, 'check_output', return_value=b'[[]]') as listing,
                  patch.object(watch.subprocess, 'run') as create):
                watch.report(target, baseline, baseline, True)
                watch.report(target, baseline, candidate, False)
                listing.assert_not_called()
                watch.report(target, baseline, candidate, True)
                body = create.call_args.kwargs['input']
                listing.return_value = json.dumps([[], [{
                    'body': body, 'state': 'closed', 'user': {'login': 'github-actions[bot]'},
                }]])
                watch.report(target, baseline, candidate, True)
                create.assert_called_once()

    def test_other_target_checked_after_error(self):
        with (patch.object(sys, 'argv', ['watch']),
              patch.object(watch, 'current_build', side_effect=[ValueError('invalid'), desktop]) as read):
            self.assertEqual(watch.main(), 1)
            self.assertEqual(read.call_count, 2)


class ReleaseTest(unittest.TestCase):
    def test_only_verified_targets(self):
        rec = {'tag': 'v0.1.0', 'webBuild': web, 'targets': {'web': {'browser': 'test', 'office': 'test'}}}
        installer = {'VERSION': '1.0.0', 'HASH': 'a' * 64}
        prepare.validate(rec, rec['tag'], web, installer)
        notes = prepare.release_notes(rec)
        self.assertNotIn('macOS', notes)
        rec['targets']['desktop'] = {'version': '1.0.0', 'architecture': 'arm64', 'asarSha256': 'a' * 64,
                                     'office': 'test', 'restore': 'test'}
        prepare.validate(rec, rec['tag'], web, installer)
        for tag, build, installed in [('../bad', web, installer), ('v1.1.1', web, installer),
                                      (rec['tag'], {}, installer), (rec['tag'], web, {'VERSION': '0', 'HASH': ''})]:
            with self.assertRaises(ValueError):
                prepare.validate(rec, tag, build, installed)
        rec['targets']['web']['office'] = ' '
        with self.assertRaises(ValueError):
            prepare.validate(rec, rec['tag'], web, installer)
        rec['targets'] = {}
        with self.assertRaises(ValueError):
            prepare.validate(rec, rec['tag'], web, installer)


if __name__ == '__main__':
    unittest.main()
