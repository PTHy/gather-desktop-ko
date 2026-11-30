import ctypes
import errno
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
dist = Path(os.environ.get('GATHER_KO_PREVIEW_APP', root / 'dist/Gather Korean Preview.app'))
archive = Path('Contents/Resources/app.asar')
qa_parent = root / '.local-native-qa'
libc = ctypes.CDLL(None, use_errno=True)
libc.getxattr.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_int]
libc.getxattr.restype = ctypes.c_ssize_t

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def quarantine_tree(path):
    def fail(error):
        raise error
    result = {}
    for directory, dirs, files in os.walk(path, followlinks=False, onerror=fail):
        for entry in [Path(directory), *(Path(directory)/name for name in dirs + files)]:
            size = libc.getxattr(os.fsencode(entry), b'com.apple.quarantine', None, 0, 0, 1)
            if size < 0:
                code = ctypes.get_errno()
                if code == errno.ENOATTR:
                    continue
                raise OSError(code, '격리 메타데이터 조회 실패', str(entry))
            value = ctypes.create_string_buffer(size)
            copied = libc.getxattr(os.fsencode(entry), b'com.apple.quarantine', value, size, 0, 1)
            if copied < 0:
                raise OSError(ctypes.get_errno(), '격리 메타데이터 읽기 실패', str(entry))
            result[str(entry.relative_to(path))] = value.raw[:copied].hex()
    return result

if dist.is_symlink() or dist.parent.is_symlink() or dist.resolve() != dist:
    raise RuntimeError('배포본 경로에 심볼릭 링크가 포함됨')
if qa_parent.is_symlink() or (qa_parent.exists() and qa_parent.resolve() != qa_parent):
    raise RuntimeError('QA 부모 경로가 실제 프로젝트 밖으로 향함')
qa_parent.mkdir(mode=0o700, exist_ok=True)
if not qa_parent.is_dir() or qa_parent.stat().st_uid != os.getuid():
    raise RuntimeError('QA 경로 또는 소유권 불일치')
source_attr = quarantine_tree(dist)
if not source_attr or '.' not in source_attr:
    raise RuntimeError('배포본의 다운로드 격리 속성이 없음')
expected = digest(dist / archive)
work = Path(tempfile.mkdtemp(prefix='run-', dir=qa_parent))
local = work / 'Gather Korean Preview.app'
if work.resolve().parent != qa_parent:
    raise RuntimeError('QA 실행 경로가 전용 부모 밖으로 향함')
source = (root / 'tests/native.mjs').read_text()
needle = "const app = process.env.GATHER_KO_PREVIEW_APP || fileURLToPath(new URL('../dist/Gather Korean Preview.app', import.meta.url));"
if source.count(needle) != 1:
    raise RuntimeError('native 테스트 대상 정의가 변경됨')
report = root / 'LOCAL-NATIVE-QA.json'
if report.is_symlink():
    raise RuntimeError('QA 보고서가 심볼릭 링크임')
temporary = None
record = {
    'artifact': str(local.relative_to(root)),
    'asar_sha256': expected,
    'scope': 'Final packaged bytes in locally generated QA copy with quarantine metadata removed only from QA copy',
    'exit_code': 1,
}
try:
    subprocess.run(['cp', '-cRp', str(dist), str(local)], check=True)
    subprocess.run(['xattr', '-dr', 'com.apple.quarantine', str(local)], check=True)
    subprocess.run(['codesign', '--verify', '--deep', '--strict', '--all-architectures', str(local)], check=True)
    if digest(local / archive) != expected or quarantine_tree(local):
        raise RuntimeError('로컬 사본의 ASAR 또는 격리 속성 불일치')
    fd, filename = tempfile.mkstemp(prefix='.local-native-', suffix='.mjs', dir=root/'tests')
    temporary = Path(filename)
    with os.fdopen(fd, 'w') as file:
        file.write(source.replace(needle, 'const app = ' + json.dumps(str(local)) + ';'))
    result = subprocess.run(['node', str(temporary)], cwd=root, capture_output=True, text=True, timeout=240)
    record.update(exit_code=result.returncode, stdout=result.stdout, stderr=result.stderr)
except (OSError, RuntimeError, subprocess.SubprocessError) as error:
    record.update(exit_code=1, error=str(error))
finally:
    if temporary is not None:
        temporary.unlink(missing_ok=True)
    try:
        record['distribution_quarantine_preserved'] = quarantine_tree(dist) == source_attr
        record['distribution_asar_unchanged'] = digest(dist / archive) == expected
        record['local_asar_unchanged'] = digest(local / archive) == expected
        if not all(record[key] for key in (
                'distribution_quarantine_preserved', 'distribution_asar_unchanged', 'local_asar_unchanged')):
            record.update(exit_code=1, preservation_error='실행 후 ASAR 또는 격리 속성 변경 감지')
    except OSError as error:
        record.update(exit_code=1, preservation_error=str(error))
    fd, filename = tempfile.mkstemp(prefix='.local-qa-report-', dir=root)
    with os.fdopen(fd, 'w') as file:
        file.write(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
    os.replace(filename, report)
    print(json.dumps(record, ensure_ascii=False))
raise SystemExit(record['exit_code'])
