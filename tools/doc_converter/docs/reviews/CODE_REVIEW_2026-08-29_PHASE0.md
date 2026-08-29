---
toolname: doc_converter
description: doc_converter Phase 0 구현 코드 리뷰
status: completed
write date: 2026-08-29 10:43
edit date: 2026-08-29 11:38
tags: [code-review, phase-0]
related doc: [../PRD.md, ../SRS.md, ../IMPLEMENTATION_PLAN.md]
version: 1.3
review target: commit 669552f + Phase 0 리뷰 반영 작업 트리
reviewer: Codex
verdict: 승인
---

# Code Review: doc_converter / Phase 0

## 1. 리뷰 개요

| 항목 | 내용 |
|---|---|
| 요청 목적 | 승인된 개발 문서와 Phase 0 구현의 일치도 및 구현 안전성 검증 |
| 리뷰 대상 | 커밋 `669552f` 및 이후 작업 트리의 Phase 0 리뷰 반영 변경 |
| 기준 커밋 | `669552f` (`doc_converter Phase 0 구현`) |
| 비교 기준 | 부모 커밋 `54ea7a0` |
| 포함 범위 | 공통 인프라, GUI 4탭 뼈대, 파일 탐색, 상태 파이프라인, 원자적 저장, 충돌 처리, Markdown 공통 처리, md→docx, 테스트·의존성·README/TOOLS.md |
| 제외 범위 | Phase 1~3의 md→PDF, docx→md, PDF→md 실제 변환 엔진 |
| 작업 트리 | 코드 수정 8개 파일, 신규 `tests/test_gui.py`, 본 리뷰 문서가 커밋되지 않은 상태 |

## 2. 기준 문서

| 문서 | 버전/상태 | 이번 리뷰의 기준 |
|---|---|---|
| `tools/doc_converter/docs/PRD.md` | v1.0 / completed | 제품 범위, 성공·실패 판정, 텍스트 무손실 기준 |
| `tools/doc_converter/docs/SRS.md` | v1.0 / completed | FR-1~14, FR-16, FR-42~44, FR-48~50 및 테스트 시나리오 |
| `tools/doc_converter/docs/IMPLEMENTATION_PLAN.md` | v1.0 / completed | Phase 0 범위, 제외 항목, Definition of Done |
| `tools/doc_converter/docs/reviews/DOCUMENT_REVIEW_2026-08-29_IMPLEMENTATION_PLAN.md` | v1.3 / completed / 승인 | Implementation Plan 승인 근거 |

## 3. 요구사항 추적성

판정: `충족`, `부분 충족`, `미충족`, `확인 불가`, `해당 없음`

| 기준 | 판정 | 구현/검증 근거 |
|---|---|---|
| FR-1 (4탭 및 공통 입력 UI) | 충족 | 4개 탭과 입력 UI, 모드별 존재·타입·확장자·출력 폴더 검증 및 GUI 테스트 확인 |
| FR-2~3 (대상 목록·출력 경로) | 충족 | `core/file_discovery.py`; 비재귀·확장자 대소문자·심볼릭 링크 제외와 경로 규칙 테스트 확인 |
| FR-4~10 (사전 검사·상태·로그·요약·격리·원본 불변) | 충족 | 공통 파이프라인, 5상태 로그·요약, 파일 단위 예외 격리와 GUI 오류 후 재사용 테스트 확인 |
| FR-11 (원자적 저장) | 충족 | 같은 출력 폴더의 임시 파일, `os.replace()`, 실패 정리 및 기존 출력 보존 테스트 확인 |
| FR-12 (UTF-8/LF 및 오류 사유) | 충족 | 디코딩 실패를 `인코딩 오류`로 매핑하고 파이프라인 통합 테스트로 확인 |
| FR-13~14, FR-16 (Markdown 파싱·본문·인라인 표시 텍스트) | 충족 | 일반 HTML 태그, `>`·줄바꿈 포함 HTML 주석을 제거하고 표시 텍스트를 보존하는 코드와 회귀 테스트를 확인 |
| FR-42~44 (md→docx 구조·폰트·이미지) | 충족 | 제목·목록·표·문단, 맑은 고딕, 이미지 대체 텍스트와 Word 렌더링 확인. 수동 체크리스트에 날짜·결과·확인자가 기록됨 |
| FR-48~50 (출력 충돌) | 충족 | 공통 로직의 4개 충돌 분기와 개별 GUI 확인 대화상자 호출 테스트 확인 |
| Phase 0 Definition of Done | 충족 | 필수 자동 테스트 시나리오, 수동 시각 확인 기록, 정식 pytest 36 passed 실행 기록을 확인. 이번 검토 환경의 독립 재실행 불가는 잔여 위험으로 공개 |

