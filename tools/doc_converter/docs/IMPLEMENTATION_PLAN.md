---
toolname: doc_converter
description: doc_converter 4방향 변환기의 Phase별 구현 계획 (공통 인프라 선구축 후 방향별 순차 확장)
status: completed
write date: 2026-08-29 09:38
edit date: 2026-08-29 10:03
tags: [pdf, docx, markdown, converter, gui]
related doc: [PRD.md, SRS.md, reviews/DOCUMENT_REVIEW_2026-08-29_IMPLEMENTATION_PLAN.md]
version: 1.0
---

# Implementation Plan: doc_converter

## 1. 단계로 나누는 이유

SRS는 GUI·공통 상태 파이프라인 위에 서로 독립된 4개 변환 엔진(PDF→md, md→PDF, docx→md,
md→docx)을 얹은 구조이며 FR이 53개(FR-1~FR-53)에 달한다. 특히 PDF→md는 문자→줄→블록
3단계 휴리스틱 블록화(FR-17~29)를 새로 설계해야 해서 다른 세 방향보다 구현·검증 난이도가
훨씬 높고, docx→md도 OOXML 번호 목록(FR-38)과 병합 셀(FR-51~53) 저수준 처리가 필요하다.
반면 md→docx는 이미 저장소에 있는 `md_to_docx`와 유사한 검증된 패턴(python-docx 스타일
매핑)이라 리스크가 가장 낮다. 따라서 공통 인프라(파일 목록·사전 검사·원자적 저장·상태
판정·로그·배치 요약·테스트 하네스)를 가장 단순한 변환 방향과 함께 먼저 완성해 뼈대를 검증한
뒤, 나머지 방향을 위험도가 낮은 순서대로 하나씩 추가하는 것이 한 번에 전체를 구현하는 것보다
리스크가 낮다.

Phase 1~3은 모두 Phase 0이 만든 공통 GUI·상태 파이프라인·저장 로직·Markdown 파싱 모듈을
공유하며 수정할 수도 있으므로(예: Phase 2에서 만드는 표 이스케이프 함수를 Phase 3이 재사용),
"새 엔진만 추가하므로 기존 방향은 항상 안전하다"고 가정하지 않고 각 Phase마다 이전에 완료된
방향의 회귀 테스트를 재실행해 검증한다(5장, 각 Phase DoD 참고).

## 2. Phase 개요

| Phase | 목표 | 관련 요구사항(SRS FR-ID) | 자동화 테스트 파일 | 완료 기준 |
|---|---|---|---|---|
| Phase 0 | 공통 인프라(GUI 4탭 뼈대, 파일 목록, 출력 충돌 판정, 원자적 저장, 5상태 판정·로그·배치 요약, 테스트 하네스) + md→docx 방향 완전 구현 | FR-1~11, FR-12~14, FR-16, FR-42~44, FR-48~50 | `tests/test_common.py`, `tests/test_md_to_docx.py` | md→docx 탭으로 개별/폴더 모드 변환이 끝까지 동작하고, 다른 3개 탭은 UI만 존재(미구현 상태를 GUI에 명시) |
| Phase 1 | md→PDF 방향 추가 | FR-30~35 | `tests/test_md_to_pdf.py` | md→PDF 탭이 완전히 동작하며 한글 텍스트가 깨지지 않고, Phase 0 회귀 테스트가 통과함 |
| Phase 2 | docx→md 방향 추가(표 이스케이프, 병합 셀, DOCX 암호화/손상 판정, FR-16의 하이퍼링크·이미지 대체 텍스트 처리 포함) | FR-15, FR-16, FR-36~41, FR-47, FR-51~53 | `tests/test_docx_to_md.py` | docx→md 탭이 완전히 동작하며 병합 셀·암호화·손상 파일·하이퍼링크 텍스트 보존 시나리오가 모두 SRS 9장 기대대로 판정되고, Phase 0~1 회귀 테스트가 통과함 |
| Phase 3 | PDF→md 방향 추가(문자→줄→블록 휴리스틱, PDF 암호화/스캔 판정) + 전체 회귀·문서 마감 | FR-17~29, FR-45~46 | `tests/test_pdf_to_md.py`, 전체 회귀는 `tests/` 전체 실행 | PDF→md 탭이 완전히 동작하며 SRS 9장의 PDF 관련 모든 시나리오가 기대 상태대로 판정되고, `pytest tools/doc_converter/tests` 전체가 통과하며 README/TOOLS.md가 최신 상태임 |

