"""검증 기록이 있는 설치 방식만 릴리스 초안에 포함한다."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def required(mapping, *names):
    for name in names:
        if not isinstance(mapping.get(name), str) or not mapping[name].strip():
            raise ValueError(f'검증 기록이 비어 있습니다: {name}')


def validate(record, tag, current_web, installer):
    if not re.fullmatch(r'v(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}', tag):
        raise ValueError('태그는 vX.Y.Z 형식이어야 합니다.')
    if record['tag'] != tag or not record['targets'] or set(record['targets']) - {'web', 'desktop'}:
        raise ValueError('검증 기록의 태그 또는 설치 방식이 잘못되었습니다.')
    if record['webBuild'] != current_web:
        raise ValueError('검증 후 Gather 웹 빌드가 변경되었습니다. 현재 빌드를 다시 확인하세요.')
    for target, details in record['targets'].items():
        required(details, 'office')
        if target == 'web':
            required(details, 'browser')
            parts = list(map(int, tag[1:].split('.')))
            if not 0 < max(parts) <= 65535:
                raise ValueError('Chrome 확장에 사용할 수 없는 버전입니다.')
        else:
            required(details, 'version', 'architecture', 'asarSha256', 'restore')
            if (details['version'], details['asarSha256']) != (installer['VERSION'], installer['HASH']):
                raise ValueError('macOS 검증 기록과 설치 프로그램의 지원 대상이 다릅니다.')


def release_notes(record):
    notes = [f"# Gather 한국어 패치 {record['tag']}", '',
             f"검증한 Gather 웹 배포 `{record['webBuild']['script']}`", '']
    for target, details in record['targets'].items():
        if target == 'web':
            notes.extend(['## 웹', '', f"시험한 브라우저: {details['browser']}"])
        else:
            notes.extend(['## macOS 앱', '', f"Gather {details['version']} ({details['architecture']})",
                          f"공식 app.asar SHA-256: `{details['asarSha256']}`",
                          f"원복 확인: {details['restore']}"])
        notes.extend([f"오피스 확인: {details['office']}", ''])
    return '\n'.join(notes)


def build(tag, output):
    if not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+', tag):
        raise ValueError('태그는 vX.Y.Z 형식이어야 합니다.')
    ref = f'refs/tags/{tag}'
    revisions = subprocess.check_output(['git', 'rev-parse', ref + '^{commit}', 'HEAD'], cwd=ROOT, text=True).splitlines()
    if len(revisions) != 2 or revisions[0] != revisions[1]:
        raise ValueError('현재 체크아웃한 커밋과 릴리스 태그가 다릅니다.')
    if output.exists():
        raise FileExistsError(f'출력 디렉터리가 이미 있습니다: {output}')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)
        source = work / 'source'
        source.mkdir()
        subprocess.run(['git', 'archive', '--format=tar', '-o', str(work / 'source.tar'), ref], cwd=ROOT, check=True)
        subprocess.run(['tar', '-xf', str(work / 'source.tar'), '-C', str(source)], check=True)
        record = json.loads((source / 'release' / 'versions' / f'{tag}.json').read_text())
        watcher = runpy.run_path(str(source / 'tools/watch-gather.py'))
        installer = runpy.run_path(str(source / 'tools/gather-ko.py'))
        validate(record, tag, watcher['web_build'](), installer)
        stage = work / 'release'
        stage.mkdir()
        if 'web' in record['targets']:
            subprocess.run(['npm', 'ci'], cwd=source, check=True)
            subprocess.run(['node', '--test', 'tests/web.test.mjs'], cwd=source, check=True)
            web = work / 'web'
            subprocess.run(['node', 'web/build.mjs', str(web)], cwd=source, check=True)
            manifest_path = web / 'manifest.json'
            manifest = json.loads(manifest_path.read_text())
            manifest['version'] = tag[1:]
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
            shutil.make_archive(str(stage / f'gather-web-{tag}'), 'zip', web)
        if 'desktop' in record['targets']:
            subprocess.run(['git', 'archive', '--format=zip', f'--prefix=gather-macos-patch-{tag}/',
                            '-o', str(stage / f'gather-macos-patch-{tag}.zip'), ref],
                           cwd=ROOT, check=True)
        (stage / 'compatibility.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
        checksums = ''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n'
                            for p in sorted(stage.iterdir()))
        (stage / 'SHA256SUMS.txt').write_text(checksums)
        (stage / 'notes.md').write_text(release_notes(record))
        stage.rename(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('tag')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    build(args.tag, args.output.resolve())
