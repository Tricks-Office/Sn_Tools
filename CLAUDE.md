# Sn_Tools — 관리 가이드 (CLAUDE.md)

이 저장소는 개인용 Python 자동화 Tool들을 모아서 관리하는 공간입니다.
Claude Code는 이 저장소에서 작업할 때 아래 원칙을 반드시 따릅니다.

---

## 0. 디렉토리 구조 (제안)

```
Sn_Tools/
├── CLAUDE.md                  # 본 문서
├── TOOLS.md                   # 전체 Tool 목록/현황 (제5원칙)
├── docs/
│   └── templates/              # PRD/SRS/Implementation Plan 템플릿
│       ├── PRD_template.md
│       ├── SRS_template.md
│       └── Implementation_Plan_template.md
├── tools/
│   └── <tool_name>/
│       ├── docs/
│       │   ├── PRD.md
│       │   ├── SRS.md                    # 복잡한 자동화만 작성
│       │   └── IMPLEMENTATION_PLAN.md    # 필요한 경우만 작성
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

### 1) 간단한 자동화
- 단일 스크립트, 외부 서비스 연동이 적고, 상태 관리가 거의 없는 경우
- 프로세스: **PRD 작성 → 코드 구현**

### 2) 복잡한 자동화
- 여러 모듈/단계로 구성되거나, 외부 API·서비스 연동이 있거나, 에러 처리·상태 관리가 필요한 경우
- 프로세스: **PRD 작성 → SRS 작성 → 코드 구현**

### 3) 복잡한 자동화 중 한 번에 구현이 어려운 경우
- PRD/SRS 작성 후에도 구현 범위가 커서 한 번에 끝내기 어려운 경우
- 프로세스: **PRD → SRS → Implementation Plan(Phase 단위 작성) → Phase별 순차 구현**
- 각 Phase 완료 시 [제2원칙: 커밋]을 따라 버전을 남깁니다.

### 4) 완료된 기능의 패치(수정) 작업
- 이미 완료된 기능을 수정/개선할 때는 새로 코드를 바로 고치지 않습니다.
- 프로세스: **Implementation Plan 작성 → 계획에 따라 패치 진행**

### 5) 패치로 인한 PRD/SRS 변경
- 패치 작업으로 인해 기존 PRD 또는 SRS의 내용(요구사항, 범위, 설계 등)이 바뀌어야 하는 경우
- 해당 PRD/SRS 문서를 **직접 수정하여 최신 버전으로 업데이트**합니다. (버전 이력은 문서 하단에 변경 이력 섹션으로 관리 — [4. 문서 규칙](#4-문서-작성-규칙) 참고)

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
| `status` | `draft` → `in-review` → `completed` → (패치 발생 시) `superseded`. **`completed`가 되는 시점이 [2. 버전 관리]의 자동 커밋 트리거 기준**입니다. |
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
- Phase 단위 구현 중에는 Task 기능 등을 활용해 진행 상황을 추적합니다.
- 작업 완료 후 `TOOLS.md` 갱신 여부를 확인합니다.

