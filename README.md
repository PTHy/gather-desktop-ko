# Gather 데스크톱 한국어 패치

macOS용 GatherV2 **0.70.4**에 적용하는 비공식 패치입니다. 메뉴·대화상자 사전 73개와 오피스 웹 빌드 `a91eb8e58`의 사전 3,620개를 처리합니다. 오피스 문구 중 브랜드명 등 57개는 원문을 유지합니다. 공식 Gather 앱은 각자의 Mac에 먼저 설치해야 합니다.

## Claude Code 또는 Codex로 설치

Gather가 설치된 Mac에서 로컬 터미널과 파일에 접근할 수 있는 에이전트에게 아래 문장을 보내세요.

> https://github.com/PTHy/gather-desktop-ko 를 받아 README의 설치 절차대로 내 Mac의 Gather에 한글패치를 적용해 줘. 지원 버전과 기존 설치 여부를 먼저 확인하고 결과와 원복 방법을 알려 줘.

## 설치 절차

macOS와 APFS, Python 3, Node.js 24.15 이상인 24.x(검증 버전 24.22.0), npm, 시스템 codesign, 앱 폴더 쓰기 권한이 필요합니다. 저장소를 내려받은 디렉터리에서 실행합니다.

1. Gather에서 진행 중인 작업을 마치고 앱을 종료합니다. 앱의 기본 위치는 `/Applications/GatherV2.app`입니다.
2. 아래 명령을 순서대로 실행합니다. 처음 두 검사는 지원되는 공식 원본과 패치 의존성을 확인합니다.

   ```sh
   python3 tools/gather-ko.py check
   npm ci
   npm test
   python3 tools/gather-ko.py install
   ```

3. 마지막 명령의 `install 검증 완료` 출력을 확인하고 Gather를 엽니다. 메뉴와 오피스의 한국어 표시를 확인합니다.

설치는 공식 서명과 원본 해시를 검사하고, 원본을 앱 옆의 `.gather-desktop-ko/original.bundle`에 백업합니다. 패치한 앱에는 로컬 ad hoc 서명이 적용됩니다. macOS 또는 조직 정책에 따라 실행이 제한될 수 있습니다. 실행이 막히면 오류를 확인하고 아래 명령으로 원복할 수 있습니다.

## 기존 설치 및 원복

Gather를 종료한 뒤 원복하려면 다음 명령을 실행합니다.

```sh
python3 tools/gather-ko.py restore
```

백업을 유지한 채 원복한 동일 버전에 다시 적용할 때는 `install` 대신 `reapply`를 사용합니다. 현재 설치가 이미 패치 상태인지 판단할 때는 [에이전트 지침](AGENTS.md)을 참고하세요.

## 지원 범위와 업데이트

현재 버전은 영어 사전에 한국어를 적용합니다. 별도 한국어 선택 메뉴와 업데이트 후 자동 재적용은 아직 제공하지 않습니다. 공식 업데이트 전에는 원복할 수 있습니다. 지원 버전이나 해시가 다르면 설치 도구가 중단됩니다. 오피스 웹 빌드가 바뀌면 웹 화면이 영어로 표시될 수 있습니다. 메시지·사용자 이름·채널 이름은 번역 대상에서 제외됩니다.

개발 검증에는 `npm run test:package`를 사용합니다. 임시 복사본에서 설치·복구를 실행합니다. 이 Mac에 이미 패치가 있다면 테스트용 공식본 경로를 `GATHER_KO_OFFICIAL_APP=/Applications/.gather-desktop-ko/original.bundle`로 지정합니다.
