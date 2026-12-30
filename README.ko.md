# Playable Game Skills

[English](README.md) · [설치 경로 이전](MIGRATION.md) · [변경 이력](CHANGELOG.md)

Codex, Claude Code, Antigravity에서 게임을 설계하고 제작한 뒤 직접 플레이해 개선하는 스킬 모음입니다. 공통 스킬 7개, Three.js 웹 전용 스킬 10개, Godot 4 GDScript 전용 스킬 1개로 구성됩니다. 유료 API 없이도 사용할 수 있습니다.

> 기존 `22nsuk/threejs-game-skills`에서 이전했습니다. 스킬 이름은 모두 유지됩니다. 기존 주소로 업데이트하면 이전 저장소를 계속 따라갑니다.

## 설치와 업데이트

**버전 고정 설치: `v0.3.0`.** [GitHub Releases](https://github.com/22nsuk/playable-game-skills/releases)에 `v0.3.0`이 올라오면 해당 버전의 ZIP이나 tar.gz를 받으세요. 압축 파일의 SHA-256 값이 같은 릴리스의 `SHA256SUMS`에서 파일명이 일치하는 항목과 같은지 확인하세요. 압축을 풀고 해당 폴더에서 `bash install.sh --codex`를 실행하세요. Claude Code는 `--claude`, Antigravity는 `--antigravity`를 사용합니다. 평가 도구까지 필요하면 태그가 공개된 뒤 `git clone --branch v0.3.0 --depth 1 https://github.com/22nsuk/playable-game-skills.git`으로 전체 소스를 받으세요.

**`v0.2.0`에서 업그레이드한다면** 이전 설치기의 `--prune-managed`는 실행하지 마세요. 옛 목록에 이름만 남아 있어도 직접 만든 폴더를 삭제할 수 있습니다. 새 설치기는 기본적으로 기존 폴더를 건너뛰고, 배포에서 빠진 스킬은 기록된 ID와 폴더의 ID가 일치할 때만 정리합니다. `--force`는 직접 만든 폴더라도 이름이 같으면 교체하므로 수정한 파일을 먼저 백업하세요.

### 기본 브랜치의 최신 버전 설치

기존 설치본을 수정했다면 먼저 백업하세요. 다음 명령은 전체 스킬을 전역에 설치합니다. 사용하는 에이전트에 해당하는 명령만 실행하세요.

```bash
# Codex
npx skills add 22nsuk/playable-game-skills --skill '*' -a codex -g -y

# Claude Code
npx skills add 22nsuk/playable-game-skills --skill '*' -a claude-code -g -y

# Antigravity
npx skills add 22nsuk/playable-game-skills --skill '*' -a antigravity -g -y
```

- **Skills CLI로 설치한 경우** 기존과 같은 대상과 범위로 새 주소에서 다시 설치하세요. 프로젝트 설치라면 `-g` 대신 `-p`를 사용하고 `skills-lock.json`에서 설치 출처를 확인하세요. 일부 스킬만 설치했다면 기존 목록을 유지하세요.
- **Git과 설치 스크립트를 사용한 경우** [이전 안내](MIGRATION.md)에 따라 원격 주소를 바꾸세요. 이전 공지를 이미 내려받았거나 로컬 변경이 있다면 별도 폴더에 복제한 뒤 변경분을 비교하세요. 기존 관리 파일은 이름을 바꾸지 마세요.
- **새로 복제하는 경우** `git clone https://github.com/22nsuk/playable-game-skills.git`으로 내려받고 해당 폴더에서 Bash로 `./install.sh --codex` 등을 실행하세요. 기본값은 기존 폴더를 건너뜁니다. `--force`는 이름이 같은 사용자 폴더도 교체하므로 먼저 검토하세요. [전체 설치 옵션](README.md#install)

## 무엇을 요청할 수 있나요?

| 작업 | 시작할 스킬 |
| --- | --- |
| 프로젝트와 엔진, 작업 범위 선택 | [game-router](skills/game-router/SKILL.md) |
| 게임 전체 제작과 반복 개선 | [game-director](skills/game-director/SKILL.md) |
| 규칙, 레벨, 난이도와 밸런스, 튜토리얼, 스토리 설계 | [game-design](skills/game-design/SKILL.md) |
| 시각적 정체성과 플레이 화면의 가독성 | [game-art-direction](skills/game-art-direction/SKILL.md) |
| 이미지, 모델, 오디오 제작과 적용 | [game-asset-production](skills/game-asset-production/SKILL.md) |
| 동작 추가와 속도 조정, 입력 반응과 피드백 개선 | [game-feel](skills/game-feel/SKILL.md) |
| 실제 플레이, 성능 측정, 저장 데이터와 실행 환경별 증거 확인 | [game-qa](skills/game-qa/SKILL.md) |

예를 들어 다음과 같이 요청하세요.

> game-director를 사용해 이 게임의 첫 구간을 플레이하고, 플레이어가 다음 목표를 놓치는 원인을 하나 찾아 개선해 줘. 같은 경로와 다른 경로에서 다시 확인하고 기존 조작은 유지해 줘.

난이도를 바꿀 때는 원하는 정도와 직접 플레이한 결과를 함께 알려 주세요.

> game-design을 사용해 후반을 지금보다 조금 어렵게 조정해 줘. 1단계는 그대로 두고. 나는 1단계를 3번 모두 이겼고 5단계는 4번 중 1번 이겼어.

[Three.js 웹](skills/threejs-game-director/SKILL.md)과 [Godot 4 GDScript](skills/godot4-gdscript/SKILL.md)는 전용 구현 지침을 제공합니다. 다른 엔진은 공통 스킬과 프로젝트 자체 도구를 조합합니다. 웹 시작 예제의 규칙은 화면 코드와 나뉘어 있어 [다른 엔진으로 옮길 수 있습니다](skills/threejs-gameplay-systems/references/portable-rules.md). [시작 예제](README.md#starter-projects)와 [플레이 평가 과제](evals/gameplay/README.md)에서 실제 검증 방법을 확인할 수 있습니다.

## 출처

[Majid Manzarpour의 Three.js Game Skills](https://github.com/majidmanzarpour/threejs-game-skills)에서 출발해 [22nsuk](https://github.com/22nsuk)가 독립적으로 관리합니다. [이전 저장소의 PR과 리뷰](https://github.com/22nsuk/threejs-game-skills/pulls?q=is%3Apr+is%3Aclosed)와 [MIT 라이선스](LICENSE)를 확인하세요.
