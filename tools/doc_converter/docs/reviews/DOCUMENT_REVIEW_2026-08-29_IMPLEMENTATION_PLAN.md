---
toolname: doc_converter
description: doc_converter Implementation Plan 구현 준비도 문서 리뷰
status: completed
write date: 2026-08-29 09:40
edit date: 2026-08-29 10:02
tags: [document-review, implementation-plan]
related doc: [../IMPLEMENTATION_PLAN.md]
version: 1.3
review target: tools/doc_converter/docs/IMPLEMENTATION_PLAN.md
review target version: 0.4 (blob df97d9a1f74b, untracked; baseline 152164e)
reviewer: Codex
verdict: 승인
---

# Document Review: doc_converter / Implementation Plan

## 1. 리뷰 개요

| 항목 | 내용 |
|---|---|
| 리뷰 대상 | `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md` |
| 대상 버전/커밋 | version 0.4 / blob `df97d9a1f74b` / 기준 커밋 `152164e` / 현재 untracked 작업 트리 |
| 문서 종류 | Implementation Plan |
| 리뷰 목적 | 승인된 PRD·SRS 요구사항의 Phase 배정, 구현 순서 및 객관적 완료 기준 검증 |
| 포함 범위 | 계획 전체, FR-1~FR-53 추적성, 테스트·문서·마이그레이션·롤백 계획 |
| 제외 범위 | 실제 구현 코드 |

## 2. 기준 문서

| 문서 | 버전/상태 | 관계 및 적용 기준 |
|---|---|---|
| `AGENTS.md` | 현재 작업 트리 | Implementation Plan 리뷰 절차 및 승인 기준 |
| `CLAUDE.md` | 기준 커밋 `152164e` | Phase 개발·문서 규칙 |
| `tools/doc_converter/docs/PRD.md` | 1.0 / completed | 승인된 제품 요구사항 |
| `tools/doc_converter/docs/SRS.md` | 1.0 / completed | 승인된 FR-1~FR-53 및 테스트 계약 |
| `tools/doc_converter/docs/reviews/DOCUMENT_REVIEW_2026-08-29_SRS.md` | 1.3 / completed / 승인 | SRS 승인 근거 |
| `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md` | 0.4 / in-review | 리뷰 대상 |

## 3. 체크리스트

판정: `충족`, `부분 충족`, `미충족`, `확인 불가`, `해당 없음`

| 검토 항목 | 판정 | 문서 위치 | 근거 및 비고 |
|---|---|---|---|
| 목적과 범위가 명확하다 | 충족 | `IMPLEMENTATION_PLAN.md:14-33` | 공통 기반부터 위험도가 높은 PDF 변환까지 단계적으로 확장하는 이유와 Phase별 목표가 명확하다. |
| 승인된 요구사항이 Phase에 배정되어 있다 | 충족 | `IMPLEMENTATION_PLAN.md:33-38`, `:52-63`, `:89-122` | FR-1~FR-53과 방향별 FR-15·FR-16이 구현·시험 항목에 연결됐다. |
| Phase 범위와 제외 항목이 명확하다 | 충족 | `IMPLEMENTATION_PLAN.md:42-118` | 각 Phase의 신규 엔진, 테스트, 문서 작업과 제외 방향이 구분되어 있다. |
| 완료 기준이 객관적이고 반복 검증 가능하다 | 충족 | `IMPLEMENTATION_PLAN.md:55-67`, `:75-83`, `:95-123` | 자동 테스트·fixture·수동 체크리스트·설치/실행 명령과 Phase별 누적 회귀 게이트가 정의됐다. |
| Phase 간 의존성과 작업 순서가 현실적이다 | 충족 | `IMPLEMENTATION_PLAN.md:132-147` | 공유 계층 변경 가능성을 인정하고 각 Phase에서 전체 누적 회귀를 수행한다. |
| 불확실 요소를 구현 전에 확인한다 | 충족 | `IMPLEMENTATION_PLAN.md:120-130` | 스파이크 방법, 결과 기록, 실패 시 중단·대안·상위 문서 재승인 절차가 정의됐다. |
| 각 Phase 종료 시 실행 가능하고 이전 기능을 보존한다 | 충족 | `IMPLEMENTATION_PLAN.md:80-83`, `:100-103`, `:119-123`, `:155-170` | 누적 회귀, 부분 완료 상태, 선행 스파이크와 실패 분기가 정의됐다. |
| 의존성·문서·마이그레이션·롤백 작업이 포함되어 있다 | 충족 | `IMPLEMENTATION_PLAN.md:45-46`, `:55-58`, `:72-77`, `:108-116`, `:155-170` | 런타임·테스트 의존성, README/TOOLS.md, 마이그레이션 해당 없음, 저장소 전체 롤백 범위가 포함됐다. |

