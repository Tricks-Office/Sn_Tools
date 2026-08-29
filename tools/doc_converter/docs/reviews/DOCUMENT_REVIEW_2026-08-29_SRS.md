---
toolname: doc_converter
description: doc_converter SRS 구현 준비도 문서 리뷰
status: completed
write date: 2026-08-29 09:00
edit date: 2026-08-29 09:30
tags: [document-review, srs]
related doc: [../SRS.md]
version: 1.3
review target: tools/doc_converter/docs/SRS.md
review target version: 0.4 (blob d2cfb696fd32, untracked; baseline a1364e2)
reviewer: Codex
verdict: 승인
---

# Document Review: doc_converter / SRS

## 1. 리뷰 개요

| 항목 | 내용 |
|---|---|
| 리뷰 대상 | `tools/doc_converter/docs/SRS.md` |
| 대상 버전/커밋 | version 0.4 / blob `d2cfb696fd32` / 기준 커밋 `a1364e2` / 현재 untracked 작업 트리 |
| 문서 종류 | SRS |
| 리뷰 목적 | 승인된 PRD 추적성 및 구현 가능한 상세 요구사항·상태·오류·테스트 계약 검증 |
| 포함 범위 | SRS 전체, 승인 PRD, 관련 기술·외부 패키지 제약 |
| 제외 범위 | 구현 코드 및 Implementation Plan |

## 2. 기준 문서

| 문서 | 버전/상태 | 관계 및 적용 기준 |
|---|---|---|
| `AGENTS.md` | 현재 작업 트리 | SRS 리뷰 절차 및 승인 기준 |
| `CLAUDE.md` | 기준 커밋 `a1364e2` | 개발·문서 작성 규칙 |
| `tools/doc_converter/docs/PRD.md` | 1.0 / completed | 승인된 상위 요구사항 |
| `tools/doc_converter/docs/reviews/DOCUMENT_REVIEW_2026-08-29_PRD.md` | 1.2 / completed / 승인 | PRD 승인 근거 |
| `tools/doc_converter/docs/SRS.md` | 0.4 / in-review | 3차 재리뷰 대상 |

## 3. 체크리스트

판정: `충족`, `부분 충족`, `미충족`, `확인 불가`, `해당 없음`

| 검토 항목 | 판정 | 문서 위치 | 근거 및 비고 |
|---|---|---|---|
| 모든 필수 PRD 요구사항이 FR-ID로 추적된다 | 충족 | `SRS.md:37-138` | GUI·변환·상태·저장·본문·목록·표 요구사항이 FR-1~FR-53에 연결됐다. |
| 기능 요구사항이 모호하지 않고 검증 가능하다 | 충족 | `SRS.md:72-84` | PDF 줄·블록·제목·목록 경계와 상태 판정이 결정 규칙으로 정의됐다. |
| 입력 타입·필수 여부·유효성 규칙이 충분하다 | 충족 | `SRS.md:55-63`, `SRS.md:141-151` | UTF-8, 줄바꿈, Markdown 프로필과 경로 규칙이 정의됐다. |
| 출력 계약이 충분하다 | 충족 | `SRS.md:52-63`, `SRS.md:153-159` | 원자적 저장과 Markdown 이스케이프·표시 텍스트 보존이 추가됐다. |
| 오류·부분 실패·상태 전이가 정의됐다 | 충족 | `SRS.md:109-123`, `SRS.md:161-201` | DOCX 암호화/손상 구분, 파일 격리, 임시 파일 정리와 상태 전이가 정의됐다. |
| 성능·보안·로깅·운영 환경이 구체적이다 | 충족 | `SRS.md:133-139` | 플랫폼, 민감정보 책임 경계, 로깅과 저장 신뢰성이 구체화됐다. |
| 외부 패키지 계약이 공식 사양과 일치한다 | 충족 | `SRS.md:210-226` | wheel 기반 pip 설치 조건과 `lxml` 네이티브 의존성이 구분됐다. |
| 정상·경계·실패 테스트가 필수 FR을 포괄한다 | 충족 | `SRS.md:221-249` | 관련 FR 열과 본문·순서·암호화·원자적 저장·권한·빈 폴더 시나리오가 추가됐다. |
| PRD 비범위와 충돌하거나 불필요한 기능을 추가하지 않는다 | 충족 | `SRS.md:209-212` | 이미지·OCR·재귀·타 OS 등 PRD 비범위와 일치한다. |
| 실제 구현 가능한 수준으로 기술 결정이 완료됐다 | 충족 | `SRS.md:55-138`, `SRS.md:210-226` | 방향별 변환, PDF 블록화, 원자적 저장과 의존성 설치 조건이 구현 가능한 수준으로 결정됐다. |