## 4. 발견 사항

### [High] 처리하지 않는 CommonMark 블록의 텍스트를 삭제하고 성공으로 판정함

- 상태: `Resolved`
- 위치: `tools/doc_converter/core/markdown_common.py:90`, `tools/doc_converter/core/markdown_common.py:160`, `tools/doc_converter/core/md_to_docx.py:91`
- 관련 기준: `PRD.md:58-60` 성공/실패 기준, `SRS.md` FR-13~14, Implementation Plan Phase 0 md→docx 완전 구현
- 문제: `parse_blocks()`는 제목·목록 문단·표 외 토큰을 기본 분기에서 건너뛴다. 따라서 CommonMark의 fenced code 및 HTML block처럼 표시 텍스트를 가진 블록이 결과 블록에 포함되지 않는다. 엔진은 누락 여부를 검사하지 않고 항상 성공을 반환한다.
- 영향: 사용자는 정상 변환으로 보이는 결과에서 원문 텍스트가 조용히 사라진 사실을 알 수 없다. PRD는 텍스트 누락을 경고로 허용하지 않고 실패로 판정하도록 규정한다.
- 근거/재현: `Before`, fenced code의 `print("lost")`, `After`를 가진 `.md`를 변환한 결과 상태는 성공이지만 DOCX 문단에는 `Before`, `After`만 있었다. `<div>visible text</div>`는 `parse_blocks()` 결과가 빈 목록이었다.
- 권장 방향: 지원 구조가 아닌 블록도 표시 텍스트를 보존하는 명시적 fallback을 구현하거나, 보존할 수 없는 경우 출력물을 성공 처리하지 말고 실패로 판정한다. fenced code, indented code, HTML block을 포함한 회귀 테스트를 추가한다.
- 재리뷰: `fence`, `code_block`, `html_block` 및 나머지 content 보유 토큰의 fallback이 추가됐다. fenced/indented code와 HTML block 회귀 테스트 및 직접 변환에서 기존 텍스트 유실이 재현되지 않아 해결로 판정한다. HTML 마크업 노출 문제는 발견 사항 7로 분리한다.

### [Medium] GUI의 편집 가능한 경로 입력값을 실행 전에 검증하지 않음

- 상태: `Resolved`
- 위치: `tools/doc_converter/gui/app.py:150`, `tools/doc_converter/gui/app.py:164`, `tools/doc_converter/gui/app.py:176`
- 관련 기준: `SRS.md:152-158` 5.1 입력 명세, FR-1, FR-9
- 문제: `_run()`은 입력 문자열 존재 여부만 확인하고 경로 존재 여부, 파일/폴더 타입, 방향별 확장자, 출력 디렉터리 여부를 검증하지 않는다. 폴더 목록 확정은 예외 처리 밖에서 호출된다.
- 영향: 개별 모드에 `.txt`를 직접 입력해도 Markdown으로 변환되어 성공 처리되고, 존재하지 않는 폴더를 입력하면 `FileNotFoundError`가 Tkinter 콜백 밖으로 전파되어 GUI 로그나 오류 대화상자로 설명되지 않는다.
- 근거/재현: `.txt` 파일을 md→docx 파이프라인에 전달하자 DOCX가 생성되고 성공 상태가 반환됐다. 존재하지 않는 경로를 `list_target_files()`에 전달하자 `FileNotFoundError`가 발생했으며 `_run()`에는 이를 받는 예외 처리가 없다.
- 권장 방향: 실행 전 모드별 `is_file()`/`is_dir()`, 확장자 대소문자 무관 일치, 출력 폴더 존재 여부를 검증하고 GUI 오류로 반환한다. 직접 입력을 포함한 자동 또는 GUI 계층 테스트를 추가한다.
- 재리뷰: `_validate_before_run()`이 모드별 경로 타입, 확장자, 출력 폴더를 검사한다. 존재하지 않는 폴더와 잘못된 확장자가 GUI 오류로 반환되고 변환이 실행되지 않는 테스트를 확인해 해결로 판정한다.

### [Medium] 잘못된 UTF-8 입력의 실패 사유가 SRS 계약과 다름