## 4. 요구사항 추적성

| 상위 요구사항/결정 | 현재 문서 항목 | 판정 | 누락·충돌 사항 |
|---|---|---|---|
| FR-1~FR-14, FR-42~FR-44, FR-48~FR-50 | Phase 0 (`:35`, `:44-67`) | 충족 | Markdown image token children 재귀 처리, 공통 파이프라인, md→docx 및 관련 fixture/assertion이 연결됐다. |
| FR-30~FR-35 | Phase 1 (`:36`, `:69-83`) | 충족 | 테스트 전용 pdfplumber 선언, 설치 명령, 이미지 대체 텍스트 검증과 회귀 게이트가 연결됐다. |
| FR-15, FR-16, FR-36~FR-41, FR-47, FR-51~FR-53 | Phase 2 (`:37`, `:85-103`) | 충족 | docx→md의 공개 hyperlink API, 이미지 대체 텍스트, 표·병합·암호화 구현과 시험이 연결됐다. |
| FR-17~FR-29, FR-45~FR-46 및 PDF 측 FR-15·FR-16 | Phase 3 (`:38`, `:105-123`, `:142-147`) | 충족 | 일반 PDF fixture와 별도로 tagged PDF 고정 fixture·선행 스파이크·실패 시 SRS 재승인 분기가 정의됐다. |
| SRS 8장 외부 의존성 | Phase 0~3 및 선확인 (`:45-46`, `:72`, `:75`, `:88`, `:108`, `:125-136`) | 충족 | 설치 가능한 버전 확정 절차, 런타임/테스트 의존성 및 상용 패키지 없는 tagged fixture 전략이 명시됐다. |
| 저장소 운영 문서 및 Phase 커밋 | Phase 0~3 및 중단 시 상태 (`:56-57`, `:75`, `:94`, `:112`, `:149-163`) | 충족 | README/TOOLS.md의 단계별 갱신, 마이그레이션 해당 없음, Phase 커밋 기반 롤백이 정의됐다. |

## 5. 발견 사항

### [High] 존재하지 않는 `markdown-it-py>=13` 제약으로 Phase 0 설치가 실패함

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:45`
- 관련 기준: SRS 8장 외부 의존성, PRD 7장 pip-only 필수 조건, AGENTS.md 3.5 구현 가능성
- 문제: 계획은 `markdown-it-py>=13`을 요구하지만 2026-08-29 기준 공식 PyPI의 최신 릴리스는 4.2.0이며 13.x 릴리스는 존재하지 않는다. JavaScript `markdown-it` 버전과 Python 포트 버전을 혼동한 것으로 보인다.
- 구현에 미치는 영향: `pip install -r requirements.txt`가 만족 가능한 배포 버전을 찾지 못해 공통 파서와 Phase 0 전체를 설치·실행할 수 없다.
- 근거: [markdown-it-py 공식 PyPI 릴리스 이력](https://pypi.org/project/markdown-it-py/)은 최신 4.2.0과 1.x~4.x 이력만 제공한다. 공식 프로젝트의 [릴리스 목록](https://github.com/executablebooks/markdown-it-py/releases)도 동일하다.
- 권장 방향: 설치 스파이크로 `enable("table")` 동작과 Python 3.10 호환성을 확인한 실제 `markdown-it-py` 버전 범위를 사용한다. 스파이크 전의 자리표시자라면 설치 불가능한 값 대신 `버전 스파이크 후 확정`으로 명시하고 승인 전 확정한다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:45`에서 존재하지 않는 13.x 제약을 제거하고, PyPI에 존재하며 Python 3.10과 table 규칙을 검증한 버전으로 스파이크 후 확정하도록 수정했다.

