---
toolname: doc_converter
description: doc_converter Phase 2 (docx→md) 구현 코드 리뷰
status: completed
write date: 2026-08-29 12:30
edit date: 2026-08-29 13:05
tags: [code-review, phase-2]
related doc: [../PRD.md, ../SRS.md, ../IMPLEMENTATION_PLAN.md]
version: 1.1
review target: commit 4772a03 (doc_converter: implement Phase 2 (docx->md))
reviewer: Codex
verdict: 승인
---

# Code Review: doc_converter / Phase 2

## 1. 리뷰 개요

| 항목 | 내용 |
|---|---|
| 요청 목적 | 승인된 Phase 2 계획과 docx→md 구현의 일치도 및 안전성 검증 |
| 리뷰 대상 | 커밋 `4772a03` |
| 기준 커밋 | `a30170b` (승인된 Phase 1) |
| 포함 범위 | docx→md 엔진·GUI 탭 활성화·의존성·fixture·테스트·README·수동 검증 기록 및 기존 방향 회귀 영향 |
| 제외 범위 | Phase 3의 PDF→md 구현 |

## 2. 기준 문서

| 문서 | 버전/상태 | 이번 리뷰의 기준 |
|---|---|---|
| `tools/doc_converter/docs/PRD.md` | v1.0 / completed | 변환 목적, 성공·실패 기준, 데이터 안전 |
| `tools/doc_converter/docs/SRS.md` | v1.0 / completed | FR-15~16, FR-36~41, FR-47, FR-51~53 및 테스트 시나리오 |
| `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md` | v1.0 / completed | Phase 2 범위, 제외 항목, Definition of Done |

## 3. 요구사항 추적성

판정: `충족`, `부분 충족`, `미충족`, `확인 불가`, `해당 없음`

| 요구사항/완료 기준 | 관련 코드·테스트 | 판정 | 근거 및 비고 |
|---|---|---|---|
| FR-15 (표 셀 이스케이프) | `core/markdown_common.py:203-235`, `tests/test_docx_to_md.py:59-73` | 충족 | 백슬래시·파이프 이스케이프와 줄바꿈 공백 치환을 구현하고 테스트한다 |
| FR-16 (링크 표시 텍스트·이미지 대체 텍스트) | `core/docx_to_md.py:70-80`, `tests/test_docx_to_md.py:135-165` | 충족 | `iter_inner_content()`로 URL 없이 하이퍼링크 텍스트를, `wp:docPr@descr`로 이미지 대체 텍스트를 보존한다 |
| FR-36~40 (문서 순서·제목·목록·표) | `core/docx_to_md.py:83-228`, `tests/test_docx_to_md.py:28-132` | 충족 | `Document.iter_inner_content()`로 순서를 보존하며 Heading·numPr/스타일 폴백 목록·표를 변환한다 |
| FR-41 (이미지 추출 제외) | `core/docx_to_md.py:70-80`, `tests/test_docx_to_md.py:151-165` | 충족 | 이미지 파일·마크다운 이미지 문법은 출력하지 않고 alt text만 보존한다 |
| FR-47 (암호화·손상 DOCX 판정) | `core/docx_to_md.py:36-75`, `tests/test_docx_to_md.py:167-274` | 충족 | OLE 암호화·레거시·비시그니처·손상 ZIP/OOXML을 요구된 상태와 고정 사유로 판정하고 파이프라인 테스트를 추가했다 |
| FR-51~53 (병합 셀·경고) | `core/docx_to_md.py:158-187`, `tests/test_docx_to_md.py:76-105` | 충족 | 가로 중복·세로 후속 행 공백 및 Warning 상태를 구현·검증한다 |
| GUI docx→md 탭 활성화 | `gui/app.py:11-16`, `gui/app.py:47-54` | 충족 | 변환 엔진·사전 검사를 연결하고 탭을 활성화했다 |
| Phase 0~1 회귀 및 Phase 2 DoD | 체크리스트, `tests/` | 충족 | 최신 체크리스트에 정식 pytest 57 passed 실행 기록이 있다. 이번 검토 환경의 독립 재실행 불가는 잔여 위험으로 공개 |

## 4. 발견 사항

### [Medium] ZIP 형식이지만 손상된 DOCX의 실패 사유가 FR-47 계약과 다름

