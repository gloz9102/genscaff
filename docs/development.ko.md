# 개발 및 검증 안내

[English](development.md) | [한국어](development.ko.md) | [README](../README.ko.md)

아래 명령은 저장소 루트에서 실행합니다. 기여자를 위한 검증, 평가 실행, 패키징 절차를 설명합니다.

## 저장소 구조

```text
.agents/plugins/marketplace.json
plugins/genscaff/{.codex-plugin,assets,skills/{genscaff,genscaff-release-audit}}
evals/                   # 과제, rubric, 평가 절차, Git에 넣는 요약
tools/                   # 검증기, 재현 패키징, 평가 하네스
```

## 검증

코어 검증은 Python을 사용합니다. Strict는 bundled manifest에 선언된 Node version과 production dependency, Chrome 또는 Chromium을 추가로 사용하며 manifest를 runtime source of truth로 봅니다.

```shell
python tools/check_skill.py
python -m unittest discover -s tools -p "test_*.py"
python -m unittest discover -s plugins/genscaff/skills/genscaff/scripts -p "test_*.py"
npm ci --omit=dev --prefix plugins/genscaff/skills/genscaff-release-audit/scripts
npm audit --omit=dev --audit-level=moderate --prefix plugins/genscaff/skills/genscaff-release-audit/scripts
python -m unittest discover -s plugins/genscaff/skills/genscaff-release-audit/scripts -p "test_*.py"
python tools/package_skill.py
```

검증기는 저장소 명령을 기본적으로 재실행하지 않습니다. 정확한 명령을 검사하고 사용자가 저장소를 명시적으로 신뢰한 경우에만 `--execute-approved-commands`를 사용해 주세요. 활성 브라우저 감사는 페이지 JavaScript를 실행하고 외부 요청을 만들 수 있습니다.

## 평가 하네스

`prepare --baseline-skill <previous-core-skill>`을 사용하면 이전 스킬의 고정 사본과 현재 스킬을 비교합니다. PR 및 릴리스 과제는 양쪽에 디자인 선택을 위임하며, 옵션을 생략하면 스킬 미사용 대조군을 사용합니다.

`--suite pilot --case behavior-design-delegated-choice`로 같은 이미지와 요금표를 받는 PC방 과제 한 쌍을 실행할 수 있습니다. 다른 스킬과 비교하면 공통 제품 기준으로 채점합니다. 블라인드 심사에는 화면 크기와 상태를 기록한 브라우저 캡처를 제출합니다. 과제 목록, 캡처 명령과 증거 형식은 [파일럿 평가 절차](../evals/design-preservation.md#matched-product-and-behavior-pilot)에 있습니다.

```shell
python tools/eval_harness.py prepare --suite pr --model gpt-6.2-sol --reasoning medium --output eval-run
python tools/eval_harness.py run --run-dir eval-run
python tools/eval_harness.py blind --run-dir eval-run
python tools/eval_harness.py score --run-dir eval-run
python tools/eval_harness.py validate --run-dir eval-run
```

두 비교군에서 사용할 수 있는 모델 ID와 추론 수준을 고정합니다. 매니페스트에는 두 값과 프롬프트, 스킬, 채점 기준의 해시를 기록합니다. 처음부터 반복할 때는 `run --rerun`이 새 디렉터리를 만들고 `RUN_DIR`을 출력합니다. 블라인드 자료 생성, 판정, 채점, 검증, 패키징에는 이 경로를 사용합니다. 일반 `run`은 완료한 실행을 건너뛰고 중단된 작업공간을 보존한 뒤 해당 실행을 다시 시작합니다.

여러 CLI가 설치되어 있으면 `run --codex-bin <executable>`로 실행 파일을 지정할 수 있습니다. 하네스는 실제 실행 경로와 버전을 기록합니다. `--windows-sandbox elevated|unelevated`, `--jobs 1|2|4`는 실행별 설정이며 이어서 실행할 때 기존 정책을 유지합니다.

모델 실행은 로컬 Codex 인증, 분리된 Git 작업공간, `codex exec --ephemeral --ignore-user-config --ignore-rules --sandbox workspace-write`, JSONL trace 보존을 사용합니다. 실행 원본은 Git에 넣지 않고 릴리스 artifact로 보관하며 요약만 커밋합니다.

## 배포 패키지

릴리스 패키지는 `python tools/package_skill.py --revision HEAD`로 만듭니다. 커밋 해시나 태그도 지정할 수 있습니다. 플러그인과 커밋된 평가 자료의 ZIP은 해당 리비전에 기록된 파일과 줄바꿈을 사용합니다. 각 ZIP에 대응하는 `.sha256` 파일을 함께 생성합니다. `--revision`을 생략하면 패키지 경로에 추가한 미출시 파일까지 현재 작업 트리 상태로 시험할 수 있습니다.

`dist/genscaff-plugin.zip`을 디렉터리에 푼 후 `codex plugin marketplace add <압축을-푼-디렉터리>`와 `codex plugin add genscaff@genscaff-public`을 차례로 실행합니다. CI는 같은 경로로 설치하고 두 스킬을 확인합니다.

`--kind plugin`은 플러그인만 패키징합니다. 기본값인 `--kind all`은 플러그인 매니페스트 버전에 해당하는 평가 기준 자료도 패키징하며 과거 요약은 원래 이름으로 보존합니다. `--kind legacy`는 v2.1에서 지원을 종료했습니다. 하네스 실행 결과를 배포하려면 `--eval-run <실행-디렉터리>`를 지정합니다. 실행은 하네스 검증을 통과해야 하며 평가에 사용한 코어 스킬은 패키지에 들어가는 스킬과 일치해야 합니다. 텍스트 파일은 LF와 CRLF를 모두 지원합니다.