- 상태: `Resolved`
- 위치: `tools/doc_converter/core/markdown_common.py:35`, `tools/doc_converter/core/pipeline.py:59`, `tools/doc_converter/tests/test_md_to_docx.py:128`
- 관련 기준: `SRS.md` FR-12, 7장 예외 처리, 9장 잘못된 인코딩 시나리오
- 문제: 디코딩 예외를 공통 파이프라인이 `UnicodeDecodeError: ...`로 기록한다. 요구된 실패 사유 `인코딩 오류`로 매핑하지 않는다. 현재 테스트도 엔진이 예외를 던지는지만 확인해 파이프라인의 상태·사유 계약을 검증하지 않는다.
- 영향: GUI에 내부 예외 문자열이 노출되고, 사용자가 이해할 수 있는 고정 사유 및 요구사항 기반 로그 검증이 깨진다.
- 근거/재현: 잘못된 UTF-8 파일을 `convert_single_file()`로 처리하면 상태는 실패이나 사유가 `UnicodeDecodeError:`로 시작했다.
- 권장 방향: `UnicodeDecodeError`를 명시적으로 `인코딩 오류`에 매핑하고, 파이프라인을 통한 실패 상태·정확한 사유·출력 미생성을 함께 테스트한다.
- 재리뷰: 파이프라인에 전용 예외 매핑이 추가됐고 통합 테스트에서 실패 상태, 정확한 사유, 출력 미생성을 모두 확인해 해결로 판정한다.

### [Medium] Phase 0 완료 기준에 명시된 자동 테스트 시나리오가 누락됨

- 상태: `Resolved`
- 위치: `tools/doc_converter/tests/test_common.py:13`, `tools/doc_converter/tests/test_md_to_docx.py:128`
- 관련 기준: `IMPLEMENTATION_PLAN.md:64-66`, `SRS.md:258-260`
- 문제: 완료 기준은 빈 대상 폴더, 출력 폴더 쓰기 권한 없음, GUI 오류 후 연속 처리, 잘못된 인코딩의 공통 FR-12 판정을 각각 테스트 함수로 포함하도록 요구한다. 현재 20개 테스트에는 빈 대상과 쓰기 권한, GUI 연속 처리 테스트가 없고 인코딩 테스트는 엔진 예외만 확인한다.
- 영향: Phase 0의 완료를 객관적으로 증명할 수 없으며 GUI 재사용성, 권한 실패 처리, 빈 배치 표시의 회귀가 탐지되지 않는다.
- 근거/재현: 두 테스트 파일의 모든 `test_*` 함수를 대조한 결과 해당 시나리오 이름과 동작 검증이 존재하지 않았다.
- 권장 방향: 완료 기준의 각 시나리오에 독립적인 테스트를 추가하고, 환경 의존적인 권한 테스트는 Windows에서 재현 가능한 격리 방법 또는 명시적 테스트 대역을 사용한다.
- 재리뷰: 빈 대상 폴더, 쓰기 권한 실패, GUI 오류 후 연속 처리, 인코딩 사유 테스트가 추가됐다. 신규 GUI 테스트를 포함한 33개 테스트 함수를 대체 하네스로 실행해 모두 통과했으므로 시나리오 누락은 해결로 판정한다. 정식 pytest 실행 불가는 잔여 위험으로 유지한다.

### [Medium] Phase 0 필수 수동 확인 결과가 기록되지 않음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/manual_test_checklist.md:24`
- 관련 기준: `IMPLEMENTATION_PLAN.md:55-56`, `IMPLEMENTATION_PLAN.md:66`
- 문제: GUI 대화상자와 배치 요약은 자동 테스트로 전환됐지만, md→docx 스타일 시각 확인 행은 여전히 Pass/Fail과 확인자가 비어 있다. 문서에는 이 환경에 Word가 없다고 적었으나 재리뷰에서 설치된 Word를 확인하고 렌더링까지 수행했다.
- 영향: 실제 스타일은 재리뷰에서 정상으로 확인됐지만, 승인된 계획이 요구하는 수동 체크리스트의 실행 날짜·결과·확인자 기록은 아직 충족되지 않았다.
- 근거/재현: Word로 한글 제목, 중첩 목록, 순서 목록, 표, 본문이 섞인 결과를 1페이지로 렌더링해 한글 표시, 계층, 들여쓰기, 표 경계 및 겹침·잘림 없음을 확인했다. Word COM 구조 검사에서도 Heading 1, List Bullet, List Number, Table Grid가 확인됐다. 체크리스트 행의 결과·확인자 필드는 공란이다.
- 권장 방향: `manual_test_checklist.md`에 2026-08-29 Word 렌더링 결과 Pass와 확인자를 기록하고, “Word/LibreOffice 미설치” 설명을 실제 환경과 맞게 수정한다.
- 재리뷰: `manual_test_checklist.md`에 2026-08-29 11:12 +08:00의 Word COM·PDF 렌더링 결과, Pass 판정, 확인자와 실제 Word 설치 경로가 기록됐다. 이 발견 사항은 해결로 판정한다.