## 4. 요구사항 추적성

| 상위 요구사항/결정 | SRS FR/항목 | 판정 | 누락·충돌 사항 |
|---|---|---|---|
| 4개 GUI 변환 방향과 개별/폴더 모드 | FR-1~FR-3 | 충족 | 없음 |
| 최상위 파일만, 심볼릭 링크 제외 | FR-2 | 충족 | 확장자 대소문자 포함 |
| 다섯 결과 상태·로그·배치 집계 | FR-4~FR-9, 6장 | 충족 | 상태 흐름 자체는 일관됨 |
| 원본 입력 불변 | FR-10 | 충족 | 기존 출력 덮어쓰기 중 실패 안전성은 별도 누락 |
| 일반 본문 텍스트와 원래 블록 순서 보존 | FR-14, FR-17~29, FR-36~42 | 충족 | 네 방향의 본문과 순서 규칙이 정의됨 |
| PDF 제목·목록·표 변환 | FR-17~FR-29 | 충족 | char→line→block과 목록 표식별 항목 경계 및 줄바꿈 결합이 정의됨 |
| Markdown→PDF 변환 | FR-12~FR-16, FR-26~FR-31 | 충족 | 일반 문단과 코어 table 규칙 포함 |
| DOCX→Markdown 변환 | FR-15~FR-16, FR-32~FR-37, FR-47~FR-49 | 충족 | 문서 순서·본문·OOXML 번호 목록·병합 표 규칙 포함 |
| Markdown→DOCX 변환 | FR-12~FR-16, FR-38~FR-40 | 충족 | 일반 문단과 코어 table 규칙 포함 |
| 보호 PDF/DOCX·스캔 PDF 미지원 | FR-41~FR-43 | 충족 | OLE/ZIP 서명과 스트림으로 암호화·손상을 구분함 |
| 무확인 덮어쓰기 금지 | FR-11, FR-44~FR-46 | 충족 | 동일 디렉터리 임시 파일과 원자적 교체로 기존 출력 보존 포함 |
| Windows·Python 3.10+·pip-only | 4장, 8장 | 충족 | 순수 Python과 wheel 설치 조건을 구분하고 구현 착수 시 설치 재검증을 명시함 |
| 이미지·고급 서식·OCR·재귀·타 OS 제외 | FR-15, FR-21, FR-25, FR-28, 10장 | 충족 | 없음 |

## 5. 발견 사항

