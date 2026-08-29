---
toolname: doc_converter
description: doc_converter Phase 1 (md→PDF) 구현 코드 리뷰
status: completed
write date: 2026-08-29 11:45
edit date: 2026-08-29 12:15
tags: [code-review, phase-1]
related doc: [../PRD.md, ../SRS.md, ../IMPLEMENTATION_PLAN.md]
version: 1.1
review target: commit 79940fa (doc_converter: implement Phase 1 (md->PDF))
reviewer: Codex
verdict: 승인
---

# Code Review: doc_converter / Phase 1

## 1. 리뷰 개요

| 항목 | 내용 |
|---|---|
| 요청 목적 | 승인된 Phase 1 계획과 md→PDF 구현의 일치도 및 안전성 검증 |
| 리뷰 대상 | 커밋 `79940fa` |
| 기준 커밋 | `a7b06ba` (승인된 Phase 0) |
| 포함 범위 | md→PDF 엔진·GUI 탭 활성화·의존성·테스트·README·수동 검증 기록 및 Phase 0 회귀 영향 |
| 제외 범위 | Phase 2~3의 docx→md, PDF→md 구현 |

## 2. 기준 문서

| 문서 | 버전/상태 | 이번 리뷰의 기준 |
|---|---|---|
| `tools/doc_converter/docs/PRD.md` | v1.0 / completed | 변환 목적, 성공·실패 기준, 데이터 안전 |
| `tools/doc_converter/docs/SRS.md` | v1.0 / completed | FR-12~14, FR-16, FR-30~35, FR-48~50 및 테스트 시나리오 |
| `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md` | v1.0 / completed | Phase 1 범위, 제외 항목, Definition of Done |

## 3. 요구사항 추적성

판정: `충족`, `부분 충족`, `미충족`, `확인 불가`, `해당 없음`

| 요구사항/완료 기준 | 관련 코드·테스트 | 판정 | 근거 및 비고 |
|---|---|---|---|
| FR-12 (UTF-8 및 오류 사유) | `core/md_to_pdf.py`, `tests/test_md_to_pdf.py:117-135` | 충족 | 공통 UTF-8 로더·파이프라인을 재사용하고, 디코딩 실패의 상태·사유·출력 미생성을 테스트한다 |
| FR-13~14, FR-16 (Markdown 파싱·표시 텍스트·이미지 제외) | `core/markdown_common.py`, `core/md_to_pdf.py`, `tests/test_md_to_pdf.py:85-114` | 충족 | 공통 파서를 재사용해 인라인 마크업·URL을 제거하고 링크/이미지 대체 텍스트를 보존한다 |
| FR-30~33 (PDF·폰트·제목·목록) | `core/md_to_pdf.py:52-118`, `tests/test_md_to_pdf.py:24-82` | 충족 | 맑은 고딕 등록, H1~H6 크기 차등, 중첩 들여쓰기와 순서 목록을 구현했다. 수동 렌더링 Pass 기록도 있다 |
| FR-34 (표 셀 텍스트 보존) | `core/md_to_pdf.py:119-139`, `tests/test_md_to_pdf.py:69-89` | 충족 | 셀을 `Paragraph(_escape(cell), cell_style)`로 렌더링해 특수문자 원문을 보존하고 `&`·`>` 회귀 테스트를 추가했다 |
| FR-35 (이미지 미렌더링) | `core/markdown_common.py`, `tests/test_md_to_pdf.py:100-114` | 충족 | 이미지 대신 대체 텍스트만 PDF에 남고 PDF 이미지 객체가 없음을 검증한다 |
| GUI md→PDF 탭 활성화 | `gui/app.py:36-43` | 충족 | 엔진 연결과 탭 활성화를 확인했다 |
| Phase 0 회귀 및 Phase 1 DoD | 체크리스트, `tests/` | 충족 | 체크리스트에 최신 정식 pytest 43 passed 기록과 Phase 1 수동 렌더링 Pass 기록이 있다. 이번 검토 환경의 독립 재실행 불가는 잔여 위험으로 공개 |

## 4. 발견 사항

### [Medium] 표 셀의 `&` 등 특수문자가 엔터티 문자열로 바뀜

