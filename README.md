# Gather 한국어 패치

Gather 오피스의 언어 설정에 **한국어**를 추가하는 비공식 커뮤니티 패치입니다. 브라우저에서는 Chrome 확장으로, macOS에서는 설치된 Gather에 사전을 추가해 사용합니다. 채팅 메시지, 사용자 이름, 채널 이름은 번역하지 않습니다.

| 어디서 사용하나요? | 설치 방법 | 번역 범위 |
| --- | --- | --- |
| 웹만 | [Chrome 확장 설치](docs/web.md) | 브라우저에서 연 오피스 |
| 앱만 | [macOS 패치 설치](docs/desktop.md) | 데스크톱 메뉴·대화상자와 앱 안의 오피스 |
| 둘 다 | [Chrome 확장 설치](docs/web.md) 후 [macOS 패치 설치](docs/desktop.md) | 브라우저와 앱에서 각각 한국어 선택 |

둘 다 설치할 때는 브라우저와 앱에서 같은 오피스를 열고 각각 언어를 선택하세요. 한국어 사용 여부는 각 환경에 저장되므로 한쪽을 제거해도 다른 쪽은 계속 사용할 수 있습니다. Gather가 기본 제공하는 다른 언어를 선택하면 기존 계정 언어 설정이 적용됩니다.

### 데스크톱에 설치하기 전에

macOS 패치는 공식 앱을 백업하고 번역 파일을 추가한 뒤 이 Mac에서 다시 서명합니다. 적용 후 앱 이름은 **Gather**입니다. Gather의 공식 서명이 필요한 회사 Mac에서는 실행이 제한될 수 있습니다. 웹 확장만 설치하면 데스크톱 앱과 서명은 그대로 유지됩니다.

현재 데스크톱 패치 대상은 **Apple Silicon Mac에서 확인한 Gather 0.70.4 유니버설 빌드**입니다. 설치 도구가 공식 서명과 파일 해시를 검사합니다. 새 Gather 버전에 적용하려면 해당 빌드의 호환 릴리스를 확인하세요. [설치 상태 확인과 원복](docs/desktop.md)

### Claude Code 또는 Codex로 설치하기

원하는 방식과 이 저장소 주소를 함께 전달하세요. 릴리스가 있으면 해당 버전의 설치 문서를 사용하세요. 개발 중인 브랜치를 사용하려면 체크아웃한 브랜치 이름도 알려 주세요.

> https://github.com/PTHy/gather-desktop-ko 의 README에 따라 웹과 앱에 한국어 패치를 적용해 줘. 먼저 지원 버전과 기존 설치 상태를 확인하고, 설치 후 각 환경에서 한국어를 선택하는 방법과 원복 명령을 알려 줘.

웹만 필요하면 “웹에만”, Mac 앱만 필요하면 “앱에만”으로 바꾸면 됩니다. Chrome 확장을 직접 선택하거나 실행 중인 Gather를 종료해야 할 때는 설치 안내를 따르세요.

### 업데이트 알림

[저장소](https://github.com/PTHy/gather-desktop-ko)에서 **Watch → Custom → Releases → Apply**를 선택하세요. 패치가 릴리스되면 [GitHub 알림함](https://github.com/notifications)에서 확인할 수 있습니다. 이메일로도 받으려면 알림 설정의 **Watching**에서 **Email**을 켜세요. [내 알림 설정](https://github.com/settings/notifications) · [GitHub 알림 도움말](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications)

공식 Gather가 바뀌면 감시 워크플로가 호환성 검토용 이슈를 엽니다. 패치 사용자는 [Releases](https://github.com/PTHy/gather-desktop-ko/releases)에서 지원 범위를 확인하고 필요한 파일을 받아 적용합니다. GitHub 알림이 설치된 앱이나 확장을 자동으로 업데이트하지는 않습니다. [릴리스 및 감시 운영](docs/releases.md)

### 개발

공용 오피스 번역은 `src/remote.json`, 데스크톱 메뉴 번역은 `src/native.json`에서 관리합니다. 오피스는 키와 영어 원문이 모두 일치하는 항목에 번역을 적용합니다.

```sh
npm ci
npm run build:web
```

`npm test`는 공식 macOS 앱에서 메뉴 원문과 로더를 검사합니다. `npm run test:package`는 임시 앱 복사본에 패치를 설치하고 복구합니다. 공식 앱의 백업으로 검사하려면 `GATHER_KO_OFFICIAL_APP`에 백업 경로를 지정하세요. 웹 확장은 `npm run test:web`, 릴리스 도구는 `npm run test:release`로 검사합니다. 현재 Gather 웹 배포와 번역 원문을 대조하려면 `node tools/check-catalog.mjs`를 실행하세요.

현재 시험 환경과 남은 확인 항목은 [호환성 검토 기록](docs/verification.md)에 있습니다.
