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

## Phase 0 수동 확인 항목

| 항목 | 확인 방법 | 날짜 | 결과 | 확인자 |
|---|---|---|---|---|
| md→docx 결과 문서의 스타일(제목/목록/표) 시각적 확인 | 제목·중첩 목록·표가 섞인 `.md`를 변환해 Word/LibreOffice로 열어 확인 | | | |
| 개별 모드 GUI 덮어쓰기 확인 대화상자 동작 | 기존 파일이 있는 상태에서 개별 모드로 변환 시도 | | | |
| 폴더 모드 배치 요약 표시 | 여러 파일이 섞인 폴더로 변환 실행 후 요약 문구 확인 | | | |
