# 업데이트와 릴리스

## 패치 알림 받기

1. GitHub에 로그인하고 [저장소](https://github.com/PTHy/gather-desktop-ko)를 엽니다. 오른쪽 위 **Watch → Custom → Releases → Apply**를 선택하세요.
2. [알림 설정](https://github.com/settings/notifications)에서 **Watching** 항목의 **On GitHub**와 **Email**을 켜고 수신 주소를 확인하세요. 게시된 패치 소식을 [GitHub 알림함](https://github.com/notifications)과 이메일에서 받을 수 있습니다.
3. 알림에서 해당 릴리스를 열고 시험한 Gather 버전과 사용 중인 환경을 비교합니다. **Assets**에서 필요한 ZIP을 받으세요. [릴리스 목록](https://github.com/PTHy/gather-desktop-ko/releases)

| 설치 방식 | 받을 파일 | 적용 방법 |
| --- | --- | --- |
| 웹만 | `gather-web-vX.Y.Z.zip` | 압축을 풀고 확장을 다시 로드합니다. [웹 설치와 업데이트](web.md) |
| 앱만 | `gather-macos-patch-vX.Y.Z.zip` | 압축을 풀고 새 버전의 설치 도구로 현재 설치 상태를 확인합니다. [macOS 설치와 원복](desktop.md) |
| 둘 다 | 위 ZIP 두 개 | 브라우저와 Mac 앱에서 각각 적용합니다. |

각 릴리스에는 확인을 마친 설치 방식만 수록합니다. `compatibility.json`에는 시험 환경을, `SHA256SUMS.txt`에는 첨부 파일의 SHA-256을 담습니다. macOS에서는 `shasum -a 256 <다운로드한 파일>`의 출력을 목록과 비교할 수 있습니다. 업데이트 알림을 받아도 로컬 설치는 직접 진행해야 합니다.

## Gather 배포 감시

**Gather 배포 확인** 워크플로는 한국 시간 09:17과 21:17에 실행되도록 설정되어 있습니다. GitHub 실행 대기열에 따라 시작 시각은 달라질 수 있습니다. 예약 실행은 워크플로가 기본 브랜치에 올라가고 Actions가 활성화되어 있어야 시작됩니다. 공개 저장소에서 60일 동안 활동이 없으면 GitHub가 예약 실행을 중지할 수 있습니다. [GitHub Actions 예약 실행 문서](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)

- `web` 작업은 공개 로그인 페이지의 `main.*.js` 경로와 그 파일의 SHA-256을 확인합니다.
- `desktop` 작업은 macOS 안정 채널의 버전, ZIP 이름과 SHA-512를 확인합니다. 버전 번호가 같아도 배포 파일이 바뀌면 감지합니다.
- 기준과 다른 배포마다 검토 이슈를 한 번 엽니다. 같은 배포로 이미 열린 이슈를 닫아도 다시 열지 않습니다. 조회 실패나 피드 형식 변경은 해당 작업의 실패로 표시됩니다. 다른 쪽 작업은 계속 실행됩니다.

유지관리자는 저장소 **Watch → Custom**에서 **Issues**도 선택하세요. 워크플로 실패 알림은 GitHub 계정의 **알림 설정 → Actions**에서 별도로 설정합니다. 기본 브랜치에 반영한 뒤 **Actions → Gather 배포 확인 → Run workflow**로 두 작업의 로그와 이슈를 확인할 수 있습니다. 수신 설정은 [GitHub 알림 문서](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications)를 참고하세요.

로컬에서 배포 상태와 감시 테스트를 확인하려면 저장소 루트에서 다음 명령을 실행합니다. 이 명령은 이슈를 생성하지 않습니다.

```sh
python3 tools/watch-gather.py
python3 tests/watch-gather.py
```

감시 기준은 `release/web-feed.json`과 `release/gather-feed.json`에 둡니다. 변경 이슈를 검토한 뒤 해당 파일을 갱신하세요. 이 기준은 마지막으로 검토한 **공식 배포**입니다. 실제 릴리스가 지원하는 환경은 태그별 검증 기록에서 관리합니다. 웹 사전과 설정 모듈을 현재 공개 빌드와 대조하는 명령은 `node tools/check-catalog.mjs`입니다.

## 패치 배포

1. 릴리스할 설치 방식을 정하고 해당 환경에서 시험합니다. 웹은 브라우저 종류와 버전, 로그인한 오피스의 언어 선택·새로고침·기본 언어 복귀를 확인합니다. 앱은 Gather 버전·아키텍처·공식 app.asar SHA-256과 함께 설치·재실행·로그인한 오피스·원본 복구 결과를 기록합니다.
2. `release/versions/vX.Y.Z.json`에 검증 결과를 커밋하고 그 커밋에 같은 이름의 태그를 붙입니다. 아래 구조에서 실제로 시험한 설치 방식만 `targets`에 남기세요. 따옴표 안의 설명은 실제 값으로 바꿉니다.
3. 태그를 원격에 게시한 뒤 `gh workflow run release.yml --ref vX.Y.Z`로 **패치 릴리스 초안**을 실행하세요. 워크플로는 선택한 태그의 소스를 사용해 현재 웹 배포 지문과 검증 기록을 비교합니다. 웹 ZIP에는 확장을, macOS ZIP에는 해당 태그의 패치 소스를 넣습니다.
4. [릴리스 목록](https://github.com/PTHy/gather-desktop-ko/releases)에서 초안을 엽니다. 첨부 파일, 체크섬과 시험 내역을 확인하고 **Publish release**를 누르면 Releases 구독자에게 알림이 갑니다. 같은 태그로 다시 실행하면 초안의 파일을 갱신합니다. 예상 밖의 첨부 파일이 남아 있거나 이미 게시되었다면 작업이 중단됩니다.

```json
{
  "tag": "vX.Y.Z",
  "webBuild": {
    "script": "/main.실제빌드식별자.js",
    "sha256": "메인 스크립트의 SHA-256"
  },
  "targets": {
    "web": {
      "browser": "시험한 브라우저와 버전",
      "office": "로그인한 웹 오피스에서 확인한 항목과 결과"
    },
    "desktop": {
      "version": "시험한 Gather 버전",
      "architecture": "시험한 Mac 아키텍처",
      "asarSha256": "공식 앱의 app.asar SHA-256",
      "office": "로그인한 데스크톱 오피스에서 확인한 항목과 결과",
      "restore": "원복 후 공식 서명과 실행 확인 결과"
    }
  }
}
```

태그를 체크아웃한 로컬 저장소에서도 `python3 release/prepare.py vX.Y.Z --output dist/release-vX.Y.Z`로 파일을 만들 수 있습니다. 출력에는 새 디렉터리 경로를 지정하세요. 워크플로와 같은 태그의 소스를 사용하며 GitHub에는 업로드하지 않습니다.