### [Low] README에 Phase 0 사용 절차와 마이그레이션 정보가 빠짐

- 상태: `Resolved`
- 위치: `tools/doc_converter/README.md:10`
- 관련 기준: `IMPLEMENTATION_PLAN.md:57-58`
- 문제: 설치·실행 명령과 현재 탭 범위만 있고, md→docx의 개별/폴더 사용 절차, 출력 경로 기본값, 충돌 동작, 신규 Tool이라 마이그레이션이 없다는 내용이 없다.
- 영향: 사용자가 구현된 기능을 문서만으로 안전하게 실행하거나 덮어쓰기/건너뜀 결과를 예측하기 어렵다.
- 근거/재현: README 전체 30줄에 해당 설명이 없다.
- 권장 방향: 현재 구현된 md→docx 탭의 최소 사용법과 출력·충돌 정책, 마이그레이션 해당 없음을 추가한다.
- 재리뷰: 개별/폴더 사용 절차, 출력 기본값, 충돌 정책, 원본 불변, 마이그레이션 해당 없음이 README에 추가됐고 `TOOLS.md`도 리뷰 반영 중 상태로 정정돼 해결로 판정한다.

### [Medium] 원시 HTML 마크업과 주석이 표시 텍스트로 노출됨

- 상태: `Resolved`
- 위치: `tools/doc_converter/core/markdown_common.py:33-39`, `tools/doc_converter/core/markdown_common.py:182-185`, `tools/doc_converter/tests/test_md_to_docx.py:211-222`
- 관련 기준: `SRS.md` FR-13, FR-16, `IMPLEMENTATION_PLAN.md:52`, `IMPLEMENTATION_PLAN.md:66`
- 문제: `html_block` 처리에서 일반 태그와 HTML 주석을 제거해야 한다. 이전 구현은 `>`가 포함된 주석을 완전히 제거하지 못했다.
- 영향: 수정 전에는 주석 내부 정보가 결과 문서로 노출될 수 있었다.
- 근거/재현: `_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)`을 태그 제거보다 먼저 적용하도록 수정했다. `<!-- retained > suffix -->`와 줄바꿈을 포함한 주석을 직접 변환한 결과는 각각 `Before\nAfter`였고, `test_html_comment_containing_angle_bracket_is_removed_entirely`가 `retained`, `suffix`, `-->`의 부재를 검증한다.
- 권장 방향: 해결됨. HTML 처리 규칙을 변경할 때 이 회귀 테스트를 유지한다.
- 재리뷰: 일반 태그, `>` 포함 주석, 줄바꿈 포함 주석의 직접 변환 결과에서 마크업·주석 텍스트가 남지 않고 표시 텍스트만 보존됨을 확인해 해결로 판정한다.

## 5. 테스트 및 검증

| 검증 항목 | 명령/방법 | 결과 | 비고 |
|---|---|---|---|
| 변경 범위 확인 | `git diff 669552f` 및 untracked 파일 검토 | 통과 | 기존 발견 사항 대응 코드·테스트·문서 전부 검토 |
| 정식 자동 테스트 | `.venv_verify`에서 `python -m pytest tools/doc_converter/tests -v` | 통과(실행 기록 확인) | 체크리스트에 2026-08-29 11:28 +08:00, 36 passed / 0 failed / 0 skipped가 기록됨. 이번 검토 환경에는 pytest가 없어 독립 재실행은 하지 못함 |
| 이전 대체 하네스 실행 기록 | 임시 pytest 최소 대역 및 실제 Tk 루트로 테스트 함수 직접 호출 | 참고 | 이전 재리뷰의 33 passed 기록. 이번 변경 후의 35개 테스트에는 재실행되지 않아 정식 pytest 결과로 대체할 수 없음 |
| GUI 회귀 검증 | `tests/test_gui.py`의 6개 시나리오 코드 검토 | 확인 | 빈 폴더, 잘못된 경로/확장자, 배치 요약, 충돌 확인, 오류 후 재사용 assertion이 존재함. 이번 환경에서는 pytest 미설치로 실행하지 못함 |
| 코드/HTML 블록 텍스트 보존 | 신규 회귀 테스트와 직접 변환 | 통과 | 기존 텍스트 누락 해소 |
| HTML 표시 텍스트 계약 | inline HTML, block HTML, `>`·줄바꿈 포함 HTML comment 직접 변환 | 통과 | 태그·주석은 남지 않고 표시 텍스트만 보존됨; 신규 회귀 테스트 포함 36개 테스트 기록 확인 |
| 잘못된 UTF-8 통합 검증 | `convert_single_file()` 및 신규 테스트 | 통과 | 실패, `인코딩 오류`, 출력 미생성 확인 |
| Word 구조·시각 검증 | 한글 제목·중첩/순서 목록·표·본문 DOCX 생성 후 Word 렌더링 및 구조 검사 | 통과 | 1페이지, 한글 정상, 겹침·잘림 없음, Heading/List/Table 스타일 확인 |
| diff 공백 검사 | `git diff --check` | 통과 | 오류 없음; LF→CRLF 경고만 존재 |
| Phase 0 수동 체크리스트 | 기록 확인 | 통과 | Word COM 구조 검사와 PDF 렌더링의 날짜·Pass 결과·확인자가 기록됐고 실제 Word 설치 경로로 정정됨 |