- 상태: `Resolved`
- 위치: `tools/doc_converter/core/md_to_pdf.py:122-130`, `tools/doc_converter/tests/test_md_to_pdf.py:69-89`
- 관련 기준: `SRS.md` FR-34, PRD 성공 기준의 텍스트 보존
- 문제: 이전 구현은 `_escape()` 결과를 일반 문자열로 `Table`에 전달해 엔터티 문자열을 그대로 출력했다.
- 영향: 수정 전에는 표 셀 텍스트가 변경될 수 있었다.
- 근거/재현: 모든 셀을 `Paragraph(_escape(cell), cell_style)`로 감싸도록 수정했다. `test_table_cell_special_characters_are_rendered_literally`가 PDF를 다시 읽어 `A & B`, `5 > 3`을 검증하고, 체크리스트의 별도 PDF 생성·시각 검증에는 `C < D`, `R&D 부서`도 엔터티 없이 출력됐다고 기록돼 있다.
- 권장 방향: 해결됨. 표 셀 렌더링 방식을 변경할 때 특수문자 회귀 테스트를 유지한다.
- 재리뷰: `Table` 셀에서 `Paragraph`가 mini-XML 이스케이프를 해석하도록 변경된 코드와 특수문자 자동·수동 검증 기록을 확인해 해결로 판정한다.

## 5. 테스트 및 검증

| 검증 항목 | 명령/방법 | 결과 | 비고 |
|---|---|---|---|
| 변경 범위 검토 | `git diff a7b06ba 79940fa -- tools/doc_converter` | 통과 | Phase 1 범위의 엔진·GUI·의존성·테스트·README·체크리스트 변경을 확인 |
| 정식 전체 테스트 | `python -m pytest tools/doc_converter/tests -v` | 통과(실행 기록 확인) | 체크리스트에 2026-08-29 11:51 +08:00, 43 passed / 0 failed / 0 skipped가 기록됨. 이번 검토 환경에는 pytest가 없어 독립 재실행은 하지 못함 |
| md→PDF 특수문자 표 경로 | 코드·회귀 테스트·수동 검증 기록 검토 | 통과 | `Table`의 셀을 `Paragraph(_escape(...))`로 변경했고 PDF 재추출 테스트 및 `C < D`·`R&D 부서` 수동 확인 기록이 있다 |
| Markdown/이미지·인코딩 테스트 검토 | `tests/test_md_to_pdf.py` 정적 검토 | 통과 | 기본 구조, 목록, 인라인 텍스트, 이미지 미렌더링, UTF-8 실패의 6개 시나리오가 존재 |
| 수동 PDF 렌더링 기록 | `docs/manual_test_checklist.md` 검토 | 통과(기록) | 한글·제목·목록·표의 시각 확인 Pass 및 마커 결함 수정 이력이 기록됨 |
| diff 공백 검사 | `git diff --check` | 통과 | 오류 없음; LF→CRLF 경고만 존재 |

## 6. 문서 및 운영 점검

- [x] README가 md→PDF 활성화와 사용·출력·충돌 정책을 반영한다.
- [x] `.env.example`은 해당 없음. 외부 서비스·비밀값·환경변수를 사용하지 않는다.
- [x] `requirements.txt`에 런타임 `reportlab`, `requirements-dev.txt`에 테스트용 `pdfplumber`가 추가됐다.
- [x] `TOOLS.md`가 Phase 1 구현·코드 리뷰 대기 상태를 반영한다.
- [x] 로그와 오류 메시지에 민감정보를 포함하는 새 코드가 없다.
- [x] 변환 결과는 기존 공통 원자적 저장을 통해 생성되고 입력 원본을 수정·삭제하지 않는다.

## 7. 확인 필요 사항 및 잔여 위험

- 미실행 검증과 사유: 현재 검토 환경에는 `pytest`, `reportlab`, `pdfplumber`가 설치돼 있지 않아 정식 43개 테스트를 독립 실행하지 못했다.
- 잔여 위험: 수동 렌더링 기록은 존재하지만, 긴 표·페이지 넘김 등 레이아웃 경계 사례는 이번 Phase 테스트에 포함되지 않는다.

## 8. 최종 판정

- 판정: `승인`
- 근거: 유일한 Medium 결함은 셀별 `Paragraph` 렌더링과 특수문자 회귀 테스트로 해결됐다. 체크리스트에 정식 pytest 43 passed 및 Phase 1 수동 PDF 렌더링 Pass 기록이 있어 Phase 1 완료 기준을 충족한다.
- 승인 전 필수 조치: 없음.

## 9. 재리뷰 이력

| 일시 | 대상 커밋 | 확인 내용 | 발견 사항 상태 | 판정 |
|---|---|---|---|---|
| 2026-08-29 11:45 +08:00 | `79940fa` | Phase 1 코드 리뷰 시작 | pending | pending |
| 2026-08-29 12:05 +08:00 | `79940fa` | 구현·요구사항·테스트·문서·수동 검증 기록 검토 | Medium 1 Open | 변경 요청 |
| 2026-08-29 12:15 +08:00 | `79940fa` 이후 최신 작업 트리 | 표 셀 특수문자 수정·회귀 테스트·정식 pytest 43 passed 기록 재검증 | 모든 발견 사항 Resolved | 승인 |
