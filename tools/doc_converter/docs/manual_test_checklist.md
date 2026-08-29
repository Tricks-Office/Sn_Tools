# doc_converter 수동 테스트 체크리스트 / 스파이크 결과 기록

자동 assertion이 어려운 항목(GUI 조작, 시각적 레이아웃 확인 등)과 Implementation
Plan 4장의 스파이크 실행 결과를 여기에 기록한다.

## 스파이크 실행 결과

### 2026-08-29 10:12 +08:00 — Phase 0 선행 스파이크: 6개 외부 패키지 wheel 설치 가능 여부

- 대상: Windows, Python 3.14.5
- 명령: `pip install --only-binary=:all: python-docx pdfplumber pypdf olefile reportlab markdown-it-py pytest`
- 결과: **성공**. 모든 패키지가 사전 빌드된 wheel로 설치됐고 소스 빌드나 시스템 컴파일 도구가 필요하지 않았다.
- 확정된 버전:
  - `python-docx==1.2.0`
  - `markdown-it-py==4.2.0`
  - `reportlab==5.0.1` (Phase 1에서 사용)
  - `olefile==0.47` (Phase 2에서 사용)
  - `pdfplumber==0.11.10` (Phase 1 테스트 전용 → Phase 3 런타임으로 승격 예정)
  - `pypdf==6.16.2` (Phase 3에서 사용)
  - `pytest==9.1.1`
- 추가 확인: `MarkdownIt("commonmark").enable("table")`로 표 토큰이 정상 파싱됨을 확인. `Document().iter_inner_content`가 python-docx 1.2.0에 존재함을 확인. `C:\Windows\Fonts\malgun.ttf`(맑은 고딕) 파일이 이 개발 환경에 존재함을 확인.
- 결론: SRS 8장/Implementation Plan 4장의 "wheel 설치 가능 여부" 스파이크를 통과했다. `requirements.txt`/`requirements-dev.txt`에 위 버전을 반영했다.

### 2026-08-29 11:35 +08:00 — Phase 1 선행 스파이크: reportlab 맑은 고딕 등록 후 한글 레이아웃

- 방법: 제목(H1/H2)·중첩 글머리 목록·순서 목록·표·본문·굵게 강조가 섞인 `.md`를 `core/md_to_pdf.convert()`로 변환한 뒤 PDF를 직접 시각 확인(pdfplumber 구조 확인 + 렌더링 이미지 직접 확인).
- 결과: **실패 → 수정 후 성공**. 최초 시도에서 중첩 글머리 목록의 2단계 마커로 사용한 `◦`(U+25E6)가 맑은 고딕 폰트에 해당 글리프가 없어 화면에 아무것도 그려지지 않고 사라지는 결함을 발견했다(상위 목록의 `•`는 정상 표시됨). `_BULLET_MARKERS`를 `["•", "◦", "▪"]`에서 `["•", "-"]`로 교체해 모든 깊이에서 확실히 렌더링되는 문자만 쓰도록 수정한 뒤 재확인한 결과 모든 레벨의 마커가 정상 표시됐다.
- 추가 확인: 제목 2단계 크기 차등, 순서 목록 번호(1./2.), 2×2 표 테두리, 한글 텍스트 렌더링, 페이지 겹침/잘림 없음을 모두 확인. `**굵게**` 문법은 마크업 없이 일반 텍스트로만 남는 것을 확인(PRD 6장 비범위와 일치).
- 결론: reportlab 폰트 등록 자체는 정상 동작하나, 사용하는 특수 기호는 실제 폰트의 글리프 커버리지를 렌더링으로 직접 확인해야 한다는 교훈을 얻었다. `core/md_to_pdf.py`의 `_BULLET_MARKERS`를 수정 반영했다.

### 2026-08-29 11:55 +08:00 — Phase 2 선행 스파이크: python-docx 저수준 API(numbering·하이퍼링크·이미지 alt) 실동작 확인