## 3. Phase별 상세

### Phase 0: 공통 인프라 + md→docx

- 범위:
  - `requirements.txt`에 최소 버전을 고정하여 추가: `python-docx>=1.2.0`(`iter_inner_content()` 요구, SRS 8장), `markdown-it-py`(버전 스파이크 후 확정 — PyPI에 존재하는 실제 릴리스 중 `enable("table")` 코어 규칙과 Python 3.10 호환이 확인된 최소 버전으로 고정하며, 스파이크 전까지 임의의 버전 번호를 문서에 적지 않는다)
  - `requirements-dev.txt`(테스트 전용 의존성 파일)를 신설하여 `pytest`를 추가한다. `pytest tools/doc_converter/tests -v` 실행 전 `pip install -r requirements.txt -r requirements-dev.txt`를 설치 절차에 명시한다.
  - GUI 뼈대: 4개 탭(PDF→md, md→PDF, docx→md, md→docx), 처리 모드(개별/폴더) 선택, 입력/출력 경로 선택 다이얼로그(FR-1). GUI는 얇은 레이어로 두고, 실제 변환·판정 로직은 Tkinter에 의존하지 않는 순수 함수(예: `core/` 모듈)로 분리하여 GUI 없이 `pytest`로 호출·검증할 수 있게 한다.
  - 파일 목록 확정 로직: 폴더 모드 최상위·확장자·심볼릭 링크 제외 규칙(FR-2), 출력 경로 규칙(FR-3)
  - 공통 상태 파이프라인: 사전 검사 순서(FR-4, FR-5), 성공/경고/실패 판정 진입점(FR-6), 로그 항목(FR-7), 배치 요약(FR-8), 폴더 모드 파일 단위 예외 격리(FR-9), 원본 불변(FR-10)
  - 원자적 저장 공통 함수(FR-11): 임시 파일 → `os.replace()`, 실패 시 정리 및 기존 파일 보존
  - 출력 경로 충돌 판정 공통 로직(FR-48~50): 개별 모드 확인 대화상자, 폴더 모드 자동 건너뜀
  - Markdown 파싱 공통 모듈: `MarkdownIt("commonmark").enable("table")` 초기화(FR-13), UTF-8/LF 정규화(FR-12), 본문 문단 토큰 처리(FR-14). 인라인 렌더링 함수는 토큰 트리를 순회하며 텍스트 노드의 `content`만 이어붙이고, `strong`/`em` 등 마크업 토큰은 건너뛰고 내부 텍스트만 남기며, `link_open`/`link_close`는 버리되 그 사이 텍스트는 남긴다. `image` 토큰에는 별도의 `alt` 속성이 없으므로(공식 렌더러는 `image` 토큰의 `children`을 `renderInlineAsText()`로 일반 텍스트화한 결과를 렌더링 시점에 비로소 `alt` 속성으로 설정함, [공식 렌더러 구현](https://markdown-it-py.readthedocs.io/en/latest/_modules/markdown_it/renderer.html) 참고), 같은 인라인 렌더링 함수를 `image` 토큰의 `children` 배열에 재귀 적용해 대체 텍스트를 직접 계산하고 이미지 자체는 렌더링하지 않는다(FR-16, md→docx/md→PDF 입력 측 처리는 이 Phase에서 완료).
  - md→docx 변환 엔진(FR-42~44): 제목/목록(중첩)/표/본문 문단을 `python-docx` 스타일로 매핑, 맑은 고딕 폰트 설정
  - 나머지 3개 탭은 UI 요소는 존재하되 실행 시 "미구현" 안내만 표시(다음 Phase에서 활성화)
  - 테스트 하네스 구축: `tools/doc_converter/tests/` 디렉터리에 `pytest` 기반 테스트 추가, 고정 입력은 `tools/doc_converter/tests/fixtures/`에 둔다(`.docx`/`.pdf` 같은 바이너리 fixture는 손으로 편집하지 않고 `python-docx`/`reportlab` 등 같은 라이브러리로 생성하는 작은 스크립트를 `tests/fixtures/generate_fixtures.py`에 남겨 재현 가능하게 한다). 실행 명령은 `pytest tools/doc_converter/tests -v`로 고정한다.
  - GUI/시각 확인처럼 자동 assertion이 어려운 항목은 `tools/doc_converter/docs/manual_test_checklist.md`에 체크리스트로 남기고, Phase마다 실행 날짜·결과(Pass/Fail)·확인자를 기록한다.
  - 저장소 문서 갱신: `tools/doc_converter/README.md` 초안 작성(현재 Phase까지 동작하는 탭만 사용법 기재, 나머지는 "구현 예정"으로 명시), 루트 `TOOLS.md`가 없으므로 새로 생성하고 `doc_converter`를 "개발중" 상태로 등록(CLAUDE.md 5장)
  - 마이그레이션: 해당 없음(신규 Tool이며 기존 데이터·설정을 변경하지 않음). README에 이 사실을 명시한다.
- 이번 Phase에서 제외하는 것(다음 Phase로 미룸):
  - PDF→md, md→PDF, docx→md의 실제 변환 로직
  - Markdown 표 생성 시 이스케이프(FR-15) — PDF→md/docx→md에서만 필요하므로 해당 Phase로 이동
  - DOCX/PDF 암호화·손상 판정(FR-45~47) — 미지원 방향이므로 해당 Phase로 이동
  - docx→md·PDF→md 입력 측의 FR-16 처리(하이퍼링크 표시 텍스트, 이미지 대체 텍스트) — 해당 엔진이 구현되는 Phase 2·3에서 함께 처리
- 완료 기준(Definition of Done):
  - `pytest tools/doc_converter/tests -v` 실행 시 `tests/test_common.py`, `tests/test_md_to_docx.py`의 모든 테스트가 통과함. 이 두 파일이 SRS 9장의 "md→docx 기본 변환", "출력 충돌" 4개 시나리오, "폴더 모드 부분 실패/비재귀/빈 대상", "출력 폴더 쓰기 권한 없음", "GUI 연속 처리", "md→PDF/md→docx 잘못된 인코딩"(공통 FR-12 부분) 각각에 대응하는 테스트 함수를 포함함
  - 제목·중첩 목록·표·일반 문단·링크·강조·대체 텍스트가 있는 이미지가 섞인 `.md` 파일을 md→docx 탭(개별/폴더 모드)으로 변환하면 결과 `.docx`에 링크/강조 마크업이나 이미지 없이 표시 텍스트와 이미지 대체 텍스트만 남음. 이는 `test_md_to_docx.py`의 자동 assertion(문단 텍스트에 URL·마크업 문자가 없고 대체 텍스트 문자열이 포함되는지)으로 검증하며, 문서 스타일 적용 여부만 `manual_test_checklist.md`에 육안 확인으로 남긴다(FR-16)
  - `tools/doc_converter/README.md`와 루트 `TOOLS.md`가 존재하고 현재 구현 범위(md→docx만 동작)와 일치함

### Phase 1: md→PDF 추가

- 범위:
  - `requirements.txt`에 `reportlab`을 설치 스파이크로 검증한 최소 버전(예: `reportlab>=4.0`)으로 고정하여 추가
  - Phase 0의 공통 Markdown 파싱 모듈(FR-16 인라인 렌더링 포함, 이미지 `alt` 텍스트 처리 포함)을 재사용하여 md→PDF 변환 엔진 구현(FR-30~35): `pdfmetrics.registerFont`로 맑은 고딕 등록, 제목 레벨별 크기 차등, 목록 들여쓰기, `platypus.Table`, 이미지 무시(대체 텍스트만 본문에 남김, FR-16)
  - md→PDF 탭 활성화
  - `requirements-dev.txt`에 `pdfplumber`를 테스트 전용 의존성으로 추가한다(생성된 PDF를 다시 읽어 텍스트를 검증하기 위함). 이 패키지는 Phase 3에서 PDF→md의 런타임 의존성으로 승격되며 동일 버전을 그대로 재사용하므로 버전 중복 관리가 생기지 않는다.
  - `tests/test_md_to_pdf.py` 작성: 구조 assertion이 가능한 부분(예: `reportlab`이 생성한 PDF를 `requirements-dev.txt`의 `pdfplumber`로 다시 읽어 제목/목록/표/이미지 대체 텍스트가 기대와 일치하는지)은 자동화하고, 폰트 렌더링·레이아웃처럼 시각 확인이 필요한 부분만 `manual_test_checklist.md`에 남긴다
  - `tools/doc_converter/README.md`에 md→PDF 탭 사용법 추가
- 이번 Phase에서 제외하는 것:
  - PDF를 읽어 들이는 방향(PDF→md)의 어떤 로직도 포함하지 않음(`pdfplumber`는 이 Phase에서 테스트 전용으로만 사용함)
- 완료 기준(Definition of Done):
  - `pip install -r requirements.txt -r requirements-dev.txt` 후 `pytest tools/doc_converter/tests -v` 전체 실행 시 Phase 0의 기존 테스트(`test_common.py`, `test_md_to_docx.py`)와 신규 `test_md_to_pdf.py`가 모두 통과함(회귀 없음 확인)
  - SRS 9장의 "md→PDF 기본 변환", "md→PDF 잘못된 인코딩", "md→PDF 이미지 제외 확인" 시나리오와 이미지 대체 텍스트 보존(FR-16)이 자동 테스트로 검증됨
  - 생성된 PDF를 열어 한글이 깨지지 않고 제목/목록/표가 육안으로 확인됨(`manual_test_checklist.md`에 결과 기록)

### Phase 2: docx→md 추가

- 범위:
  - `requirements.txt`에 `olefile`을 설치 스파이크로 검증한 버전으로 고정하여 추가
  - Markdown 표 생성 공통 함수에 이스케이프 규칙 구현(FR-15): 파이프·백슬래시 이스케이프, 셀 내부 줄바꿈 치환
  - DOCX 미지원/손상 판정(FR-47): 파일 시그니처(ZIP/OLE) 확인 → OLE인 경우 `olefile`로 `EncryptionInfo`/`EncryptedPackage` 스트림 확인
  - docx→md 변환 엔진(FR-36~41): `iter_inner_content()` 순회, 제목 스타일 매핑, 목록 판정(`numPr`/`numId`/`ilvl`/`numFmt` 우선, 스타일명 폴백), 일반 문단, 표 변환, 이미지 무시
  - FR-16(docx→md 입력 측): SRS가 요구하는 `python-docx>=1.2.0`에서는 `Paragraph.text`가 이미 `<w:hyperlink>` 표시 텍스트를 포함하므로(공식 API), 문단 텍스트 추출에는 raw XML 순회 없이 `paragraph.text`(문서 순서가 필요하면 `paragraph.iter_inner_content()`가 Run/Hyperlink를 순서대로 제공)를 사용해 링크 URL 없이 표시 텍스트만 남긴다. 이미지 대체 텍스트는 python-docx에 공개 접근자가 없으므로 이 경우에만 제한적으로 `wp:docPr`의 `descr` 속성을 XML에서 직접 읽어, 이미지가 있던 자리에 그 텍스트만 남기고 없으면 빈 문자열로 둔다(FR-41에 따라 이미지 자체는 추출하지 않음)
  - 표 병합 셀 처리(FR-51~53): 가로/세로 병합 펼침 규칙, 경고 상태 연결
  - docx→md 탭 활성화
  - `tests/test_docx_to_md.py` 작성: 순서 보존, 표 이스케이프, 병합 셀, OOXML 번호 목록, 암호화/레거시 판정, 하이퍼링크 텍스트 보존 각각에 대응하는 테스트 함수 포함. 필요한 `.docx` fixture는 `tests/fixtures/generate_fixtures.py`에 `python-docx`로 생성하는 코드를 추가해 재현 가능하게 한다
  - `tools/doc_converter/README.md`에 docx→md 탭 사용법 추가
- 이번 Phase에서 제외하는 것:
  - PDF를 다루는 어떤 로직도 포함하지 않음
  - PDF→md 입력 측의 FR-16 처리(Phase 3에서 다룸)
- 완료 기준(Definition of Done):
  - `pytest tools/doc_converter/tests -v` 전체 실행 시 Phase 0~1의 기존 테스트와 신규 `test_docx_to_md.py`가 모두 통과함(회귀 없음 확인)
  - SRS 9장의 "docx→md 기본 변환(순서 보존)", "docx→md 표 셀 이스케이프", "docx→md 병합 셀", "docx→md OOXML 번호 목록", "docx→md 암호화 DOCX", "docx→md 레거시/손상 파일" 시나리오가 자동 테스트로 검증됨
  - 하이퍼링크와 대체 텍스트가 있는 이미지를 포함한 `.docx`를 변환했을 때, 결과 `.md`에 링크 URL 없이 표시 텍스트만 남고 이미지 자리에는 대체 텍스트(있는 경우)만 남음이 테스트로 확인됨

### Phase 3: PDF→md 추가

- 범위:
  - `requirements.txt`에 `pdfplumber`, `pypdf`를 설치 스파이크로 검증한 버전으로 고정하여 추가
  - PDF 미지원 판정(FR-45~46): `pypdf`로 암호화 확인, `pdfplumber`로 텍스트 레이어 유무 확인
  - PDF→md 변환 엔진(FR-17~29): 문자/표 추출 → 표 영역 제외 → 줄 그룹화 → 혼합 크기 줄 대표 크기 → 블록 분리(목록 마커 경계 포함) → 블록 대표 크기·top 정의 → 문서 순서 병합 → 기준 본문 크기 결정 → 제목 클러스터링 → 목록/본문 변환 → 표 변환 → 경고 판정
  - FR-16(PDF→md 입력 측): PDF의 하이퍼링크는 별도 주석(annotation) 객체이며 본문 문자 스트림에 URL이 섞이지 않으므로 링크 부분은 추가 구현 없이 충족된다(결과 텍스트에 URL이 섞여 나오지 않는지 테스트로 확인). 다만 이미지는 FR-28에 따라 이미지 객체 자체는 추출하지 않되, 태그된(tagged) PDF의 경우 `pdfplumber`가 구조 트리(structure tree)를 통해 이미지 요소의 `alt_text`를 제공할 수 있으므로, 구조 트리에서 `alt_text`를 읽을 수 있으면 이미지가 있던 자리에 그 텍스트만 남기고, 구조 트리가 없거나 `alt_text`가 없는(태그되지 않은 대다수 PDF) 경우에는 빈 문자열로 둔다(FR-16)
  - PDF→md 탭 활성화
  - `tests/test_pdf_to_md.py` 작성: SRS 9장의 PDF→md 관련 10개 시나리오(기본 변환, 제목 없는 문서, 혼합 크기 줄, 문단 분리, 다중 목록 항목, 줄바꿈된 목록 항목, 표와 본문 중복 제거 확인, 암호화 PDF, 스캔 PDF, 이미지 제외 확인)와, 표 셀에 파이프·백슬래시·줄바꿈이 섞인 PDF 표를 이용한 FR-15 이스케이프 검증 각각에 대응하는 테스트 함수 포함. 이 fixture들은 모두 `reportlab`으로 생성하는 코드를 `generate_fixtures.py`에 추가한다
  - 태그된(tagged) PDF의 이미지 대체 텍스트 보존(FR-16)은 오픈소스 `reportlab`이 구조 트리 태깅을 지원하지 않으므로(ReportLab Plus라는 상용 버전 전용 기능) 별도로 처리한다: `tests/fixtures/tagged_image_alt_text.pdf`에 `/StructTreeRoot`·`/Figure`·`/Alt` 항목을 가진 최소 구조의 tagged PDF를 raw PDF 객체 문법으로 직접 작성해 저장소에 고정 fixture로 포함하고, 같은 폴더에 구조와 작성 근거를 설명하는 `tagged_image_alt_text.pdf.md`를 둔다(새 pip 의존성 추가 없음). 이 방식의 실현 가능성은 4장의 신규 스파이크 항목으로 Phase 3 착수 전에 확인한다
  - `tests/test_pdf_to_md.py`에 위 고정 tagged PDF fixture를 읽어 대체 텍스트가 보존되는지 확인하는 테스트를 추가한다(스파이크가 실현 불가능으로 결론 나면 4장의 실패 시 조치를 따른다)
  - `tools/doc_converter/README.md`를 4개 탭 전체 사용법으로 완성하고, 알려진 제약(단일 열 레이아웃 가정, 제목 휴리스틱 한계 등)을 SRS 10장 기준으로 기재. 루트 `TOOLS.md`의 `doc_converter` 상태를 "완료"로 갱신
- 이번 Phase에서 제외하는 것:
  - 없음(SRS 범위 전체가 이 Phase로 마무리됨)
- 완료 기준(Definition of Done):
  - `pip install -r requirements.txt -r requirements-dev.txt` 후 `pytest tools/doc_converter/tests -v`(Phase 0~3 전체 테스트)가 모두 통과함 — 이것이 4방향 전체 및 공통 요구사항(FR-1~FR-53)에 대한 최종 회귀 게이트다
  - SRS 9장의 PDF→md 관련 모든 시나리오와 PDF 표의 FR-15 이스케이프가 자동 테스트로 검증됨
  - 태그된 PDF의 FR-16 이미지 대체 텍스트는 고정 fixture 기반 자동 테스트로 검증되거나(스파이크 성공 시), 4장의 실패 시 조치에 따라 자동화를 포기한 경우 `manual_test_checklist.md`에 그 사유와 수동 확인 결과가 기록됨
  - README.md/TOOLS.md가 실제 GUI 동작(4개 탭 모두 활성화)과 대조해 일치함

## 4. 불확실 요소 / 선(先) 확인 필요 항목

| 항목 | 불확실한 이유 | 확인 방법(스파이크/프로토타입 등) | 어느 Phase 전에 확인해야 하는가 | 실패 시 조치 |
|---|---|---|---|---|
| 대상 Windows/Python 3.10+ 환경에서 6개 외부 패키지의 wheel 설치 가능 여부(특히 `python-docx`의 `lxml`) | SRS 8장에서 "목표"로 남겨둔 항목. 컴파일 도구 없이 설치되는지 실제 확인 필요 | 대상 Python 버전 가상환경에서 `pip install python-docx pdfplumber pypdf olefile reportlab markdown-it-py` 실행해 소스 빌드 없이 완료되는지 확인, 성공한 정확한 버전을 `requirements.txt`에 고정 | Phase 0 | 특정 패키지에 wheel이 없으면: (1) 인접 버전으로 재시도, (2) 그래도 없으면 Phase 0 착수를 중단하고 대체 라이브러리를 검토, (3) 대체 라이브러리가 SRS에 기록된 라이브러리와 다르면 SRS를 먼저 수정·재승인한 뒤 진행 |
| `reportlab`에서 `맑은 고딕` 등록 후 한글 표/목록 레이아웃이 실제로 깨지지 않는지 | 시스템 폰트 경로 참조 방식이 `platypus.Table`/문단 스타일과 결합했을 때 실제로 잘 작동하는지 문서만으로는 확신 어려움 | 제목·목록·표·한글이 섞인 샘플 `.md`로 프로토타입 PDF 생성 후 육안 확인 | Phase 1 | 렌더링이 깨지면 Phase 1 착수를 중단하고 폰트 임베딩 방식(`TTFont` 서브셋 옵션 등) 또는 대체 PDF 라이브러리를 검토한 뒤 SRS FR-31 갱신 여부를 판단하고 필요 시 재승인 후 진행 |
| `python-docx`의 `numbering.xml` 저수준 파싱(`numId`→`abstractNumId`→`ilvl`→`numFmt`) 구현 방식 | python-docx에 고수준 numbering API가 없어(SRS 5장 확인 사항) 직접 XML 순회 코드를 작성해야 함 | `List Paragraph` + 커스텀 `numPr`을 가진 샘플 `.docx`로 프로토타입 작성 후 `numFmt` 값이 기대대로 읽히는지 확인 | Phase 2 | 저수준 파싱이 예상보다 불안정하면 Phase 2 착수를 중단하고 스타일명 폴백만 사용하는 축소 범위를 검토한 뒤, SRS FR-38 범위를 수정할지 사용자와 상의하고 필요 시 재승인 후 진행 |
| `pdfplumber`의 `doctop`/`find_tables()` 좌표 체계가 회전된 페이지에서도 FR-19·FR-23의 가정(단일 열, top 오름차순)과 맞는지 | 공식 문서는 좌표 옵션은 설명하지만 회전 페이지 처리 사례는 제공하지 않음. 회전 페이지는 SRS 10장에서 범위 밖으로 명시했으므로 정상 페이지에서만 검증하면 됨 | 정상(비회전) 샘플 PDF로 문자/표 bbox를 실제로 추출해 FR-19~23 규칙이 기대한 줄/블록으로 묶이는지 소규모 스크립트로 확인 | Phase 3 | 정상 페이지에서도 좌표 가정이 맞지 않으면 Phase 3 착수를 중단하고 블록화 임계값(허용 오차 50%/300%, 1.5배 간격 등)을 재조정하거나 대안 라이브러리를 검토하며, 임계값 변경이 SRS FR-19~21 수치와 달라지면 SRS를 먼저 수정·재승인한 뒤 진행 |
| 새 pip 의존성 없이 raw PDF 객체 문법만으로 `/StructTreeRoot`·`/Figure`·`/Alt`를 가진 최소 tagged PDF를 손으로 작성할 수 있는지(오픈소스 `reportlab`은 태깅을 지원하지 않음) | PDF 구조 트리 문법은 사양은 공개되어 있으나 실제로 `pdfplumber`가 그 결과물에서 `alt_text`를 정상적으로 읽어내는지는 직접 만들어 봐야 확인 가능함 | 최소한의 텍스트 기반 PDF(한 페이지, 이미지 XObject 1개, `/StructTreeRoot`와 `Alt` 항목이 있는 `/Figure` 구조 요소)를 손으로 작성한 뒤 `pdfplumber`로 열어 `alt_text`가 읽히는지 확인 | Phase 3 | 작성한 fixture에서 `alt_text`가 읽히지 않으면: (1) `pdfplumber` 문서의 다른 구조 트리 접근 경로를 재시도, (2) 그래도 안 되면 이 하위 시나리오의 자동 테스트를 포기하고 SRS FR-16의 PDF 이미지 대체 텍스트 요구사항이 "가능한 경우에 한함(best-effort, 자동 검증 대상 아님)"임을 SRS에 명시하도록 사용자와 상의 후 필요 시 SRS를 수정·재승인한다 |

각 스파이크의 실행 결과(성공/실패, 확정된 버전, 발견된 제약)는 `manual_test_checklist.md`
상단에 날짜와 함께 기록해 재현 가능하게 남긴다.

## 5. Phase 간 의존성

Phase 0은 GUI·파일 목록·사전 검사·원자적 저장·상태 판정·로그·배치 요약·테스트 하네스라는
공통 골격과 Markdown 파싱 공통 모듈을 만들며, Phase 1~3은 모두 이 골격 위에 변환 엔진 하나씩을
추가하는 구조이므로 Phase 0이 반드시 먼저 끝나야 한다. Phase 1(md→PDF)과 Phase 2(docx→md)는
서로 다른 라이브러리(reportlab vs olefile/python-docx 읽기)를 사용하고 새로 작성하는 코드
경로도 겹치지 않아 Phase 0 완료 후에는 순서를 바꾸거나 병행 진행해도 무방하다. 다만 본 계획은
위험도가 낮은 순서(md→PDF → docx→md → PDF→md)를 기본 순서로 한다. Phase 3(PDF→md)은 별도
라이브러리(`pdfplumber`, `pypdf`)를 사용하지만 Markdown 표 이스케이프(FR-15)를 Phase 2에서
이미 구현해 재사용하므로 Phase 2 이후에 진행한다.

이전 Phase가 만든 공통 계층(GUI 디스패치, 상태 파이프라인, 저장, Markdown 생성/파싱 함수,
`requirements.txt`)은 이후 Phase에서 확장되거나 리팩터링될 수 있으므로, "새 엔진 코드만
추가하니 항상 안전하다"고 가정하지 않는다. 대신 각 Phase의 완료 기준에 이전 모든 Phase의
자동화 테스트를 함께 재실행하는 항목을 포함시켜(2·3장), 공유 계층 변경으로 인한 회귀를
Phase 완료 판정 시점에 항상 실측으로 확인한다.

## 6. 중단 시 상태

- **마이그레이션**: 해당 없음. `doc_converter`는 신규 Tool이며 기존 데이터·설정·다른 Tool의
  동작을 변경하지 않는다.
- **부분 완료 시 사용 가능 범위**: Phase 0만 완료되고 중단되어도 md→docx 방향은 PRD·SRS
  요구사항을 완전히 만족하는 상태로 독립적으로 사용 가능하며, 나머지 3개 탭은 "미구현" 안내만
  표시되어 사용자가 오작동으로 오인하지 않는다. Phase 1 또는 Phase 2까지 완료되고 중단되어도
  이미 완료된 방향들은 각 Phase 완료 시점에 실행한 자동화 테스트(2·3장)로 정상 동작이 확인된
  상태이며, 아직 구현되지 않은 방향만 미구현 안내가 남는다.
- **롤백 경계**: 각 Phase는 DoD를 통과한 시점의 커밋을 그 Phase의 롤백 지점으로 삼는다(제2원칙에
  따른 Phase 완료 커밋). 어느 Phase 진행 중 공유 계층 변경이나 의존성 갱신이 문제를 일으키면,
  그 Phase가 변경한 저장소 파일 전체 — 코드, `requirements.txt`/`requirements-dev.txt`,
  `README.md`/`TOOLS.md`, `manual_test_checklist.md`, 테스트/fixture 파일 포함 — 를 직전 Phase의
  롤백 지점으로 되돌린다. 사용자가 실제로 변환해 생성한 출력 파일(사용자의 문서 산출물)만은
  저장소 파일이 아니므로 자동으로 삭제하거나 되돌리지 않는다 — 이는 FR-10(원본 불변)·
  FR-11(원자적 저장)이 보장하는 범위 밖의, 이미 완료되어 사용자에게 전달된 산출물이기 때문이다.
