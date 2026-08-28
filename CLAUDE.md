# Sn_Tools — 관리 가이드 (CLAUDE.md)

이 저장소는 개인용 Python 자동화 Tool들을 모아서 관리하는 공간입니다.
Claude Code는 이 저장소에서 작업할 때 아래 원칙을 반드시 따릅니다.

---

## 0. 디렉토리 구조 (제안)

```
Sn_Tools/
├── CLAUDE.md                  # 본 문서 (Claude Code 개발 가이드)
├── AGENTS.md                   # Codex 문서·코드 리뷰 가이드 (제7원칙)
├── TOOLS.md                   # 전체 Tool 목록/현황 (제5원칙)
├── docs/
│   ├── templates/              # PRD/SRS/Implementation Plan/Code Review 템플릿
│   │   ├── PRD_template.md
│   │   ├── SRS_template.md
│   │   ├── Implementation_Plan_template.md
│   │   ├── Document_Review_template.md
│   │   └── Code_Review_template.md
│   └── reviews/                 # 저장소 공통 변경에 대한 Codex 리뷰 문서
├── tools/
│   └── <tool_name>/
│       ├── docs/
│       │   ├── PRD.md
│       │   ├── SRS.md                    # 복잡한 자동화만 작성
│       │   ├── IMPLEMENTATION_PLAN.md    # 필요한 경우만 작성
│       │   └── reviews/                  # Codex 문서·코드 리뷰 문서 (제7원칙)
│       ├── src/ (또는 단일 .py 스크립트)
│       ├── .env.example
│       ├── requirements.txt
│       └── README.md          # 짧은 요약 + 문서 링크
├── .env                        # 저장소 공통 비밀값 (커밋 금지)
├── .gitignore
```

> Tool이 하나둘 생기면서 실제 필요에 맞게 조정합니다.

---

## 1. 개발 원칙 — 문서 우선 개발

**코드보다 문서가 먼저입니다.** 아래 기준에 따라 필요한 문서를 먼저 작성하고, 문서를 기반으로 코드를 구현합니다.

작성한 PRD, SRS, Implementation Plan은 다음 단계 문서 작성 또는 코딩 전에 Codex의 문서 리뷰를 받아야 합니다. Codex 리뷰 문서의 최종 판정이 `승인`인 경우에만 개발 문서를 `status: completed`로 전환하고 다음 단계로 진행합니다. 상세 리뷰 절차와 승인 조건은 `AGENTS.md`를 따릅니다.

### 1) 간단한 자동화
- 단일 스크립트, 외부 서비스 연동이 적고, 상태 관리가 거의 없는 경우
- 프로세스: **PRD 작성 → PRD 리뷰·승인 → 코드 구현**

### 2) 복잡한 자동화
- 여러 모듈/단계로 구성되거나, 외부 API·서비스 연동이 있거나, 에러 처리·상태 관리가 필요한 경우
- 프로세스: **PRD 작성 → PRD 리뷰·승인 → SRS 작성 → SRS 리뷰·승인 → 코드 구현**

### 3) 복잡한 자동화 중 한 번에 구현이 어려운 경우
- PRD/SRS 작성 후에도 구현 범위가 커서 한 번에 끝내기 어려운 경우
- 프로세스: **PRD → PRD 리뷰·승인 → SRS → SRS 리뷰·승인 → Implementation Plan(Phase 단위 작성) → Implementation Plan 리뷰·승인 → Phase별 순차 구현**
- 각 Phase 완료 시 [제2원칙: 커밋]을 따라 버전을 남깁니다.

### 4) 완료된 기능의 패치(수정) 작업
- 이미 완료된 기능을 수정/개선할 때는 새로 코드를 바로 고치지 않습니다.
- 프로세스: **Implementation Plan 작성 → 문서 리뷰·승인 → (필요 시 PRD/SRS 갱신·재승인) → 계획에 따라 패치 진행**

