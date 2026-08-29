---
toolname: doc_converter
description: doc_converter Phase 3 (PDF→Markdown) 구현 코드 재리뷰
status: completed
write date: 2026-08-29 13:30
edit date: 2026-08-29 14:55
tags: [code-review, phase-3]
related doc: [../PRD.md, ../SRS.md, ../IMPLEMENTATION_PLAN.md]
version: 1.2
review target: commit 4217a59 plus uncommitted Phase 3 follow-up changes
reviewer: Codex
verdict: 승인
---

# Code Review: doc_converter / Phase 3

## 1. 리뷰 개요

| 항목 | 내용 |
|---|---|
| 요청 목적 | Phase 3 PDF→Markdown 구현의 수정 사항 재검증 |
| 기준 커밋 | `77cb457` (Phase 2 완료) |
| 대상 | `4217a59` 및 이후 미커밋 fixture·테스트·수동 검증 기록 변경 |
| 포함 범위 | PDF 변환, GUI 연결, PDF fixture/테스트, README·TOOLS·수동 검증 기록 |
| 제외 범위 | 없음 (계획의 최종 Phase) |

## 2. 기준 문서

| 문서 | 버전/상태 | 적용 기준 |
|---|---|---|
| `tools/doc_converter/docs/PRD.md` | v1.0 / completed | 제품 범위, 성공·실패 기준, 데이터 안전 |
| `tools/doc_converter/docs/SRS.md` | v1.0 / completed | FR-15~29, FR-45~46 및 PDF 테스트 시나리오 |
| `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md` | v1.0 / completed | Phase 3 범위와 완료 기준 |

## 3. 요구사항 추적성

| 요구사항/완료 기준 | 관련 코드·테스트 | 판정 | 근거 |
|---|---|---|---|
| FR-15 PDF 경로 이스케이프 | `core/markdown_common.py`, `core/pdf_to_md.py`, `tests/test_pdf_to_md.py` | 충족 | 공통 경로 이스케이프를 통해 파일·링크 경로를 처리한다. |
| FR-17~23 문자·블록·문서 순서 | `core/pdf_to_md.py:120-202`, `tests/test_pdf_to_md.py` | 충족 | bbox 기반 문자 추출, 블록 분리 및 페이지 순서 병합을 검증한다. |
| FR-24~29 본문 크기·제목·목록·이미지·Warning | `core/pdf_to_md.py:254-291`, `tests/test_pdf_to_md.py` | 충족 | 제목 추론, 목록 처리, 이미지 미추출 Warning을 구현·테스트한다. |
| FR-45~46 암호화·스캔 PDF | `core/pdf_to_md.py:38-51`, `tests/test_pdf_to_md.py:192-236` | 충족 | 암호화 PDF와 텍스트 레이어가 없는 PDF를 미지원으로 판정한다. |
| FR-16 태그 PDF 이미지 대체 텍스트 | `tests/fixtures/generate_fixtures.py`, `tests/test_pdf_to_md.py:240-275`, `core/pdf_to_md.py:75-112` | 충족 | 실제 raw tagged PDF에 본문 텍스트와 `/Figure`·`MCID`·`/Alt`를 넣고, `convert_single_file(..., precheck=precheck)` 전체 경로에서 본문·한국어 alt text·출력 파일 생성을 검증한다. |
| GUI 연결과 최종 문서 | `gui/app.py`, `README.md`, `TOOLS.md` | 충족 | GUI 형식 선택과 사용 문서는 반영되어 있으며, `TOOLS.md`의 코드 리뷰 대기 표시는 재리뷰 완료 전 상태로 일관됐다. |
| Phase 0~3 최종 DoD | `tests/`, `docs/manual_test_checklist.md` | 충족 | 강화된 테스트를 포함한 전체 테스트 73건 통과 실행 기록이 있다. |

## 4. 발견 사항

### [Medium] 태그 PDF 이미지 대체 텍스트가 실제 사전 검사·파이프라인 경로에서 검증되지 않음

