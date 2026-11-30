import hashlib
from pathlib import Path
import plistlib
import struct
import subprocess
import sys

src, target, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
def props(app):
    return plistlib.loads((app/'Contents/Info.plist').read_bytes())

def entitlements(app):
    data = subprocess.check_output(['codesign','-d','--entitlements',':-',app],stderr=subprocess.DEVNULL)
    return plistlib.loads(data) if data else {}

def fuses(app):
    blob = (app/'Contents/Frameworks/Electron Framework.framework/Versions/A/Electron Framework').read_bytes()
    chunks = blob.split(b'dL7pKGdnNz796PbbjQWNKmHXBZaB9tsX')[1:]
    return [c[:11] for c in chunks]

def header(app):
    with (app/'Contents/Resources/app.asar').open('rb') as f:
        _, _, _, count = struct.unpack('<4I', f.read(16))
        return hashlib.sha256(f.read(count)).hexdigest()

def require(ok, message):
    if not ok: raise ValueError(message)

def quarantined_paths(app):
    listed = subprocess.check_output(['xattr','-r',app]).decode().splitlines()
    suffix = ': com.apple.quarantine'
    return {Path(line[:-len(suffix)]).relative_to(app) for line in listed if line.endswith(suffix)}

require(quarantined_paths(src) <= quarantined_paths(target),'원본의 다운로드 격리 속성이 누락되었습니다')
for bundle in [src,target]:
    digest = props(bundle)['ElectronAsarIntegrity']['Resources/app.asar']
    require(digest == {'algorithm':'SHA256','hash':header(bundle)},'ASAR 헤더 무결성 불일치')
require(fuses(src) == fuses(target) == [b'\x01\x09000011001']*2,'Electron 양쪽 아키텍처의 퓨즈 불일치')
def unpacked(app):
    root = app/'Contents/Resources/app.asar.unpacked'
    return {str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in root.rglob('*') if f.is_file()}
disk = unpacked(src)
require(len(disk) == 8 and disk == unpacked(target),'unpacked 파일 이름 또는 디스크 바이트 불일치')
orig, new = props(src), props(target)
orig['ElectronAsarIntegrity'] = new['ElectronAsarIntegrity']
if mode == 'preview':
    orig.update(CFBundleIdentifier='com.gather.GatherV2.KoreanPreviewIsolated',CFBundleDisplayName='Gather Korean Preview',LSUIElement=True)
    orig.pop('CFBundleURLTypes',None)
else:
    orig.update(CFBundleName='Gather',CFBundleDisplayName='Gather')
require(orig == new,'예상하지 않은 Info.plist 차이')
for name in [Path('.'),*[f.relative_to(src) for f in (src/'Contents/Frameworks').glob('*.app')]]:
    require(entitlements(src/name) == entitlements(target/name),'entitlement 불일치')
info = subprocess.run(['codesign','-dv',target],capture_output=True,check=True).stderr
require(b'Signature=adhoc' in info and b'flags=0x10002(adhoc,runtime)' in info,'서명 주체 또는 런타임 옵션 오류')
