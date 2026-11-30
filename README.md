# Gather 한국어 패치

Gather 오피스와 Mac 앱에 한국어를 추가하는 비공식 언어팩입니다.

## 설치

- **[Chrome 확장 설치](docs/web.md)** · Chrome 111 이상. 브라우저에서 여는 Gather 오피스를 번역합니다.
- **[Mac 앱에 적용](docs/desktop.md)** · Gather 0.70.4 universal. 앱 안의 오피스와 macOS 메뉴, 대화상자를 번역합니다.

웹과 앱을 함께 쓰면 두 곳에 각각 설치하세요. Claude Code나 Codex로 설치할 때는 이 저장소 주소와 설치 대상(웹만, 앱만, 둘 다)을 알려 주세요.

> Mac 패치는 공식 앱을 백업하고 패치한 사본을 로컬에서 다시 서명합니다. 설치 후 앱 이름은 `Gather.app`입니다. macOS 또는 회사 보안 정책에 따라 실행이 차단될 수 있습니다. [공식 앱으로 복구](docs/desktop.md)

## 사용법

Gather 설정에서 **General → Display language → 한국어**를 선택하세요. 영어로 돌아가려면 같은 메뉴에서 **English**를 선택하면 됩니다. 언어 설정은 브라우저와 Mac 앱에 따로 저장됩니다.

Chrome에서는 로그인 전에도 확장 메뉴의 **한국어로 전환하고 새로고침**을 사용할 수 있습니다. 패치는 Gather의 인터페이스를 번역하며, 채팅 메시지와 채널 이름은 입력한 언어로 표시합니다.

## 번역 기여

오피스 문구는 [remote.json](src/remote.json), Mac 메뉴와 대화상자는 [native.json](src/native.json)에서 수정합니다. 오피스 사전은 번역 키와 영어 원문이 모두 일치할 때 적용됩니다.

저장소 루트에서 웹 테스트를 실행하고 확장을 빌드하세요.

```sh
npm ci
npm run test:web
node web/build.mjs
```

Chrome에서 빌드한 확장을 시험하려면 `chrome://extensions`의 개발자 모드를 켜고 `dist/web` 폴더를 로드하세요.

## 릴리스

새 패치 알림은 저장소의 **Watch → Custom → Releases**에서 구독할 수 있습니다. Gather 업데이트에 따른 호환성 검토와 패치 배포 내역은 아래에서 확인하세요.

- [패치 릴리스](https://github.com/PTHy/gather-desktop-ko/releases)
- [Gather 업데이트 감시 및 배포 절차](docs/releases.md)
- [검증 환경과 알려진 제한 사항](docs/verification.md)