- 상태: `Resolved`
- 위치: `tools/doc_converter/tests/fixtures/generate_fixtures.py`, `tools/doc_converter/tests/test_pdf_to_md.py:240-275`, `tools/doc_converter/core/pdf_to_md.py:38-51`
- 관련 기준: `SRS.md` FR-16, FR-46 및 `IMPLEMENTATION_PLAN.md` Phase 3 완료 기준
- 이전 문제: 기존 fixture가 이미지뿐이어서 `precheck()`가 텍스트 레이어 없음으로 거부했다. 따라서 단위 함수 호출만 검증하고 실제 제품 경로는 검증하지 못했다.
- 해결 근거: fixture에 `Before text`와 `After text`의 PDF 텍스트 연산자를 추가했다. 종단 간 테스트는 `precheck=precheck`를 전달한 `convert_single_file()`을 호출하고, 성공 상태·출력 파일·두 본문 텍스트·`대체텍스트` 보존을 모두 확인한다.

중대한 미해결 발견 사항 없음.

## 5. 테스트 및 검증

| 검증 항목 | 방법 | 결과 | 비고 |
|---|---|---|---|
| 변경 범위 검토 | commit diff 및 미커밋 변경 정적 검토 | 통과 | fixture·테스트·수동 검증 기록이 이전 발견 사항에 직접 대응한다. |
| 태그 PDF alt text 종단 간 테스트 | raw tagged PDF → `precheck` → `convert_single_file` → Markdown 확인 | 통과 | 본문 텍스트 레이어가 있어 FR-46 사전 검사를 통과하며, 한국어 alt text도 검증한다. |
| 전체 자동 테스트 | `python -m pytest tools/doc_converter/tests -v` | 통과(실행 기록 확인) | 최신 수동 검증 기록은 73 passed이다. 현재 검토 환경에는 `pytest`, `pdfplumber`, `pypdf`, `reportlab`가 없어 독립 재실행하지 못했다. |
| 수동/스파이크 기록 | `docs/manual_test_checklist.md` 검토 | 통과 | 실제 fixture의 `page.extract_text()` 결과 및 전체 파이프라인 검증 결과를 기록한다. |
| diff 공백 검사 | `git diff --check` | 통과 | 오류 없음. |

## 6. 문서 및 운영 영향

- [x] README에 PDF 형식, 제한 사항, 이미지 미추출 Warning이 반영되어 있다.
- [x] PDF 의존성 `pdfplumber`, `pypdf`가 `requirements.txt`에 있다.
- [x] 원본 입력 파일을 수정·삭제하지 않고 공통 원자적 출력 경로를 사용한다.
- [ ] 승인 후 구현 담당자가 `TOOLS.md`의 Phase 3 코드 리뷰 대기 상태를 완료로 갱신해야 한다.

## 7. 잔여 위험

- 현 검토 환경의 PDF 테스트 의존성 부재로 전체 73건을 독립 실행하지는 못했으며, 실행 기록과 테스트 내용을 검토했다.
- PDF 레이아웃 기반 제목·목록 추론은 README에 명시된 휴리스틱 한계를 가진다.

## 8. 최종 판정

- 판정: `승인`
- 근거: 이전 Medium 이슈는 텍스트 레이어를 포함한 실제 tagged PDF fixture와 `precheck`를 거치는 종단 간 테스트로 해소됐다. 요구사항 추적성, 구현 및 실행 기록에서 승인 차단 사항을 발견하지 못했다.

## 9. 재리뷰 이력

| 일시 | 대상 | 확인 내용 | 발견 사항 상태 | 판정 |
|---|---|---|---|---|
| 2026-08-29 13:30 +08:00 | `4217a59` | Phase 3 코드 리뷰 시작 | pending | pending |
| 2026-08-29 14:00 +08:00 | `4217a59` | 구현·요구사항·테스트·문서·수동 검증 기록 검토 | Medium 1 Open | 변경 요청 |
| 2026-08-29 14:20 +08:00 | `4217a59` 이후 작업 트리 | raw tagged fixture와 alt text 테스트 보강 확인 | Medium 1 Open | 변경 요청 |
| 2026-08-29 14:55 +08:00 | 최신 작업 트리 | 텍스트 레이어 포함 fixture, `precheck` 포함 전체 경로, 출력 본문·alt text assertion 확인 | Medium 1 Resolved | 승인 |
