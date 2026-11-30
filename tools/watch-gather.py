"""Gather의 공개 웹 배포와 macOS 업데이트 피드를 확인한다."""
import argparse
import base64
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CHANNEL = 'https://api.v2.gather.town/api/v2/releases/desktop/darwin/{}/latest'
WEB = 'https://app.v2.gather.town'
BASELINES = {'web': 'web-feed.json', 'desktop': 'gather-feed.json'}


def fetch(url):
    return subprocess.check_output([
        'curl', '--fail', '--silent', '--show-error', '--retry', '2',
        '--max-time', '30', '--max-filesize', '33554432', url,
    ])


def fingerprint(data):
    version = data['version']
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version):
        raise ValueError('안정 버전 번호를 확인할 수 없습니다.')
    archives = {}
    for item in data['files']:
        name = item['url']
        if not re.fullmatch(r'GatherV2-' + re.escape(version) + r'-(?:(?:arm64|universal|x64)-)?mac\.zip', name):
            continue
        checksum = item['sha512']
        if len(base64.b64decode(checksum, validate=True)) != 64:
            raise ValueError('잘못된 ZIP 체크섬입니다.')
        if archives.setdefault(name, checksum) != checksum:
            raise ValueError('같은 ZIP 이름에 서로 다른 체크섬이 있습니다.')
    if not archives:
        raise ValueError('macOS ZIP을 찾을 수 없습니다.')
    return {'version': version, 'archives': dict(sorted(archives.items()))}


class EntryScripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = set()

    def handle_starttag(self, tag, attrs):
        if tag == 'script':
            src = dict(attrs).get('src') or ''
            if re.fullmatch(r'/main\.[a-f0-9]+\.js', src):
                self.paths.add(src)


def web_build():
    scripts = EntryScripts()
    scripts.feed(fetch(WEB + '/signin').decode())
    scripts.close()
    if len(scripts.paths) != 1:
        raise ValueError('로그인 페이지에서 웹 빌드를 식별할 수 없습니다.')
    path, = scripts.paths
    digest = hashlib.sha256(fetch(WEB + path)).hexdigest()
    return {'script': path, 'sha256': digest}


def current_build(target, baseline):
    if target == 'web':
        return web_build()
    return fingerprint(json.loads(fetch(CHANNEL.format(baseline['version']))))


def report(target, baseline, current, notify):
    if current == baseline:
        print(f'{target} 변경 없음', flush=True)
        return
    serialized = json.dumps(current, sort_keys=True)
    digest = hashlib.sha256(serialized.encode()).hexdigest()
    marker = f'<!-- gather-build-{digest} -->'
    name = current['script'] if target == 'web' else current['version']
    title = f'Gather {target} 배포 변경 · {name}'
    print(title, flush=True)
    if not notify:
        return
    repo = os.environ['GITHUB_REPOSITORY']
    issues = subprocess.check_output([
        'gh', 'api', '--paginate', '--slurp', f'repos/{repo}/issues?state=all&per_page=100',
    ])
    for page in json.loads(issues):
        for issue in page:
            if ('pull_request' not in issue and marker in (issue.get('body') or '')
                    and issue['user']['login'] == 'github-actions[bot]'):
                print('이미 보고한 배포입니다.')
                return
    body = (f'공식 배포가 변경되었습니다. [릴리스 절차](https://github.com/{repo}/blob/HEAD/docs/releases.md)에 따라 호환성을 확인해 주세요.\n\n'
            '이전 기준\n\n```json\n' + json.dumps(baseline, indent=2) + '\n```\n\n'
            '감지된 배포\n\n```json\n' + json.dumps(current, indent=2) + '\n```\n\n' + marker + '\n')
    subprocess.run(['gh', 'issue', 'create', '--repo', repo, '--title', title, '--body-file', '-'],
                   input=body, text=True, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--target', choices=BASELINES)
    parser.add_argument('--notify', action='store_true')
    args = parser.parse_args()
    failed = False
    for target in ([args.target] if args.target else BASELINES):
        try:
            baseline = json.loads((ROOT / 'release' / BASELINES[target]).read_text())
            current = current_build(target, baseline)
            report(target, baseline, current, args.notify)
        except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as error:
            print(f'{target} 확인 실패: {error}', file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