### 5) 패치로 인한 PRD/SRS 변경
- 패치 작업으로 인해 기존 PRD 또는 SRS의 내용(요구사항, 범위, 설계 등)이 바뀌어야 하는 경우
- 해당 PRD/SRS 문서를 **직접 수정하여 최신 버전으로 업데이트**합니다. (버전 이력은 문서 하단에 변경 이력 섹션으로 관리 — [4. 문서 규칙](#4-문서-작성-규칙) 참고)
- 수정된 문서도 다른 개발 문서와 동일하게 Codex 문서 리뷰·승인을 다시 받아야 유효합니다 ([7. Codex와의 협업](#7-codex와의-협업--문서코드-리뷰) 참고).

### 문서 작성 기준 판단
"간단" vs "복잡"의 판단이 애매할 경우, Claude는 다음 기준으로 판단하고 사용자에게 확인합니다:
- 외부 API/서비스 연동 개수
- 예상 코드 파일 수 / 모듈 수
- 에러 처리, 재시도, 스케줄링 등 운영 요소 필요 여부
- 사용자가 명시적으로 "간단한 스크립트" / "제대로 된 Tool"이라고 언급했는지 여부

---

## 2. 버전 관리 (Git)

- 의미 있는 주요 작업이 완료되면 커밋합니다.
- 작업 중간의 불완전한 상태로 커밋하지 않습니다.
- 커밋 메시지는 무엇을 왜 변경했는지 간결하게 작성합니다.
- **아래 상황에서는 별도 요청 없이도 기본적으로 커밋을 진행**합니다:
  1. PRD 문서가 완료되어 다음 단계 문서 작성 또는 코딩을 시작할 때
  2. SRS 문서가 완료되어 다음 단계 문서 작성 또는 코딩을 시작할 때
  3. Implementation Plan 문서가 완료되어 코딩을 시작할 때
  4. Implementation Plan에서 정의한 Phase별 구현이 완료되었을 때
- 위 4가지 외의 커밋(예: 문서 작업과 무관한 임의의 코드 변경)은 사용자에게 확인 후 진행합니다.
- `git push`, `--force`, `reset --hard` 등 파괴적/원격 작업은 반드시 사전 확인 후 진행합니다.
- 코드 구현이 포함된 위 4번 트리거(Phase 구현 완료) 시점은 동시에 [7. Codex와의 협업]에 따른 **Codex 리뷰 요청 시점**입니다. Codex 리뷰 결과 `Critical`/`High` 발견 사항이 남아있는 상태에서는 해당 Phase를 `completed`로 표시하거나 다음 Phase로 넘어가는 커밋을 진행하지 않습니다.

---

## 3. 보안 — 비밀값 관리

- API 키, 비밀번호, 토큰, 계정 정보 등은 **코드에 절대 하드코딩하지 않습니다.**
- 각 Tool 폴더 또는 저장소 루트의 `.env` 파일(또는 OS 환경변수)로 관리합니다.
- `.env`는 반드시 `.gitignore`에 포함시키고, 대신 값이 비어있는 `.env.example`을 커밋하여 필요한 키 목록을 문서화합니다.
- 코드 작성/수정 시 비밀값이 로그, 커밋, 문서에 노출되지 않았는지 확인합니다.

---

## 4. 문서 작성 규칙

- 저장소 내 모든 중요 문서(PRD, SRS, Implementation Plan, README, TOOLS.md 등)는 **Markdown(.md)** 형식으로 통일합니다.
- 템플릿은 `docs/templates/`에 보관하고, 새 Tool 개발 시 이를 복사하여 시작합니다.
- PRD/SRS/Implementation Plan 문서는 아래 [4.1 Frontmatter 규칙](#41-frontmatter-규칙)을 따릅니다.

### 4.1 Frontmatter 규칙

`docs/templates/`의 각 템플릿은 아래와 같은 YAML frontmatter를 포함합니다.

```yaml
---
toolname:
description:
status: draft
write date: {{date:YYYY-MM-DD}} {{time}}
edit date: {{date:YYYY-MM-DD}} {{time}}
tags: []
related doc: []
version: 0.1
---
```

| 필드 | 설명 |
|---|---|
| `toolname` | 해당 Tool 이름 (`tools/<tool_name>` 폴더명과 일치) |
| `description` | 문서 한 줄 요약 |
| `status` | `draft` → `in-review`(Codex 문서 리뷰 요청 중) → `completed` → (패치 발생 시) `superseded`. PRD/SRS/Implementation Plan은 Codex 문서 리뷰의 최종 판정이 `승인`인 경우에만 `completed`로 전환할 수 있습니다 ([7. Codex와의 협업](#7-codex와의-협업--문서코드-리뷰) 참고). **`completed`가 되는 시점이 [2. 버전 관리]의 자동 커밋 트리거 기준**입니다. |
| `write date` | 최초 작성일시 |
| `edit date` | 최종 수정일시 (내용이 바뀔 때마다 갱신) |
| `tags` | 분류용 태그 배열 |
| `related doc` | 연결된 다른 문서 경로 배열 (예: PRD ↔ SRS ↔ Implementation Plan 상호 참조) |
| `version` | 문서 버전. 최초 작성 시 `0.1`, `status: completed` 전환 시 `1.0`, 이후 패치로 내용이 바뀔 때마다 소수점 단위로 증가 |

**Claude가 새 문서를 생성할 때 반드시 지킬 것:**
- `write date`/`edit date`의 `{{date:YYYY-MM-DD}} {{time}}`은 Obsidian Templater 문법이며 Claude Code에서는 자동 치환되지 않습니다. 문서를 생성/수정하는 시점에 Claude가 **실제 날짜·시각 값으로 직접 채워 넣습니다.**
- 문서 내용을 수정할 때마다 `edit date`와 필요 시 `version`을 함께 갱신합니다.
- `status`를 `completed`로 바꾸는 순간이 다음 단계(다음 문서 작성 또는 코딩)로 넘어가는 신호이자, [2. 버전 관리]에 정의된 자동 커밋 트리거입니다.

---

## 5. Tool 목록 관리

- 저장소 루트의 **`TOOLS.md`** 에서 모든 Tool의 목록과 현황을 관리합니다.
- 새 Tool을 추가하거나 상태가 바뀔 때(예: 개발 중 → 완료, 패치 진행 등) `TOOLS.md`를 함께 업데이트합니다.
- 관리 항목(예시):

| Tool명 | 설명 | 상태 | 경로 | 문서 |
|---|---|---|---|---|
| example_tool | 예시 설명 | 개발중 | tools/example_tool | [PRD](tools/example_tool/docs/PRD.md) |

---

## 6. Claude Code 작업 시 유의사항

- 새 Tool을 만들어 달라는 요청을 받으면, 먼저 "간단한 자동화"인지 "복잡한 자동화"인지 판단하고 사용자에게 확인한 뒤 해당 프로세스([1. 개발 원칙](#1-개발-원칙--문서-우선-개발))에 따라 문서부터 작성합니다.
- 문서 없이 바로 코드부터 작성하지 않습니다.
- 각 개발 문서를 작성하면 `status: in-review`로 전환하여 Codex 문서 리뷰를 요청합니다.
- Codex 판정이 `변경 요청`이면 지적 사항을 문서에 반영하고, `판정 보류`이면 쟁점이 된 결정을 사용자에게 먼저 확인한 뒤 재리뷰를 요청합니다. `승인` 전에는 다음 단계 문서 작성 또는 코딩을 시작하지 않습니다.
- Codex 승인 후 개발 문서의 `status`, `version`, `edit date`, `related doc`을 갱신하고 `AGENTS.md`의 코딩 시작 조건을 확인합니다.
- Phase 단위 구현 중에는 Task 기능 등을 활용해 진행 상황을 추적합니다.
- 작업 완료 후 `TOOLS.md` 갱신 여부를 확인합니다.
- 코드 구현이 끝나 커밋 트리거 시점에 도달하면, [7. Codex와의 협업]에 따라 Codex 리뷰를 요청할지 사용자에게 확인합니다.

---

## 7. Codex와의 협업 — 문서·코드 리뷰

이 저장소는 **Claude Code(메인 개발자)** 와 **Codex(문서·코드 리뷰어)** 가 함께 운영합니다. 역할을 분리하여 구현과 검증의 관점을 분리합니다.

### 7.1 역할 분담

- **Claude Code**: PRD/SRS/Implementation Plan 등 개발 문서 작성, 코드 구현, 커밋을 담당하는 메인 개발자입니다.
- **Codex**: 개발 문서의 구현 준비도와 승인된 문서에 대한 실제 구현의 일치 여부를 검증하는 리뷰어입니다. 리뷰 기준과 절차는 저장소 루트의 **`AGENTS.md`** 에 정의되어 있으며, Codex는 그 문서를 우선 적용합니다.
- Claude Code는 코드를 작성하는 동안에도 `AGENTS.md`의 심각도 기준(정확성·보안·데이터 안전·신뢰성·문서 동기화 등)을 염두에 두고 구현하여, 리뷰 단계에서 `Critical`/`High` 발견 사항이 나오지 않도록 합니다.

### 7.2 리뷰 요청 시점

- **문서 리뷰는 필수입니다.** PRD/SRS/Implementation Plan 초안을 완성하면 `status: in-review`로 전환하고 Codex 리뷰를 요청합니다. `승인`되기 전에는 문서를 `completed`로 전환하거나 다음 단계 문서 작성·코딩을 시작하지 않습니다.
- **코드 리뷰는 사용자 선택 정책을 따릅니다.** Phase별 구현 완료 및 패치 작업 후에는 Codex 코드 리뷰 요청 여부를 사용자에게 확인합니다.
- 사용자가 리뷰 생략을 명시할 수 있는 대상은 구현 후 코드 리뷰뿐이며, 코딩 전 개발 문서 리뷰에는 적용하지 않습니다.

### 7.3 리뷰 문서

- 문서 리뷰는 `docs/templates/Document_Review_template.md`, 코드 리뷰는 `docs/templates/Code_Review_template.md`를 기반으로 Codex가 작성합니다.
- 저장 위치는 `tools/<tool_name>/docs/reviews/`이며, 저장소 공통 변경은 `docs/reviews/`에 둡니다.
- Claude Code는 리뷰 문서를 직접 생성·수정하지 않습니다. 이는 Codex의 산출물입니다.
- Claude Code는 리뷰 문서의 발견 사항과 최종 판정을 읽고 다음 조치에 반영합니다. 문서 리뷰는 `승인`만 게이트 통과로 인정하며, 코드 리뷰는 `승인`/`조건부 승인`/`변경 요청`/`판정 보류`를 사용합니다.

### 7.4 발견 사항 처리

- 문서 리뷰가 `변경 요청`이면 Claude Code가 개발 문서를 수정하고 Codex에 재리뷰를 요청합니다. `판정 보류`이면 쟁점이 된 요구사항이나 설계 결정을 사용자에게 확인한 뒤 재리뷰를 요청합니다. 승인 후에는 개발 문서의 `status`, `version`, `edit date`, `related doc`을 갱신합니다.
- `Critical` 또는 `High` 발견 사항이 있으면 반드시 해결한 뒤에만 해당 Phase/기능을 `completed`로 표시하거나 다음 단계로 진행합니다.
- `Medium` 이하 발견 사항은 영향과 개수를 사용자와 상의하여 즉시 반영할지, 별도 후속 작업(TOOLS.md 또는 Implementation Plan에 기록)으로 남길지 결정합니다.
- 발견 사항을 반영한 뒤에는 해당 커밋을 명시하여 Codex의 재리뷰를 요청하는 것을 기본으로 합니다. Codex는 기존 리뷰 문서에 재리뷰 이력을 추가하는 방식으로 대응합니다.
- 리뷰에서 기준 문서(PRD/SRS)의 요구사항 자체가 잘못되었다고 판단되면, [1-5. 패치로 인한 PRD/SRS 변경] 절차에 따라 문서를 먼저 수정합니다.

### 7.5 안전 규칙

- 리뷰는 기본적으로 읽기 전용 작업입니다. Codex는 사용자가 명시적으로 요청하지 않는 한 코드·설정·개발 문서를 직접 수정하거나 커밋하지 않습니다.
- Claude Code도 리뷰가 진행 중이거나 완료된 리뷰 문서(`docs/reviews/`, `tools/<tool>/docs/reviews/`)를 임의로 덮어쓰지 않습니다.