### [Medium] FR-16을 Markdown 입력 공통 모듈에만 배정해 모든 방향의 표시 텍스트 보존을 보장하지 못함

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:30`, `:46-48`, `:69-93`
- 관련 기준: `SRS.md:66` FR-16, AGENTS.md 3.4·3.5 요구사항 추적성
- 문제: FR-16은 네 방향 모두에서 비범위 인라인 서식과 이미지의 표시/대체 텍스트를 남기도록 요구하지만, 계획은 이를 Phase 0의 Markdown 파싱 모듈에만 배정한다. DOCX/PDF 입력 엔진의 링크 텍스트·이미지 대체 텍스트 처리와 방향별 검증은 Phase 2·3에 없다.
- 구현에 미치는 영향: docx→md 또는 PDF→md가 이미지 객체만 제거하거나 일반 문단 텍스트만 읽을 경우, 대체 텍스트나 링크 표시 텍스트가 누락되어 필수 FR과 PRD의 텍스트 무손실 기준을 위반할 수 있다.
- 근거: `SRS.md:66`은 “어느 방향이든”을 명시하지만 Phase 2·3 범위와 DoD에는 FR-16이 없으며, Phase 3 완료 시 전체 FR 구현을 선언한다(`IMPLEMENTATION_PLAN.md:94`).
- 권장 방향: FR-16을 적용 방향별 구현 항목으로 나누고, 적어도 md→PDF, md→docx, docx→md, PDF→md 각각의 링크/인라인 서식/이미지 대체 텍스트 fixture와 기대 결과를 Phase DoD에 연결한다. 기술적으로 추출 불가능한 방향이 있다면 SRS 범위를 먼저 수정·재승인한다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:51`, `:62`, `:90-101`에서 Markdown 및 DOCX 처리는 보강됐다. 그러나 `:109`는 PDF 이미지를 추출하지 않으므로 대체 텍스트 처리도 불필요하다고 단정한다. `pdfplumber` 공식 [Structure Tree 문서](https://github.com/jsvine/pdfplumber/blob/stable/docs/structure.md)는 태그된 PDF 이미지의 `alt_text`가 구조 트리에 제공될 수 있음을 명시하므로 SRS FR-16과 충돌한다. Markdown 이미지 대체 텍스트에 대한 명시적 fixture/assertion도 `:64-65`, `:74-81`에 없다.
- 재리뷰 근거(0.3): PDF·DOCX·Markdown 방향별 구현과 fixture는 `IMPLEMENTATION_PLAN.md:52`, `:66`, `:73-82`, `:92-103`, `:111-119`에 추가됐다. 다만 `:52`는 파싱 직후 `image` 토큰의 `alt` 속성을 읽도록 표현한다. 공식 markdown-it-py 렌더러는 image token의 `children`을 `renderInlineAsText()`로 처리한 뒤 렌더링 시점에 `alt` 속성을 설정하므로, custom 변환기는 children/content에서 대체 텍스트를 취득해야 한다([공식 renderer 소스](https://markdown-it-py.readthedocs.io/en/latest/_modules/markdown_it/renderer.html)). 이 구현 지침이 수정될 때까지 Open이다.
- 재리뷰 근거(0.4): `IMPLEMENTATION_PLAN.md:52`에서 image token의 `children`에 인라인 일반 텍스트 변환을 재귀 적용하도록 공식 렌더러 동작과 일치시켰다. `:66`, `:73-82`, `:92-103`, `:111-122`의 방향별 자동 검증도 유지됐다.

### [Medium] 이후 Phase가 공유 계층을 변경하는데 누적 회귀 게이트가 없음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:65-67`, `:80-94`, `:107-123`
- 관련 기준: AGENTS.md 3.4 “각 Phase 종료 시 기존 기능을 깨뜨리지 않음”, SRS FR-1~FR-16·FR-48~FR-50
- 문제: Phase 1~3 완료 기준은 새 방향의 시나리오만 확인한다. 그러나 모든 Phase가 공통 GUI·디스패치·상태 파이프라인·저장·Markdown 생성/파싱 계층과 `requirements.txt`를 공유하고, Phase 3은 Phase 2의 FR-15 함수를 재사용한다. 그럼에도 `:122-123`은 이전 방향 코드를 수정하지 않으므로 회귀가 없다고 단정한다.
- 구현에 미치는 영향: 새 탭 연결, 공통 함수 변경 또는 의존성 갱신으로 이미 완료된 방향이 깨져도 해당 Phase가 완료로 판정될 수 있다.
- 근거: 계획 스스로 Phase 0 공통 골격 위에 엔진을 추가한다고 정의하고(`:107-109`), Phase 2의 공통 함수를 Phase 3이 재사용한다고 명시한다(`:113-114`).
- 권장 방향: Phase 1부터 각 DoD에 “신규 시나리오 + 이전 모든 Phase의 자동화 테스트/최소 smoke test 재실행”을 넣고, 전체 4방향·공통 FR 회귀 스위트를 Phase 3 게이트로 둔다. `:122-123`의 무회귀 단정은 검증 기반 설명으로 수정한다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:26-29`, `:79`, `:99`, `:116`, `:143-147`에 공유 계층 변경 가능성과 Phase별 전체 테스트 재실행이 명시됐다.

### [Medium] 테스트 산출물과 실행·판정 방법이 없어 DoD를 반복 재현할 수 없음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:53-67`, `:80-94`
- 관련 기준: AGENTS.md 3.4 완료 기준·테스트 계획, `SRS.md:228-260` 테스트 시나리오
- 문제: 계획은 SRS 시나리오가 “동작함”이라고만 하고, 테스트 코드/fixture 생성 작업, 실행 명령, GUI 자동화와 수동 검증의 구분, 결과 증적을 정의하지 않는다. Phase 1의 한글·레이아웃 판정은 기록 기준 없는 육안 확인뿐이다.
- 구현에 미치는 영향: 같은 입력과 assertion으로 재검증하기 어렵고, Phase 완료 및 재리뷰에서 구현자가 임의로 성공을 판정할 수 있다.
- 근거: SRS는 입력과 기대 결과를 제공하지만 계획에는 이를 구현할 테스트 경로·명령·fixture 목록이 없다.
- 권장 방향: Phase 0에서 테스트 구조와 공통 fixture를 만들고, 각 Phase에 자동 테스트 파일·실행 명령·통과 조건을 명시한다. GUI/시각 검증이 필요한 항목은 수동 체크리스트, 기준 fixture, 결과 저장 위치를 정하고 가능한 구조·텍스트 assertion은 자동화한다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:33-38`, `:54-55`, `:64-65`, `:74-81`, `:93-101`, `:111-118`에 Phase별 테스트 파일, fixture 생성기, 고정 실행 명령, 자동/수동 판정 및 증적 위치가 추가됐다. 테스트 의존성 누락은 별도 신규 발견 사항으로 분리한다.

### [Medium] SRS의 최소 버전 계약을 `requirements.txt`에 반영하는 작업이 없음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:39-40`, `:59-60`, `:71-72`, `:85-86`, `:100`
- 관련 기준: `SRS.md:214-226` 외부 의존성, 특히 `SRS.md:219`의 `python-docx` 1.2.0 이상
- 문제: 계획은 패키지 이름만 추가하도록 하고 버전 범위 또는 검증된 버전 고정 정책을 정하지 않는다. 설치 스파이크 결과를 `requirements.txt` 계약에 반영하는 단계도 없다.
- 구현에 미치는 영향: `iter_inner_content()`가 없는 구버전 설치 또는 향후 비호환 버전 유입으로 구현·테스트 결과가 환경마다 달라질 수 있다.
- 근거: SRS는 `python-docx` 최소 1.2.0을 명시하지만 계획의 Phase 0 작업은 무버전 `python-docx` 추가로만 되어 있다.
- 권장 방향: 최소한 `python-docx>=1.2.0`을 반영하고, 스파이크에서 검증한 모든 직접 의존성의 버전/범위를 기록하여 재현 가능한 설치 정책을 Phase 0 산출물로 둔다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:45`, `:71`, `:86`, `:106`, `:124`에 SRS 최소 버전, 스파이크 결과 및 직접 의존성 버전을 `requirements.txt`에 반영하는 정책이 추가됐다. 개별 제약값 오류와 테스트 의존성은 신규 발견 사항으로 분리한다.

### [Medium] 새 Tool의 사용·목록 문서 갱신이 구현 범위에서 누락됨

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:37-94`
- 관련 기준: AGENTS.md 3.4 테스트·문서 갱신, `CLAUDE.md:145-153`, `tools/README.md:3-18`
- 문제: 계획에는 `tools/doc_converter/README.md` 작성과 저장소 Tool 목록 갱신 작업이 없다. 현재 해당 README와 루트 `TOOLS.md`도 존재하지 않는다.
- 구현에 미치는 영향: 설치·실행·지원 범위·알려진 제한을 사용자가 확인할 수 없고 저장소의 Tool 현황 관리 기준을 충족하지 못한 채 완료될 수 있다.
- 근거: `tools/README.md`는 각 Tool 구조에 `README.md`와 `requirements.txt`를 두고 전체 목록을 루트 `TOOLS.md`에서 관리하도록 명시한다.
- 권장 방향: 적절한 Phase에 설치/실행/입출력/제약/상태를 담은 Tool README 작성과 `TOOLS.md` 생성·상태 갱신을 포함하고, 최종 Phase DoD에서 문서와 실제 CLI/GUI 동작을 대조한다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:56`, `:66`, `:75`, `:94`, `:112`, `:118`에 README와 TOOLS.md의 생성·단계별 갱신·최종 대조가 포함됐다.

### [Medium] Phase별 마이그레이션 해당 여부와 복구 가능한 롤백 경계가 정의되지 않음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:96-123`
- 관련 기준: AGENTS.md 3.4 테스트·문서·마이그레이션·롤백 계획, `CLAUDE.md:56-59` Phase별 버전 기록
- 문제: 중단 시 사용 가능한 기능은 설명하지만, 마이그레이션이 없는지 여부, 실패한 Phase를 되돌릴 버전/커밋 경계, 의존성 및 생성 파일 처리 원칙이 없다.
- 구현에 미치는 영향: Phase 도중 공유 계층이나 의존성 변경이 실패하면 이전 정상 상태로 복구할 기준이 없고, 생성된 사용자 출력물을 정리 대상으로 오인할 위험이 있다.
- 근거: `:116-123`은 중단 상태만 설명하며 롤백 절차나 Phase 완료 버전을 정의하지 않는다.
- 권장 방향: 데이터·설정 마이그레이션은 해당 없음인지 명시하고, 각 Phase DoD 통과 후 버전/커밋을 롤백 지점으로 남기며 실패 시 코드·의존성만 직전 지점으로 복구하고 사용자 입력·출력은 자동 삭제하지 않는 원칙을 추가한다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:57`, `:151-163`에 마이그레이션 해당 없음, Phase 완료 커밋, 코드·의존성 복구 범위와 사용자 산출물 보존 원칙이 추가됐다.

### [Medium] Phase 1 자동 테스트에 필요한 의존성이 해당 Phase 설치 범위에 없음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:45`, `:54`, `:71-74`, `:106`
- 관련 기준: AGENTS.md 3.4 Phase별 실행 가능성·객관적 DoD, SRS 8장 외부 의존성
- 문제: Phase 1의 `test_md_to_pdf.py`는 생성 PDF를 `pdfplumber`로 다시 읽도록 계획했지만 `pdfplumber`는 Phase 3에서야 `requirements.txt`에 추가된다. 또한 전체 테스트 실행에 필수인 `pytest`를 어느 의존성 파일에도 추가하지 않는다.
- 구현에 미치는 영향: 깨끗한 Phase 0/1 환경에서는 계획된 `pytest tools/doc_converter/tests -v`가 import 또는 명령 부재로 실패하여 Phase DoD를 실행할 수 없다.
- 근거: `:54`에서 pytest를 고정 실행 명령으로 정하고 `:74`에서 pdfplumber 기반 assertion을 요구하지만, Phase 0은 python-docx/markdown-it-py, Phase 1은 reportlab만 추가하며 pdfplumber는 `:106`의 Phase 3 항목이다. 저장소에도 공통 `pyproject.toml`이나 `requirements-dev.txt`가 없다.
- 권장 방향: Phase 0에 `requirements-dev.txt` 등 테스트 의존성 파일을 만들고 `pytest`와 Phase 1부터 필요한 `pdfplumber`를 선언하거나, Phase 1에서 이미 선언된 패키지만 사용하는 검증법으로 바꾼다. 각 Phase 설치 명령에 런타임·테스트 의존성을 모두 포함한다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:46`, `:75-81`, `:118`에 `requirements-dev.txt`, pytest, Phase 1 pdfplumber 및 런타임·테스트 의존성 설치 명령이 추가됐다.

### [Medium] 오픈소스 ReportLab으로 태그된 PDF fixture를 생성할 수 없음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:55`, `:111-113`, `:119`
- 관련 기준: SRS FR-16, AGENTS.md 3.4 객관적 DoD·구현 가능성, PRD 7장 pip-only 제약
- 문제: 계획은 모든 PDF fixture를 `reportlab`으로 재생성하면서 태그된 PDF의 이미지 `alt_text` 보존 테스트도 같은 생성기에 포함한다. 그러나 PDF 구조 태깅은 오픈소스 ReportLab이 아니라 상용 ReportLab Plus 4의 기능이다.
- 구현에 미치는 영향: 승인된 오픈소스 의존성만 설치한 환경에서는 FR-16용 tagged PDF fixture를 생성할 수 없어 Phase 3의 자동 테스트와 최종 DoD를 재현할 수 없다.
- 근거: ReportLab 공식 [PDF Accessibility 문서](https://docs.reportlab.com/pdf-accessibility/)는 태깅 기능이 상용 ReportLab Plus 4 이상에서만 제공된다고 명시한다. 계획은 외부 상용 패키지를 의존성에 포함하지 않으며 `:113`은 PDF fixture를 reportlab으로 생성한다고 한다.
- 권장 방향: 라이선스상 저장소 포함이 가능한 고정 tagged PDF fixture를 출처·생성 절차와 함께 보관하거나, 승인된 pip-only 오픈소스 도구로 structure tree/alt text가 있는 PDF를 만드는 생성기를 확정해 의존성·스파이크에 추가한다. 재현 가능한 방법을 찾지 못하면 FR-16의 PDF 범위를 SRS에서 재결정하고 재승인한다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:113-115`, `:122`, `:133`에서 일반 PDF fixture와 분리된 raw PDF 고정 fixture, 구조 설명 sidecar, Phase 3 선행 실현 가능성 스파이크 및 실패 시 SRS 수정·재승인 절차를 정의했다. 상용 ReportLab Plus를 암묵적으로 요구하지 않는다.

### [Low] 기술 스파이크 실패 시 의사결정과 재승인 조건이 없음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:96-103`
- 관련 기준: AGENTS.md 3.4 불확실한 기술 요소의 구현 전 확인, PRD `:98-102` pip-only 제약
- 문제: 확인 대상과 방법은 있으나 wheel 설치, 한글 렌더링, OOXML 번호, PDF 좌표 가정이 실패할 때 해당 Phase를 중단할지, 대체 기술을 선택할지, 상위 문서를 재승인할지 정하지 않았다.
- 구현에 미치는 영향: 필수 제약이 깨진 상태에서 임시 우회 구현을 진행하거나 승인된 SRS와 다른 기술을 문서 갱신 없이 채택할 수 있다.
- 근거: 표의 열은 확인 방법과 시점까지만 있고 실패 분기 및 산출물이 없다.
- 권장 방향: 각 스파이크에 통과 기준·결과 기록 위치·실패 시 `Phase 중단 → 대안 평가 → PRD/SRS 영향 시 재리뷰` 절차를 추가한다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:122-130`에 실패 시 Phase 중단, 대안 검토, SRS 변경 시 재승인, 결과 기록 위치가 추가됐다.

### [Low] Implementation Plan에서 현재 리뷰 문서로의 역링크가 없음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:8`
- 관련 기준: AGENTS.md 3.3 관련 문서 상호 연결
- 문제: 계획의 `related doc`에는 PRD와 SRS만 있고 이 리뷰 문서가 없다.
- 구현에 미치는 영향: 승인 근거의 양방향 추적 조건을 충족하지 못한다.
- 근거: 리뷰 문서는 `tools/doc_converter/docs/reviews/DOCUMENT_REVIEW_2026-08-29_IMPLEMENTATION_PLAN.md`에 생성되어 있다.
- 권장 방향: 수정본의 `related doc`에 `reviews/DOCUMENT_REVIEW_2026-08-29_IMPLEMENTATION_PLAN.md`를 추가한다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:8`에 현재 리뷰 문서 경로가 추가됐다.

### [Low] `python-docx` 1.2.0의 하이퍼링크 API 동작을 잘못 전제함

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:90`
- 관련 기준: SRS FR-16, AGENTS.md 3.5 외부 라이브러리 사양 검증·유지보수성
- 문제: 계획은 기본 `paragraph.text`가 `<w:hyperlink>` 텍스트를 건너뛴다고 설명하지만, SRS가 요구하는 python-docx 1.2.0에서는 `Paragraph.text`가 하이퍼링크 표시 텍스트를 포함하고 `Paragraph.iter_inner_content()`가 Run과 Hyperlink를 문서 순서대로 제공한다.
- 구현에 미치는 영향: 불필요한 저수준 XML 순회는 공개 API보다 유지보수성이 낮고, 기존 텍스트 수집과 함께 사용할 경우 링크 텍스트 중복 또는 순서 오류를 만들 수 있다.
- 근거: [python-docx 1.2.0 Hyperlink 문서](https://python-docx.readthedocs.io/en/latest/dev/analysis/features/text/hyperlink.html)와 [Text API](https://python-docx.readthedocs.io/en/latest/api/text.html)는 `paragraph.text`의 하이퍼링크 포함 및 `iter_inner_content()`의 Run/Hyperlink 순회 기능을 명시한다.
- 권장 방향: 표시 텍스트는 공개 API인 `paragraph.text` 또는 문서 순서가 필요한 경우 `paragraph.iter_inner_content()`/`Hyperlink.text`로 처리하고, 이미지 대체 텍스트처럼 공개 API가 부족한 부분에만 제한적으로 XML을 사용하도록 계획을 수정한다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:92`에서 `Paragraph.text`/`iter_inner_content()`를 사용하고 이미지 대체 텍스트에만 XML 접근을 제한하도록 수정했다.

### [Low] PDF→md에서 FR-15의 특수문자 이스케이프 통합 검증이 없음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:87`, `:108`, `:111`, `:116-117`, `:140-141`
- 관련 기준: `SRS.md:65`, `:82` FR-15·FR-27, AGENTS.md 3.5 요구사항-테스트 연결
- 문제: Phase 2에서 공통 표 이스케이프 함수를 만들고 Phase 3에서 재사용한다고 설명하지만, PDF 표 셀에 파이프·백슬래시·줄바꿈이 있는 fixture와 결과 assertion은 Phase 3 테스트 목록에 없다.
- 구현에 미치는 영향: PDF 엔진이 공통 함수를 호출하지 않거나 셀 정규화 순서를 잘못 적용해도 docx→md 단위 테스트와 일반 PDF 표 테스트만으로는 발견되지 않을 수 있다.
- 근거: SRS FR-15는 PDF→md와 docx→md 양쪽에 적용되지만 SRS 9장의 명시적 특수문자 시나리오는 docx→md에만 있고, 계획도 이를 PDF fixture로 보완하지 않는다.
- 권장 방향: `test_pdf_to_md.py`에 파이프·백슬래시·셀 내부 줄바꿈이 있는 PDF 표 fixture를 추가하고 FR-15 치환 순서와 Markdown 열 구조를 assertion한다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:113`, `:119`에 파이프·백슬래시·줄바꿈이 있는 PDF 표 fixture와 FR-15 assertion이 추가됐다.

### [Low] 롤백 범위가 새 테스트 의존성·문서 변경을 제외함

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md:160-165`
- 관련 기준: AGENTS.md 3.4 롤백 계획, `IMPLEMENTATION_PLAN.md:46`, `:57`, `:75`, `:77`, `:96`, `:114`
- 문제: 롤백 설명은 코드와 `requirements.txt`만 직전 Phase로 되돌리도록 하지만, 각 Phase는 `requirements-dev.txt`, README, TOOLS.md, 수동 테스트 체크리스트도 변경한다.
- 구현에 미치는 영향: 실패한 Phase를 롤백해도 테스트 의존성과 사용자 문서가 실패한 Phase 상태로 남아 실제 코드 범위와 불일치할 수 있다.
- 근거: Phase 1은 `requirements-dev.txt`에 pdfplumber를 추가하고 README를 수정하지만, 롤백 대상은 `:162`에서 코드와 `requirements.txt`로 한정된다.
- 권장 방향: 사용자 생성 입출력은 보존하되, 실패한 Phase가 변경한 모든 저장소 파일(코드, 런타임·개발 의존성, README/TOOLS.md, 체크리스트)을 직전 Phase 커밋 기준으로 복구하도록 범위를 수정한다.
- 재리뷰 근거: `IMPLEMENTATION_PLAN.md:164-170`에서 코드, 런타임·개발 의존성, README/TOOLS.md, 체크리스트, 테스트/fixture를 포함한 해당 Phase의 모든 저장소 변경을 롤백 대상으로 명시하고 사용자 산출물만 보존하도록 했다.

## 6. 확인 필요 사항과 가정

| 항목 | 필요한 결정/정보 | 결정 주체 | 구현 전 필수 여부 |
|---|---|---|---|
| FR-16 Markdown 이미지 대체 텍스트 | image token children의 plain text 재귀 처리로 해결됨 | 해당 없음 | 아니오 |
| 태그된 PDF fixture | raw PDF 고정 fixture와 Phase 3 선행 스파이크·실패 분기로 통제됨 | Claude Code | Phase 3 착수 전 필수 |
| 테스트 의존성 | `requirements-dev.txt`에 pytest·Phase 1 pdfplumber를 두는 것으로 해결됨 | 해당 없음 | 아니오 |
| 의존성 버전 | 설치 불가능한 `markdown-it-py>=13` 제거 및 스파이크 후 확정으로 해결됨 | 해당 없음 | 아니오 |
| 마이그레이션 | 신규 Tool이므로 `해당 없음`으로 확인됨(`IMPLEMENTATION_PLAN.md:151-152`) | 해당 없음 | 아니오 |
| 외부 서비스·자격 증명 | 없음(`SRS.md:212-213`) | 해당 없음 | 아니오 |

- Implementation Plan 승인에 필요한 미결정 사항 없음.
- 구현·패키지 설치·fixture 생성 검증은 미실행: 이번 요청은 문서 재리뷰이며, 각 Phase의 스파이크와 테스트가 실행 게이트로 계획되어 있다.
- 잔여 위험: raw PDF tagged fixture 작성 가능성과 `pdfplumber`의 `alt_text` 인식은 Phase 3 선행 스파이크 결과에 의존한다. 실패하면 계획에 따라 Phase 3을 중단하고 SRS 변경·재승인을 거쳐야 한다.

## 7. 최종 판정

- 판정: `승인`
- 구현 준비 상태: `승인`
- 근거: 누적 발견 사항 14건(High 1, Medium 8, Low 5)이 모두 해소됐다. FR-1~FR-53의 Phase 배정, 방향별 FR-15·FR-16, 테스트·회귀·문서·의존성·스파이크·마이그레이션·롤백이 구현 가능한 수준으로 연결됐다.
- 승인 전 필수 조치: 없음. Claude Code가 승인된 내용으로 Implementation Plan frontmatter를 완료 상태로 갱신해야 한다.
- 승인으로 통과되는 구현 범위: Implementation Plan 0.4에 정의된 doc_converter Phase 0~3 전체 범위.

## 8. Claude Code 인계 사항

- 수정해야 할 문서 항목: 내용 수정 없음. 승인 반영을 위한 frontmatter 상태·버전·실제 `edit date` 갱신만 필요하다.
- 함께 갱신해야 할 관련 문서: 없음. Phase 스파이크가 SRS 요구사항 변경을 요구할 때만 해당 SRS를 수정·재리뷰한다.
- 승인 후 다음 단계: Implementation Plan을 `status: completed`, `version: 1.0` 이상으로 전환하고 상호 링크를 확인한 뒤 Phase 0 구현을 시작한다.
- 코딩 시작 가능 여부: Implementation Plan frontmatter 갱신 후 `가능`

## 9. 재리뷰 이력

| 일시 | 대상 버전/커밋 | 확인 내용 | 발견 사항 상태 | 판정 |
|---|---|---|---|---|
| 2026-08-29 09:40 +08:00 | 0.1 / `152164e` / blob `a7506f45655d` | 최초 리뷰 시작 | 검토 중 | pending |
| 2026-08-29 09:42 +08:00 | 0.1 / `152164e` / blob `a7506f45655d` | FR-1~FR-53 Phase 배정, Phase 의존성·DoD·테스트·문서·의존성·롤백 검토 | Medium 6, Low 2 Open | 변경 요청 |
| 2026-08-29 09:49 +08:00 | 0.2 / `152164e` / blob `e3db22383980` | 기존 8건 재검증 및 외부 라이브러리 공식 사양·신규 변경 검토 | 기존 Medium 5·Low 2 Resolved; High 1, Medium 2, Low 2 Open | 변경 요청 |
| 2026-08-29 09:57 +08:00 | 0.3 / `152164e` / blob `0a7b8740c2a3` | 직전 Open 5건 재검증, Markdown image token 및 ReportLab tagged PDF 공식 사양 검토 | 직전 High 1·Medium 1·Low 2 Resolved; Medium 2, Low 1 Open | 변경 요청 |
| 2026-08-29 10:02 +08:00 | 0.4 / `152164e` / blob `df97d9a1f74b` | 직전 Open 3건 및 전체 추적성·Phase 게이트 재검증 | 전체 14건 Resolved | 승인 |