## 6. 문서 및 운영 점검

- [x] README가 현재 구현 범위, 사용 절차, 출력·충돌 정책 및 마이그레이션 정보를 포함한다.
- [x] `.env.example`은 해당 없음. Phase 0은 비밀값이나 환경변수를 요구하지 않는다.
- [x] `requirements.txt`와 `requirements-dev.txt`의 의존성은 현재 코드 및 승인된 계획과 일치한다.
- [x] `TOOLS.md`가 Phase 0 코드 리뷰 반영 중 상태로 정정됐다.
- [x] UTF-8 오류 사유가 고정 사용자 메시지로 변경됐고 로그에서 비밀값 노출은 발견되지 않았다.
- [x] 원본 파일을 수정·삭제하는 코드는 발견되지 않았고 원자적 저장의 기존 출력 보존 테스트가 있다.

## 7. 확인 필요 사항 및 잔여 위험

- 미실행 검증: 체크리스트에는 별도 가상환경에서 `pytest` 36 passed가 기록됐지만, 이번 검토 작업 트리에는 그 가상환경이 없어 독립적으로 재실행할 수 없었다.
- 미실행 검증: 실제 사용자 조작으로 GUI 모달 대화상자를 클릭하는 검증은 하지 않았으며 자동 대역으로 호출·결과를 확인했다.
- 잔여 위험: 이전의 테스트 함수 직접 호출 기록은 pytest의 collection, fixture lifecycle 및 plugin 동작을 완전히 재현하지 않으며, 이번 변경 후에는 재실행되지 않았다.
- 잔여 위험: Windows 권한 오류 경로와 파일 시스템별 `os.replace()` 동작은 실제 제한 권한 환경에서 검증되지 않았다.

## 8. 최종 판정

- 판정: `승인`
- 근거: 이전의 모든 High·Medium 발견 사항이 해결됐다. HTML 주석 경계 사례는 수정 코드, 회귀 테스트, 직접 변환으로 확인했고, 체크리스트에 정식 pytest 36 passed 기록과 수동 Word 검증 기록이 있다.
- 승인 전 필수 조치: 없음.

Phase 0 구현은 **승인**이다. 다음 Phase 진행 전, 구현 담당자는 Implementation Plan과 Tool 현황의 Phase 0 상태를 이 승인 결과에 맞게 갱신하고 변경 사항을 커밋해야 한다.

## 9. 재리뷰 이력

| 일시 | 대상 커밋 | 확인 내용 | 발견 사항 상태 | 판정 |
|---|---|---|---|---|
| 2026-08-29 10:49 +08:00 | `669552f` | Phase 0 최초 코드 리뷰 완료 | High 1, Medium 4, Low 1 모두 Open | 변경 요청 |
| 2026-08-29 11:04 +08:00 | `669552f` 이후 작업 트리 | 리뷰 반영 변경 및 영향 범위 재검증 | 기존 5건 Resolved, 기존 Medium 1건 Open, 신규 Medium 1건 Open | 변경 요청 |
| 2026-08-29 11:25 +08:00 | `669552f` 이후 최신 작업 트리 | HTML 수정·테스트·체크리스트·pytest 기록 재검증 | 수동 체크리스트 이슈 Resolved, HTML 이슈 Open (`>` 포함 주석), 정식 pytest 독립 재현 불가 | 변경 요청 |
| 2026-08-29 11:38 +08:00 | `669552f` 이후 최신 작업 트리 | HTML 주석 경계 수정, 신규 회귀 테스트, 정식 pytest 36 passed 기록 재검증 | 모든 발견 사항 Resolved | 승인 |
