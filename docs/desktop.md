# macOS 앱 설치

Gather 데스크톱 **0.70.4 universal** 배포본용입니다. Intel과 Apple Silicon 실행 파일을 모두 포함한 공식 앱을 Apple Silicon Mac에서 검증했습니다. Intel Mac에서의 실행은 아직 확인하지 않았습니다. 단일 아키텍처 배포본은 설치 검사에서 중단됩니다. 메뉴·대화상자와 앱 안에서 여는 오피스에 한국어 사전을 추가합니다. 설치 후 Finder에는 `Gather.app`으로 표시됩니다.

공식 앱은 먼저 Gather에서 직접 설치하세요. 패치를 적용하면 Gather의 개발자 서명이 이 Mac에서 만든 로컬 서명으로 바뀝니다. 격리된 앱 사본에서 첫 실행이 지연되거나 차단된 사례가 있습니다. 다른 Mac의 관리 정책, 새 로그인, 통화, 화면 공유, 공식 자동 업데이트는 이 패치에서 동작을 보장하지 않습니다. 문제가 생기면 아래 원복 명령을 사용하세요.

## 설치

macOS, APFS, Python 3, Node.js 24.15 이상인 24.x, npm, 앱이 있는 폴더의 쓰기 권한이 필요합니다. 다음 명령은 저장소 루트에서 실행하세요.

1. 설치 상태를 확인하세요.

   ```sh
   python3 tools/gather-ko.py status
   ```

2. `공식 앱. 적용 명령: install`이 나오면 아래 명령으로 버전과 번역 파일을 검사하세요. 백업이 있어 `reapply`가 나오면 3단계에서 `install` 대신 `reapply`를 쓰세요.

   ```sh
   python3 tools/gather-ko.py check
   npm ci
   npm test
   ```

3. 진행 중인 통화를 마치고 Gather를 완전히 종료한 뒤 설치하세요.

   ```sh
   python3 tools/gather-ko.py install
   ```

4. `install 검증 완료`가 나오면 응용 프로그램 폴더에서 **Gather**를 여세요. 오피스의 **설정 → 일반 → 언어 → 한국어**를 선택하고 새로고침을 확인하세요. 이 Mac의 앱에 선택값이 저장됩니다. 통화 중에는 새로고침을 취소할 수 있습니다.

도구는 기본적으로 `/Applications`에서 앱을 찾습니다. 다른 폴더에 있다면 각 명령에 `--app '/경로/GatherV2.app'`을 붙이세요. 테스트할 때는 `GATHER_KO_OFFICIAL_APP='/경로/GatherV2.app' npm test`로 공식본을 지정하세요. 설치 때는 `GatherV2.app`이 `Gather.app`으로 바뀌고, 원복하면 설치 전 이름으로 돌아갑니다. 공식 앱을 이미 `Gather.app`으로 바꿔 두었다면 원복 후에도 그 이름을 유지합니다. 같은 폴더에 두 이름이 모두 있으면 설치나 원복을 중단합니다.

## 이전 패치에서 전환

`status`가 기존 패치의 `upgrade`를 안내하면 `npm ci`를 실행하고 Gather를 종료한 뒤 다음 명령을 쓰세요. 설치 기록과 현재 앱을 대조하고 공식 백업에서 새 패치를 만듭니다. 영어 사전을 교체하던 버전은 업그레이드 후에도 한국어로 열립니다.

```sh
python3 tools/gather-ko.py upgrade
```

## 원복과 업데이트

Gather를 종료하고 실행하세요.

```sh
python3 tools/gather-ko.py restore
```

공식 서명을 검사하고 설치 전 앱과 파일명을 복구합니다. 기본 파일명은 `GatherV2.app`입니다. 앱 옆의 `.gather-desktop-ko/original.bundle`에는 원본이 남습니다. 같은 버전에 다시 적용하려면 `reapply`를 쓰세요. 중간에 작업이 끊겼다면 `status` 출력에 표시된 명령을 사용하세요. 오류에 복구 경로가 표시되면 그 경로의 파일과 설치 기록을 보존하세요.

공식 앱을 업데이트하려면 먼저 원복하세요. 새 버전은 [패치 릴리스](https://github.com/PTHy/gather-desktop-ko/releases)의 지원 목록을 확인한 뒤 적용하세요. 버전이나 원본 해시가 다르면 설치가 중단됩니다. 이미 공식 업데이트로 앱이 바뀌었을 때도 이전 버전의 백업으로 덮어쓰지 않습니다.

같은 Gather 버전에 새 한국어 패치를 적용할 때는 다음 순서를 따르세요.

1. Gather를 종료하고 현재 설치에 쓴 패치 도구로 `restore`를 실행하세요.
2. 새 패치 릴리스를 내려받고 해당 디렉터리에서 `npm ci`, `python3 tools/gather-ko.py check`, `npm test`를 실행하세요.
3. `python3 tools/gather-ko.py reapply`로 기존 공식 백업과 대조해 새 패치를 설치하세요.

Gather 자체의 버전도 올라갔다면 새 버전을 지원하는 패치 릴리스에서 `status`를 실행하세요. `archive-backup, install`이 표시될 때만 다음 명령을 사용하세요.

```sh
python3 tools/gather-ko.py archive-backup
python3 tools/gather-ko.py install
```

`archive-backup`은 현재 공식 앱과 이전 백업의 Gather 서명을 검사하고, 이전 백업·설치 기록을 같은 폴더의 `.gather-desktop-ko-archive-<버전>-<고유값>`에 함께 보관합니다. 터미널에 보관 위치가 출력됩니다. 이후 `install`이 새 공식 앱의 백업을 만듭니다.

## 설치 검증

`npm run test:package`는 임시 앱 복사본에서 설치, 이름 충돌, 중단 후 재시도, 원복을 검사합니다. 설치된 앱이 이미 패치된 경우 다음처럼 공식 백업을 시험 대상으로 지정하세요.

```sh
GATHER_KO_OFFICIAL_APP=/Applications/.gather-desktop-ko/original.bundle npm run test:package
```