- 방법: 실제 `python-docx` 1.2.0으로 (1) `Paragraph.iter_inner_content()`가 Run/Hyperlink를 문서 순서대로 반환하는지, (2) `paragraph.text`에 하이퍼링크 표시 텍스트가 포함되는지, (3) 이미지 삽입 후 `wp:docPr`의 `descr` 속성 설정·저장·재오픈까지 유지되는지, (4) `document.part.numbering_part`로 numbering.xml에 접근 가능한지, (5) `List Bullet`/`List Number` 내장 스타일이 실제로 `w:numPr`을 자동 생성하는지를 스크립트로 직접 실행해 확인.
- 결과: **성공**(설계와 일치하되 한 가지 중요한 사실 확인). `iter_inner_content()`가 `Run`/`Hyperlink`를 정확한 순서로 반환하고 `Hyperlink.text`가 표시 텍스트를 준다. 이미지의 `descr`은 저장 후 다시 열어도 유지된다. `document.part.numbering_part.element`로 numbering.xml에 접근 가능하며 `w:abstractNum`/`w:num`/`w:lvl`/`w:numFmt` 구조가 확인 문서와 일치했다. **다만 python-docx의 내장 `List Bullet`/`List Number` 스타일은 문단에 `w:numPr`을 자동으로 추가하지 않는다**(스타일 자체가 `w:lvl/w:pStyle`로 연결됨) — 이는 FR-38의 "numPr 우선, 스타일명 폴백" 2단계 설계가 실제로 필요한 이유를 실증한다.
- 결론: `core/docx_to_md.py`의 numPr 해석 로직과 스타일명 폴백을 위 확인 결과 그대로 구현했다(수정 불필요, 설계 검증만 수행).

### 2026-08-29 12:20 +08:00 — Phase 3 선행 스파이크: pdfplumber/pypdf 실동작 확인 및 fixture 보정

- 방법: `reportlab`으로 생성한 PDF를 `pdfplumber`로 열어 (1) `page.chars`의 키(`doctop`/`top`/`bottom`/`size`/`x0`/`x1`) 확인, (2) `page.find_tables()`와 `table.extract()`가 바로 `[[셀,...]]` 구조를 주는지 확인, (3) `pypdf.PdfWriter.encrypt()`로 실제 암호화 PDF를 만들고 `PdfReader.is_encrypted`/`pdfplumber.open()` 동작 확인, (4) 문단 간격을 정밀 제어하는 `build_pdf_from_lines` fixture 헬퍼로 실제 gap(pt) 값을 측정해 FR-21의 "대표 크기의 1.5배" 임계값과 비교.
- 결과: **성공**. `find_tables()`+`table.extract()`로 표를 바로 `[[str,...]]`로 얻을 수 있어 별도 셀 좌표 계산이 필요 없음을 확인. `pypdf`로 실제 열리는 암호화 PDF를 만들 수 있어(DOCX와 달리) 테스트 대역 없이 진짜 암호화 파일로 FR-45를 검증함. 일반 줄 간격(1.3배 줄간격)에서 측정된 gap은 ~3.3pt(11pt 기준, 임계값 16.5pt의 20%)였고, 의도적으로 큰 간격(2×크기 추가)을 주면 gap이 ~25pt로 임계값을 확실히 초과해 문단 분리 조건을 안정적으로 재현할 수 있음을 확인.
- **버그 발견 및 수정**: 혼합 크기 줄(같은 줄에 11pt와 16pt가 섞인 경우) 계산 중, `_group_chars_into_lines()`가 문자를 `(doctop, x0)` 튜플로 한 번에 정렬하고 있었는데, 크기가 다른 글자는 같은 기준선에 있어도 `doctop`이 달라져(글자가 클수록 ascent가 커서 doctop이 더 작아짐) 정렬 결과가 실제 읽기 순서와 어긋나는 결함을 발견했다(`"BIG"`이 문장 중간에 있는데 맨 앞으로 나옴). doctop 근접도로 먼저 세로 클러스터(줄)를 만들고, 그 안에서 다시 `x0`로 좌→우 정렬하는 2단계 방식으로 수정해 해결했다(회귀 테스트 `test_mixed_size_line_stays_single_block`).
- **실제 왕복(round-trip) 검증**: `md_to_pdf.convert()`로 생성한 실제 PDF(제목 2단계, 비순서/순서 목록, 표, 본문)를 다시 `pdf_to_md.convert()`로 되돌려 육안 확인한 결과 제목·목록·표·한글 텍스트가 대부분 정확히 복원됐다. 다만 **알려진 휴리스틱 한계**를 하나 발견했다: 순서 목록의 마지막 항목과 바로 다음 일반 본문 문단 사이의 실제 여백이 문단 분리 임계값(1.5배)보다 작아, 그 본문 문단이 목록 항목의 "줄바꿈된 이어지는 설명"으로 잘못 합쳐졌다(SRS FR-21/26을 정확히 따른 결과이며 코드 결함이 아님 — 여백만으로 "목록 끝, 새 문단 시작"과 "목록 항목 이어짐"을 완벽히 구분할 수 없는 것은 이 방식의 근본적 한계). PRD 6장의 "완벽한 복원을 보장하지 않음"에 해당하는 사례로 판단해 별도 코드 수정은 하지 않고 README의 알려진 제약에 이 사례를 명시했다.
- 결론: 핵심 API 가정은 모두 맞았고, 발견한 순서 버그는 수정했다. 목록-문단 경계의 휴리스틱 한계는 수정하지 않고 문서화하는 것으로 처리했다.