- 상태: `Resolved`
- 위치: `tools/doc_converter/core/docx_to_md.py:36-54`, `tools/doc_converter/tests/test_docx_to_md.py:238-274`
- 관련 기준: `SRS.md` FR-47, SRS 7장 예외 처리
- 문제: 이전에는 ZIP 서명만 확인해 손상된 OOXML의 예외가 일반 문자열로 기록됐다.
- 영향: 수정 전에는 GUI 로그가 요구된 형식 오류 사유와 달랐다.
- 근거/재현: `precheck()`이 ZIP 시그니처 입력을 `Document()`로 실제 개방하고, 예외 시 `손상되었거나 유효하지 않은 DOCX 파일`을 반환하도록 수정됐다. `PK\x03\x04`+무의미한 바이트 입력에 대해 사전 검사와 `convert_single_file()` 모두 실패 상태, 정확한 사유, 출력 미생성을 검증하는 테스트가 추가됐다.
- 권장 방향: 해결됨. DOCX 사전 검사 변경 시 이 ZIP 손상 회귀 테스트를 유지한다.
- 재리뷰: 수정 코드와 사전 검사·파이프라인 두 단계의 회귀 테스트, 정식 pytest 57 passed 기록을 확인해 해결로 판정한다.

## 5. 테스트 및 검증

| 검증 항목 | 명령/방법 | 결과 | 비고 |
|---|---|---|---|
| 변경 범위 검토 | `git diff a30170b 4772a03 -- tools/doc_converter` | 통과 | Phase 2 엔진·GUI·의존성·fixture·테스트·README·체크리스트 변경을 확인 |
| 정식 전체 테스트 | `python -m pytest tools/doc_converter/tests -v` | 통과(실행 기록 확인) | 체크리스트에 2026-08-29 12:16 +08:00, 57 passed / 0 failed / 0 skipped가 기록됨. 이번 검토 환경에는 pytest·olefile이 없어 독립 재실행은 하지 못함 |
| FR-47 ZIP 손상 경로 | 사전 검사·파이프라인 회귀 테스트와 코드 검토 | 통과 | 손상 ZIP을 실제로 개방해 고정 사유를 반환하며 상태·사유·출력 미생성을 검증한다 |
| docx→md 자동 테스트 검토 | `tests/test_docx_to_md.py` 정적 검토 | 통과 | 순서, 이스케이프, 병합, OOXML 목록, 링크·alt text, OLE/비시그니처 판정 시나리오가 있다 |
| 수동/스파이크 기록 | `docs/manual_test_checklist.md` 검토 | 통과(기록) | low-level API 스파이크와 정식 pytest 55 passed 실행 기록이 있다 |
| diff 공백 검사 | `git diff --check` | 통과 | 오류 없음; LF→CRLF 경고만 존재 |

## 6. 문서 및 운영 점검

- [x] README가 docx→md 활성화, 병합 셀 Warning, 암호화/손상 판정을 설명한다.
- [x] `.env.example`은 해당 없음. 외부 서비스·비밀값·환경변수를 사용하지 않는다.
- [x] `requirements.txt`에 `olefile`이 추가돼 FR-47 OLE 판정 코드와 일치한다.
- [x] `TOOLS.md`가 Phase 2 구현·코드 리뷰 대기 상태를 반영한다.
- [x] 로그와 오류 메시지의 DOCX 손상 입력 처리가 SRS 고정 사유와 일치한다.
- [x] 변환 결과는 공통 원자적 저장을 통해 생성되고 입력 원본을 수정·삭제하지 않는다.

## 7. 확인 필요 사항 및 잔여 위험

- 미실행 검증과 사유: 현재 검토 환경에는 pytest·olefile이 없어 정식 57개 테스트를 독립 실행하지 못했다.
- 잔여 위험: 암호화된 OOXML의 OLE 스트림 판정은 실제 암호화 파일 대신 테스트 대역으로 검증됐다.

## 8. 최종 판정

- 판정: `승인`
- 근거: 유일한 Medium 결함은 손상 ZIP을 실제 개방하는 사전 검사와 고정 사유·파이프라인 회귀 테스트로 해결됐다. 체크리스트에 정식 pytest 57 passed 기록이 있어 Phase 2 완료 기준을 충족한다.
- 승인 전 필수 조치: 없음.

## 9. 재리뷰 이력

| 일시 | 대상 커밋 | 확인 내용 | 발견 사항 상태 | 판정 |
|---|---|---|---|---|
| 2026-08-29 12:30 +08:00 | `4772a03` | Phase 2 코드 리뷰 시작 | pending | pending |
| 2026-08-29 12:50 +08:00 | `4772a03` | 구현·요구사항·테스트·문서·스파이크 기록 검토 | Medium 1 Open | 변경 요청 |
| 2026-08-29 13:05 +08:00 | `4772a03` 이후 최신 작업 트리 | 손상 ZIP DOCX 고정 사유·파이프라인 회귀 테스트·정식 pytest 57 passed 기록 재검증 | 모든 발견 사항 Resolved | 승인 |