### [High] 일반 본문과 블록 순서 보존 요구사항이 방향별 변환 설계에서 누락됨

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/SRS.md:51-85`
- 관련 기준: PRD 5장 성공/실패 기준, PRD 5장 방향별 지원 구조의 “본문 텍스트”, AGENTS.md 3.4 출력 계약 및 PRD 추적성
- 문제: 방향별 FR은 제목·목록·표·이미지만 다루며 일반 본문 문단을 출력하는 규칙이 없다. 또한 문단·목록·표를 원래 문서 순서대로 조립하는 공통 중간 표현이나 순회 규칙이 없다. 특히 `python-docx`의 `paragraphs`와 `tables`를 별도 순회하거나 PDF의 전체 문자와 표를 독립 추출하면 순서가 바뀌거나 표 텍스트가 중복될 수 있다.
- 구현에 미치는 영향: 제목 사이의 본문이 사라지거나 모든 표가 문서 끝으로 이동할 수 있고, 이는 PRD에서 텍스트 누락을 실패로 규정한 핵심 계약을 위반한다.
- 근거: FR-16과 FR-26은 파싱 대상/매핑 대상으로 제목·목록·표만 열거하고, FR-22~FR-24도 일반 문단과 문서 순서를 다루지 않는다. `python-docx` 공식 API는 문단과 표를 문서 순서로 제공하는 `iter_inner_content()`를 별도로 제공한다([공식 문서](https://python-docx.readthedocs.io/en/latest/api/document.html)).
- 권장 방향: 네 변환 방향 모두에 일반 문단과 표시 텍스트 보존 FR을 추가하고, 블록 순서가 유지되는 공통 표현을 정의한다. DOCX는 `iter_inner_content()` 또는 동등한 XML 순회, PDF는 표 bbox와 텍스트 bbox를 이용한 순서 병합 및 표 영역 문자 중복 제거 규칙을 명시한다.
- 재리뷰 근거: Markdown/DOCX 방향의 일반 본문·블록 순서와 PDF 표 bbox 중복 제거·순서 병합은 `SRS.md:55-105`에 반영됐다. 그러나 `SRS.md:69-77`은 char 객체가 어떤 좌표 허용오차와 줄/문단 경계로 “문단 블록”이 되는지 정의하지 않으며, 제목과 목록 판정도 그 미정 블록에 의존한다. 따라서 PDF 방향에 한해 Open 상태를 유지한다.
- 2차 재리뷰 근거: `SRS.md:32-33`, `SRS.md:72-81`, `SRS.md:232-236`에서 char→line→block, 대표 크기, 블록 좌표, 표/블록 순서와 대응 테스트를 정의했다. 원래 누락 문제는 해소됐으며, 새 목록 경계 결함은 별도 발견 사항으로 분리한다.

### [High] PDF 제목 휴리스틱이 일반 본문 글자 크기까지 제목으로 승격함

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/SRS.md:56-58`
- 관련 기준: PRD 5장 방향별 허용 손실, SRS FR-11~FR-12, 테스트 시나리오 `PDF→md 기본 변환`
- 문제: 상위 최대 4개 “고유 글자 크기”를 모두 H1~H4로 매핑하므로 본문 크기를 식별하지 않는다. 고유 크기가 4개 이하인 일반 PDF에서는 가장 작은 본문 크기까지 제목이 된다. 부동소수점 크기를 정확히 고유값으로 취급하면 사실상 같은 크기의 미세한 차이도 별도 제목 레벨이 될 수 있다.
- 구현에 미치는 영향: 일관된 제목 2단계와 본문을 가진 정상 입력조차 본문 전체가 H3으로 변환되어 기본 성공 시나리오를 만족하지 못한다.
- 근거: 글자 크기가 20pt(H1), 14pt(H2), 11pt(본문) 세 종류인 문서에서 FR-12는 세 크기를 각각 H1, H2, H3로 지정하고 본문 크기를 남기지 않는다.
- 권장 방향: 가장 빈번한 글자 크기 등으로 본문 기준 크기를 먼저 결정하고, 허용 오차로 크기를 클러스터링한 뒤 본문보다 큰 그룹만 제한된 제목 레벨로 매핑한다. 본문보다 작거나 같은 크기의 처리와 동률·페이지별 변형 규칙을 정하고 테스트 예제를 추가한다.
- 재리뷰 근거: `SRS.md:31`, `SRS.md:72-73`, `SRS.md:225-226`에 최빈 문자 크기 기반 본문 기준, ±0.5pt 클러스터, 본문 이하 제외와 대표 테스트가 추가됐다. 클러스터 동률/경계 세부는 PDF 블록 생성 규칙 보완 시 함께 명확히 할 수 있다.