### Phase 3: 태그된(tagged) PDF 이미지 대체 텍스트(FR-16) 자동화 범위

Implementation Plan 4장에서 예정했던 대로, 오픈소스 `reportlab`은 PDF 구조 트리
태깅을 지원하지 않아(ReportLab Plus 전용 기능) 실제 태그된 PDF 파일을 만들 수
없었다. 대신 `pdfplumber`가 태그된 PDF에서 반환하는 `page.structure_tree`/
`page.images` 데이터 형태를 그대로 흉내 낸 최소 대역(`_FakePage`)으로
`_collect_image_alt_text_items()` 함수의 로직만 자동 검증했다
(`tests/test_pdf_to_md.py::test_collect_image_alt_text_items_*` 2건). 실제
태그된 PDF 파일을 이용한 종단 간(end-to-end) 검증은 수행하지 못했으며, 이는
FR-16이 원래 "구조 트리가 없거나 alt_text가 없으면 빈 문자열"을 정상 동작으로
규정하고 있어(대다수 PDF가 이 경우) 실사용 영향은 낮다고 판단한다.

## 정식 pytest 실행 기록

기본 시스템 Python(3.14.5)에는 `pytest`가 설치되어 있지 않아, 위 스파이크에서 확정한
버전으로 전용 가상환경을 만들어 실행해야 한다:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m pytest tools/doc_converter/tests -v
```

- 2026-08-29 11:10 +08:00: 위 명령을 실제로 실행해 **35 passed**(0 failed, 0 skipped)를 확인함(HTML 마크업 노출 수정 후 실행 기준). 대체 하네스가 아닌 정식 `pytest` 바이너리로 실행함.
- 2026-08-29 11:28 +08:00: HTML 주석 내부에 `>`가 있는 경우(`<!-- retained > suffix -->`)까지 완전히 제거하도록 수정한 뒤 동일한 명령으로 재실행해 **36 passed**(0 failed, 0 skipped) 확인함(신규 회귀 테스트 `test_html_comment_containing_angle_bracket_is_removed_entirely` 포함). 매번 새 가상환경(`.venv_verify`, 커밋 대상 아님)을 생성해 실행했으므로 위 설치 명령만으로 동일 결과가 재현됨.
- 2026-08-29 11:37 +08:00: Phase 1(md→PDF, `tests/test_md_to_pdf.py` 6개 추가) 및 중첩 글머리 마커 수정 반영 후 재실행해 **42 passed**(0 failed, 0 skipped) 확인함.
- 2026-08-29 11:51 +08:00: 코드 리뷰(Phase 1)에서 지적된 표 셀 특수문자(`&`, `<`, `>`) 이스케이프 노출 결함을 수정(표 셀을 일반 문자열 대신 `Paragraph`로 감쌈)하고 회귀 테스트 `test_table_cell_special_characters_are_rendered_literally`를 추가한 뒤 재실행해 **43 passed**(0 failed, 0 skipped) 확인함. 별도 스크립트로 PDF를 직접 생성해 "A & B", "5 > 3", "C < D", "R&D 부서"가 엔터티 문자열 없이 그대로 렌더링되는 것을 시각적으로도 확인함.
- 2026-08-29 12:09 +08:00: Phase 2(docx→md, `tests/test_docx_to_md.py` 12개 추가: 순서 보존, 표 이스케이프, 병합 셀 경고, OOXML 번호/글머리 목록, 하이퍼링크·이미지 대체 텍스트, 암호화/레거시/손상 판정) 반영 후 재실행해 **55 passed**(0 failed, 0 skipped) 확인함. 실제 `python-docx`로 생성한 `.docx` fixture를 매 테스트마다 재현 가능하게 생성했으며(`tests/fixtures/generate_fixtures.py`), 암호화 OLE 스트림 판정 2건만 실제 암호화 파일을 오픈소스로 만들 수 없어 `olefile.OleFileIO`를 테스트 대역으로 대체함.
- 2026-08-29 12:16 +08:00: 코드 리뷰(Phase 2)에서 지적된 "ZIP 시그니처는 있지만 손상된 DOCX"의 실패 사유 불일치 결함을 수정(해당 판정을 `convert()`의 런타임 예외 대신 `precheck()`에서 실제로 열어보고 고정 사유로 확정하도록 변경)하고 정확한 재현 사례(`PK\x03\x04` + 무의미한 바이트)로 회귀 테스트 2건을 추가한 뒤 재실행해 **57 passed**(0 failed, 0 skipped) 확인함.
- 2026-08-29 12:37 +08:00: Phase 3(PDF→md, `tests/test_pdf_to_md.py` 15개 추가: 기본 변환, 제목 없는 문서, 혼합 크기 줄, 문단 분리, 다중/줄바꿈 목록, 표-본문 순서·이스케이프, 이미지 미추출, 암호화/스캔 판정, 이미지 alt 텍스트 로직) 및 혼합 크기 줄 정렬 버그 수정 반영 후 재실행해 **72 passed**(0 failed, 0 skipped) 확인함 — Phase 0~3 전체 최종 회귀 게이트 통과.

## Phase 0 수동 확인 항목

코드 리뷰(2026-08-29, `CODE_REVIEW_2026-08-29_PHASE0.md`)에서 "개별 모드 덮어쓰기
확인 대화상자 동작"과 "폴더 모드 배치 요약 표시"는 실제로는 자동화 가능한 항목이라는
지적을 받아 `tests/test_gui.py`의 다음 테스트로 대체했다(모달 대화상자는
`monkeypatch`로 무음 처리하고 호출 여부·인자를 assertion으로 확인):

- `test_individual_mode_conflict_invokes_confirmation_dialog` — 개별 모드 충돌 시
  `messagebox.askyesno`가 호출되고, 거부하면 건너뜀으로 기록되며 기존 파일이
  보존되는지 확인
- `test_folder_mode_batch_summary_reflects_results` — 폴더 모드 종료 시
  `summary_var`에 상태별 개수가 정확히 반영되는지 확인
- `test_gui_continues_after_failure_with_next_conversion` — 실패 처리 직후 같은
  탭에서 다른 파일을 이어서 처리하면 정상 동작하는지 확인

아래 한 항목은 처음에 "이 환경에 Word/LibreOffice 미설치"로 잘못 적었으나(경로를
`Program Files (x86)`에서만 찾아 놓쳤음), 재확인 결과 `C:\Program Files\Microsoft
Office\root\Office16\WINWORD.EXE`에 Word가 설치되어 있어 실제로 실행·확인했다.

| 항목 | 확인 방법 | 날짜 | 결과 | 확인자 |
|---|---|---|---|---|
| md→docx 결과 문서의 스타일(제목/목록/표) 시각적 확인 | 제목(H1/H2)·중첩 글머리 목록·순서 목록·표·본문이 섞인 `.md`를 변환한 뒤 `pywin32`로 Word를 직접 열어 스타일을 검사하고, PDF로 내보내 1페이지 렌더링을 시각적으로 확인 | 2026-08-29 11:12 +08:00 | **Pass**. Word가 파일을 오류 없이 열었고 문단 스타일에서 "제목 1", "제목 2", "글머리 기호", "번호 매기기", "표 격자"가 모두 확인됨. 표 셀(1,1)="열1", (2,2)="값2"로 내용 일치. PDF로 내보낸 렌더링을 직접 확인한 결과 한글이 깨지지 않고, 제목 2단계·중첩 글머리 목록(들여쓰기 2단계)·순서 목록(1./2.)·2x2 표 테두리가 모두 정상 표시되며 텍스트 겹침/잘림 없이 1페이지에 출력됨 | Claude (Word COM 자동화 + PDF 렌더링 직접 확인) |

## Phase 1 수동 확인 항목

| 항목 | 확인 방법 | 날짜 | 결과 | 확인자 |
|---|---|---|---|---|
| md→PDF 결과 PDF의 한글·스타일(제목/목록/표) 시각적 확인 | 제목(H1/H2)·중첩 글머리 목록·순서 목록·표·본문·굵게 강조가 섞인 `.md`를 변환한 뒤 생성된 PDF를 직접 렌더링해 확인 | 2026-08-29 11:37 +08:00 | **Pass**(1차 시도는 Fail — 위 "Phase 1 선행 스파이크" 참고). 최종 확인 결과 한글이 깨지지 않고, 제목 2단계 크기 차등, 중첩 글머리 목록(모든 깊이에서 마커 표시), 순서 목록 번호, 2×2 표 테두리가 모두 정상 표시되며 겹침/잘림 없이 1페이지에 출력됨. `**굵게**`는 마크업 없이 텍스트만 남음 | Claude (PDF 렌더링 직접 확인) |