### [High] 지정한 `mdit-py-plugins` table 확장 API가 존재하지 않음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/SRS.md:65`, `tools/doc_converter/docs/SRS.md:83`, `tools/doc_converter/docs/SRS.md:187`
- 관련 기준: PRD 7장 pip-only 기술 타당성, SRS FR-16·FR-26, AGENTS.md 3.5 외부 라이브러리 공식 사양 검증
- 문제: 문서는 table 확장을 `mdit-py-plugins`에서 제공한다고 전제하지만, 표 규칙은 `markdown-it-py` 코어에 내장되어 있으며 `mdit-py-plugins`에 별도 table 플러그인은 없다.
- 구현에 미치는 영향: 설계대로 table 플러그인을 import/use하면 구현 시 API를 찾을 수 없어 Markdown 표 변환이 시작되지 않는다.
- 근거: 공식 `markdown-it-py` 문서는 `MarkdownIt("commonmark").enable("table")` 또는 GFM preset을 사용하도록 안내하며, `mdit-py-plugins`는 별도 확장 모음으로 구분한다([markdown-it-py 공식 문서](https://markdown-it-py.readthedocs.io/en/latest/plugins.html), [mdit-py-plugins 공식 문서](https://mdit-py-plugins.readthedocs.io/en/stable/index.html)).
- 권장 방향: Markdown 문법 프로필을 CommonMark+내장 table 규칙 등으로 확정하고 정확한 초기화 코드를 계약으로 적는다. 다른 `mdit-py-plugins` 기능을 사용하지 않는다면 해당 의존성을 제거한다.
- 재리뷰 근거: `SRS.md:60`, `SRS.md:83`, `SRS.md:105`, `SRS.md:217`에서 `MarkdownIt("commonmark").enable("table")`로 수정하고 `mdit-py-plugins`를 제거했다.

### [Medium] PDF 제목 오인식의 경고 판정을 실행 시점에 결정할 규칙이 없음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/SRS.md:45`, `tools/doc_converter/docs/SRS.md:56-58`, `tools/doc_converter/docs/SRS.md:149-155`, `tools/doc_converter/docs/SRS.md:195-196`
- 관련 기준: PRD 5장 성공/경고/실패 판정, SRS FR-6, 상태 흐름 및 테스트 시나리오
- 문제: 변환기는 원본 PDF의 실제 제목 의미를 알 수 없는데, 어떤 관찰 가능한 조건에서 제목 오인식을 경고로 판정할지 정의하지 않는다. “글자 크기가 불규칙함”도 수치 또는 규칙이 없다.
- 구현에 미치는 영향: 동일한 PDF가 구현에 따라 성공 또는 경고가 되고, `PDF→md 제목 오인식` 테스트의 상태 assertion을 자동화할 수 없다.
- 근거: FR-12는 크기를 기계적으로 매핑할 뿐 그 결과가 오인식인지 확인하는 비교 기준을 제공하지 않는다.
- 권장 방향: 휴리스틱을 사용한 모든 PDF를 경고로 처리하거나, 클러스터 분포·본문 대비 크기·출현 빈도 등 결정 가능한 경고 조건을 명시한다. 테스트 입력에는 조건을 충족하는 구체적인 크기/빈도를 적는다.
- 재리뷰 근거: `SRS.md:77`에서 Heading 문자가 하나라도 있으면 항상 경고, 없으면 해당 사유로 경고하지 않는 결정 규칙을 명시했고 `SRS.md:225-226`에 양쪽 테스트를 추가했다.

### [Medium] DOCX 열기 예외만으로 암호화와 손상 파일을 구분할 수 없음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/SRS.md:93`, `tools/doc_converter/docs/SRS.md:165`, `tools/doc_converter/docs/SRS.md:168`, `tools/doc_converter/docs/SRS.md:202`
- 관련 기준: PRD 5장 `미지원`/`실패` 구분, SRS FR-31 및 예외 처리
- 문제: `python-docx`로 열 때 발생하는 예외를 암호 보호의 근거로 사용하면, 잘못된 ZIP·손상된 OOXML·확장자만 `.docx`인 파일도 암호화 문서로 오분류된다. 같은 SRS는 손상된 파일을 실패로 요구하므로 상태 계약이 충돌한다.
- 구현에 미치는 영향: 복구나 입력 수정이 필요한 손상 파일이 “지원하지 않는 암호 문서”로 표시되어 사용자가 원인을 잘못 판단하고 배치 집계도 달라진다.
- 근거: `python-docx` 유지관리자 설명에 따르면 `PackageNotFoundError`는 경로가 없거나, 파일이 ZIP이 아니거나, 로드 가능한 OPC 패키지가 아닌 경우처럼 여러 원인을 포괄한다([공식 저장소 이슈 설명](https://github.com/python-openxml/python-docx/issues/758)).
- 권장 방향: 파일 서명/컨테이너와 OOXML 구조를 단계적으로 검사해 암호화·손상·잘못된 형식을 구분하거나, 신뢰 가능한 암호화 탐지 라이브러리를 의존성·테스트와 함께 선정한다. 구분할 수 없는 경우를 임의로 `미지원`으로 단정하지 않는다.
- 재리뷰 근거: `SRS.md:115`에서 ZIP/OLE 시그니처, OLE의 `EncryptionInfo`·`EncryptedPackage` 스트림 및 기타 오류를 구분하고 `olefile` 의존성과 암호화/레거시 테스트를 추가했다.

### [Medium] 덮어쓰기 승인 후 실패 시 기존 출력 파일을 보존하는 저장 계약이 없음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/SRS.md:99-101`, `tools/doc_converter/docs/SRS.md:114`, `tools/doc_converter/docs/SRS.md:168-171`
- 관련 기준: PRD 출력 충돌 안전 원칙, AGENTS.md 3.4 신뢰성·데이터 안전·부분 실패·롤백
- 문제: 개별 모드에서 사용자가 덮어쓰기를 승인한 뒤 변환기가 대상 경로에 직접 쓰다가 실패할 경우 기존 파일이 잘리거나 불완전 결과로 대체될 수 있다. 실패한 신규 출력의 삭제 여부도 정의되지 않았다.
- 구현에 미치는 영향: 변환 실패 한 번으로 이전 결과물이 복구 불가능하게 손상될 수 있고 `실패`인데도 부분 파일이 남을 수 있다.
- 근거: 사전 존재 확인과 사용자 확인은 정의됐지만 실제 저장의 임시 파일·검증·교체·정리 단계가 상태 흐름에 없다.
- 권장 방향: 같은 파일시스템의 임시 경로에 완성본을 쓰고 닫기/기본 검증 성공 후 원자적으로 교체하며, 실패 시 임시 파일을 정리하고 기존 대상을 유지하도록 요구한다. 신규 파일도 실패 시 부분 산출물을 남길지 명시한다.
- 재리뷰 근거: `SRS.md:34`, `SRS.md:53`, `SRS.md:122`, `SRS.md:136`, `SRS.md:172-175`, `SRS.md:199-200`에 동일 출력 디렉터리 임시 파일, `os.replace()`, 실패 정리와 기존 출력 보존을 연결했다. `SRS.md:241-243`에서 충돌 경로를 검증한다.

### [Medium] Markdown 입출력 문법·인코딩·표 이스케이프 계약이 불완전함

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/SRS.md:65`, `tools/doc_converter/docs/SRS.md:83`, `tools/doc_converter/docs/SRS.md:123-136`, `tools/doc_converter/docs/SRS.md:200`
- 관련 기준: AGENTS.md 3.4 입력 타입·유효성·출력 계약, PRD의 텍스트 무손실 및 표 행·열 보존
- 문제: `.md`의 문자 인코딩, 허용 Markdown 프로필, 표 셀의 파이프(`|`)·역슬래시·줄바꿈 이스케이프, 지원 밖 인라인 서식의 표시 텍스트 보존 규칙이 없다. 테스트는 “잘못된 인코딩”을 실패로 기대하지만 정상 인코딩을 정의하지 않는다.
- 구현에 미치는 영향: 같은 Markdown이 파서 설정에 따라 표 또는 일반 텍스트가 되고, DOCX/PDF 셀에 `|`가 있으면 생성된 Markdown의 열 수가 바뀔 수 있다. 링크·강조 등 비범위 서식 제거 과정에서 표시 텍스트까지 유실될 수 있다.
- 근거: SRS는 확장자와 경로만 입력 유효성으로 정의하고 표를 “그대로 반영”한다고만 규정한다.
- 권장 방향: UTF-8 등 입력·출력 인코딩, CommonMark+table 같은 문법 프로필, 줄바꿈 정규화, Markdown 특수문자 이스케이프와 비범위 인라인 요소의 표시 텍스트 보존 규칙을 명시하고 경계 테스트를 추가한다.
- 재리뷰 근거: `SRS.md:55-63`, `SRS.md:151`, `SRS.md:232-234`, `SRS.md:257`에서 UTF-8, LF 정규화, CommonMark+table, 표 이스케이프와 표시 텍스트 보존을 정의했다.

### [Medium] DOCX 목록을 스타일명만으로 판정하여 일반적인 번호 목록을 누락할 수 있음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/SRS.md:75-77`
- 관련 기준: PRD의 순서 있음/없음 목록 보존, SRS FR-23
- 문제: Word 목록은 문단 스타일과 별도의 numbering definition으로 표현될 수 있는데 FR-23은 `List Bullet`·`List Number` 스타일명과 들여쓰기만 읽도록 한다. `List Paragraph`나 사용자 스타일에 `w:numPr`가 적용된 목록은 일반 문단으로 오인식될 수 있다.
- 구현에 미치는 영향: Word에서 정상적으로 보이는 번호/글머리 목록이 Markdown 목록으로 변환되지 않아 핵심 구조 보존 요구사항을 위반한다.
- 근거: `python-docx` 공식 문서는 Word 문서가 paragraph style과 numbering definition을 별도 개념으로 가진다고 설명하고, numbering style API는 아직 구현되지 않았다고 명시한다([스타일 개념](https://python-docx.readthedocs.io/en/latest/user/styles-understanding.html), [스타일 API](https://python-docx.readthedocs.io/en/stable/api/style.html)).
- 권장 방향: OOXML `w:numPr`/`numId`/`ilvl`을 읽어 목록 종류와 레벨을 해석하는 규칙을 정의한다. 스타일명 fallback과 사용자 정의 목록의 지원/비지원 경계도 명시한다.
- 재리뷰 근거: `SRS.md:96`, `SRS.md:237`, `SRS.md:256`에서 `numPr`·`numId`·`ilvl`·`numFmt` 우선 판정, 스타일명 fallback, 지원 범위와 테스트를 정의했다.

### [Medium] 테스트 시나리오가 여러 필수 FR과 데이터 안전 경로를 검증하지 않음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/SRS.md:191-207`
- 관련 기준: AGENTS.md 3.4 정상·경계·실패 시나리오, 3.5 요구사항과 테스트 연결
- 문제: 테스트 표에 FR-ID 연결이 없고 이미지 제외(FR-15/21/25/28), 입력 유효성, 출력 쓰기 권한, 빈 폴더, 덮어쓰기 승인 성공/실패, 일반 본문과 블록 순서, Markdown 특수문자, GUI 재사용 가능 상태가 검증되지 않는다.
- 구현에 미치는 영향: 필수 요구사항이 구현되지 않거나 기존 파일이 손상되어도 문서에 정의된 수용 테스트가 통과할 수 있다.
- 근거: 9장은 대표 변환과 상태 일부만 다루며 7장에 명시된 쓰기 권한·빈 폴더 예외조차 대응 테스트가 없다.
- 권장 방향: 각 필수 FR을 하나 이상의 테스트 ID에 연결하는 추적 표를 만들고 정상·경계·실패·데이터 안전 시나리오를 보충한다.
- 재리뷰 근거: `SRS.md:221-249`에 관련 FR 열을 추가하고 일반 본문/순서, 이미지 제외, 인코딩, 이스케이프, 암호화/손상, 원자적 덮어쓰기, 권한, 빈 폴더와 GUI 재사용 시나리오를 보충했다.

### [Low] SRS에서 현재 리뷰 문서로의 역링크가 없음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/SRS.md:8`
- 관련 기준: AGENTS.md 3.3 관련 문서 상호 연결, 3.6 코딩 시작 조건 4
- 문제: SRS의 `related doc`에는 PRD만 있고 현재 SRS 리뷰 문서 경로가 없다.
- 구현에 미치는 영향: 승인 반영 전까지 SRS와 승인 근거의 상호 추적 조건을 충족하지 못한다.
- 근거: 리뷰 문서는 `tools/doc_converter/docs/reviews/DOCUMENT_REVIEW_2026-08-29_SRS.md`에 생성됐다.
- 권장 방향: 재리뷰 요청 시 `reviews/DOCUMENT_REVIEW_2026-08-29_SRS.md`를 `related doc`에 추가한다.
- 재리뷰 근거: `SRS.md:8`에 `reviews/DOCUMENT_REVIEW_2026-08-29_SRS.md`가 추가됐고 실제 파일 경로와 일치한다.

### [Low] “모든 패키지가 순수 Python”이라는 설명이 실제 의존성과 맞지 않음

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/SRS.md:20-21`, `tools/doc_converter/docs/SRS.md:212`, `tools/doc_converter/docs/SRS.md:219`
- 관련 기준: PRD 7장 pip-only 필수 조건, AGENTS.md 3.5 외부 라이브러리 제약 검증
- 문제: 개요는 모든 라이브러리를 순수 Python 패키지로 확정했다고 하지만 `python-docx`는 `lxml`에 의존한다. `lxml`은 네이티브 확장을 포함하므로 “순수 Python”과 “시스템 의존성 없이 wheel로 pip 설치 가능”은 서로 다른 조건이다.
- 구현에 미치는 영향: Windows/Python 조합에 호환 wheel이 없는 경우 소스 빌드 도구가 필요할 수 있는데, 현재 설명은 그 가능성을 검증 대상에서 제외한다.
- 근거: `python-docx` 공식 설치 문서는 `lxml` 의존성을 명시한다([공식 문서](https://github.com/python-openxml/python-docx/blob/master/docs/user/install.rst)). PRD의 실제 필수 조건은 순수 Python이 아니라 별도 시스템 설치 없이 `pip install` 가능한 것이다.
- 권장 방향: “순수 Python” 주장을 제거하고, 지원 Python/Windows 조합에서 바이너리 wheel을 포함해 `pip install`만으로 설치되는지를 패키지 버전 고정 및 설치 테스트로 검증한다고 수정한다.
- 재리뷰 근거: `SRS.md:20-22`, `SRS.md:219`, `SRS.md:226`에서 순수 Python 여부와 wheel 기반 pip 설치를 분리하고 `lxml` 네이티브 확장 및 설치 재검증을 명시했다.

### [High] PDF의 연속 목록 항목이 하나의 목록 항목으로 합쳐짐

- 상태: `Resolved`
- 위치: `tools/doc_converter/docs/SRS.md:76`, `tools/doc_converter/docs/SRS.md:81`
- 관련 기준: PRD 5장 순서 있음/없음 목록 보존, SRS FR-21·FR-26
- 문제: FR-21은 인접 줄의 간격이 1.5배 이하이고 대표 크기가 같으면 같은 블록으로 합친다. FR-26은 그 블록의 첫 줄만 목록 기호로 시작하면 블록 전체를 목록 항목 하나로 만든다. 따라서 동일 글자 크기와 일반 줄 간격을 사용하는 여러 목록 행 사이에 블록 경계가 생기지 않는다.
- 구현에 미치는 영향: PDF의 정상적인 다중 항목 목록이 Markdown에서 하나의 항목과 이어붙인 본문으로 변환되어 핵심 구조 보존 요구사항을 일반 조건에서 위반한다.
- 근거: `• Alpha`, `• Beta`, `• Gamma` 세 줄이 모두 11pt이고 줄 간격이 임계값 이하이면 FR-21에 따라 하나의 블록이 되고, FR-26에 따라 목록 항목 하나로 출력된다.
- 권장 방향: Heading이 아닌 줄이 목록 표식으로 시작하면 이전 블록과 분리하고 새 목록 항목 블록을 시작하도록 한다. 다음 목록 표식 전까지의 표식 없는 연속 줄은 해당 항목의 줄바꿈 본문으로 결합하는 규칙을 정의하고, 순서 있음/없음 다중 항목과 줄바꿈된 항목 테스트를 추가한다.
- 재리뷰 근거: `SRS.md:76`은 새 목록 표식 행마다 간격·크기와 무관하게 새 블록을 시작하도록 하고, `SRS.md:81`은 다음 표식 전까지의 비표식 줄만 해당 항목 본문으로 결합하도록 정의한다. `SRS.md:236-237`에서 다중 항목과 줄바꿈 항목을 각각 검증한다.

## 6. 확인 필요 사항과 가정

| 항목 | 필요한 결정/정보 | 결정 주체 | 구현 전 필수 여부 |
|---|---|---|---|
| 패키지 버전 | Python 3.10에서 검증할 최소/상한 버전과 `requirements.txt` 고정 정책 | SRS 작성자 | 구현 전 필수 |

- SRS 승인에 필요한 미결정 사항 없음.

- 가정: 현재 PRD 작업 트리 변경은 `edit date` 및 SRS 상호 링크 추가뿐이며, 승인된 요구사항 본문에는 의미 변경이 없다(`git diff` 확인).
- 공식 사양 확인 결과: `markdown-it-py` table API 및 `python-docx.iter_inner_content()` 전제는 수정본과 일치한다. `pdfplumber`는 문자·단어·텍스트 줄 추출에 좌표/허용오차 옵션을 제공하므로 SRS에서 선택한 블록화 규칙을 명시해야 한다([pdfplumber 공식 문서](https://github.com/jsvine/pdfplumber/blob/stable/README.md?plain=1)).
- 패키지 설치 검증은 미실행: 리뷰 요청이 문서 검토이므로 로컬 환경에 패키지를 설치하거나 샘플 변환을 수행하지 않았다.
- 잔여 위험: PDF 구조 추론과 OOXML 목록/병합 표는 입력 문서 구조에 따라 오인식할 수 있다. SRS의 대표 fixture 및 허용 손실 기준을 구현 테스트로 고정해야 한다.

## 7. 최종 판정

- 판정: `승인`
- 구현 준비 상태: `승인`
- 근거: 발견 사항 12건(High 4, Medium 6, Low 2)이 모두 해소됐다. 승인된 PRD 요구사항이 FR-1~FR-53과 테스트 시나리오로 추적되며, 변환·상태·오류·데이터 안전·의존성 계약이 구현 가능한 수준으로 일관된다.
- 승인 전 필수 조치: 없음. Claude Code가 승인된 내용으로 SRS frontmatter를 완료 상태로 갱신해야 한다.
- 승인으로 통과하는 구현 범위: SRS에 정의된 doc_converter 4방향 변환 및 공통 GUI·상태·저장 범위.

## 8. Claude Code 인계 사항

- 수정해야 할 문서 항목: 내용 수정 없음. 승인 반영을 위한 frontmatter 상태·버전·실제 `edit date` 갱신만 필요하다.
- 함께 갱신해야 할 관련 문서: 없음. 수정으로 PRD 범위가 바뀌지 않는 한 PRD 재승인은 불필요하다.
- 승인 후 다음 단계: SRS를 `status: completed`, `version: 1.0`으로 전환하고 상호 링크를 확인한다. 구현 범위가 크면 Implementation Plan을 작성해 별도 리뷰를 요청한다.
- 코딩 시작 가능 여부: SRS를 `status: completed`, `version: 1.0`으로 갱신한 뒤 `가능`. Phase 단위로 구현할 경우 Implementation Plan 작성·리뷰·승인이 선행되어야 한다.

## 9. 재리뷰 이력

| 일시 | 대상 버전/커밋 | 확인 내용 | 발견 사항 상태 | 판정 |
|---|---|---|---|---|
| 2026-08-29 09:00 +08:00 | 0.1 / `a1364e2` / blob `e4c8ebe65371` | 최초 리뷰 시작 | 검토 중 | pending |
| 2026-08-29 09:02 +08:00 | 0.1 / `a1364e2` / blob `e4c8ebe65371` | PRD 추적성, 상태·오류·테스트, 공식 패키지 사양 검토 | High 3, Medium 6, Low 1 Open | 변경 요청 |
| 2026-08-29 09:13 +08:00 | 0.2 / `a1364e2` / blob `631718f8028d` | 기존 발견 사항 재검증 및 변환·저장·테스트 회귀 검토 | 기존 9건 Resolved; High 1 지속 Open; 신규 Low 1 Open | 변경 요청 |
| 2026-08-29 09:24 +08:00 | 0.3 / `a1364e2` / blob `4b1b6d0e91ce` | PDF 블록화·의존성 수정 재검증 및 목록 회귀 검토 | 기존 11건 Resolved; 신규 High 1 Open | 변경 요청 |
| 2026-08-29 09:30 +08:00 | 0.4 / `a1364e2` / blob `d2cfb696fd32` | PDF 목록 경계 및 줄바꿈 항목 회귀 검토 | 전체 12건 Resolved | 승인 |
