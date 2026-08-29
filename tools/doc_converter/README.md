# doc_converter

PDF/DOCX/Markdown 파일을 GUI에서 상호 변환하는 도구. 제목·목록·표 서식을 최대한
보존하고 이미지는 제외한다. 개별 파일 또는 폴더 단위로 일괄 처리할 수 있다.

**현재 구현 범위(Phase 0~1)**: md → docx, md → PDF 방향이 동작한다. PDF → md,
docx → md는 GUI에 탭은 있으나 "구현 예정" 상태이며 다음 Phase에서 순차적으로
활성화된다(자세한 일정은 [Implementation Plan](docs/IMPLEMENTATION_PLAN.md) 참고).

## 실행

```
pip install -r requirements.txt
python doc_converter.py
```

### md → docx 사용법

1. "md → docx" 탭에서 처리 모드를 고른다.
   - **개별 파일**: `.md` 파일 하나를 선택한다.
   - **폴더**: 폴더를 선택하면 그 폴더 최상위(하위 폴더 제외)의 `.md` 파일을 모두 처리한다.
2. 출력 경로는 선택 사항이다. 비워두면 입력 파일과 같은 폴더에 저장되고, 지정하면
   그 폴더 바로 아래에 `입력파일명.docx`로 저장된다(하위 폴더 구조는 만들지 않음).
3. "변환 실행"을 누르면 로그에 파일별 결과 상태(성공/경고/실패/건너뜀/미지원)와
   사유가 표시되고, 폴더 모드에서는 종료 시 상태별 파일 수 요약이 함께 표시된다.
4. 출력 경로에 이미 같은 이름의 파일이 있으면 **기본적으로 덮어쓰지 않는다**.
   개별 모드에서는 덮어쓸지 확인하는 대화상자가 뜨고, 폴더 모드에서는 사용자
   확인 없이 자동으로 건너뛴다.
5. 원본 입력 파일은 어떤 경우에도 수정·삭제하지 않는다. 신규 Tool이므로
   기존 데이터·설정에 대한 마이그레이션은 해당 없음.

### md → PDF 사용법

md → docx와 처리 모드·출력 경로·충돌 정책이 동일하며, 대상 확장자와 결과
파일 형식만 다르다.

1. "md → PDF" 탭에서 개별 파일(`.md`) 또는 폴더를 선택한다.
2. 출력 경로 규칙과 덮어쓰기 확인/건너뜀 동작은 md → docx와 동일하다.
3. 제목(H1~H6, 레벨별 크기 차등)·중첩 글머리/순서 목록·표·본문 문단이
   A4 페이지에 맑은 고딕 폰트로 렌더링된다. 이미지는 렌더링하지 않고
   대체 텍스트(alt text)만 남긴다.

## 테스트

```
pip install -r requirements.txt -r requirements-dev.txt
pytest tools/doc_converter/tests -v
```

GUI/시각 확인처럼 자동화하기 어려운 항목은 [manual_test_checklist.md](docs/manual_test_checklist.md)에 기록한다.

## 문서

- [PRD](docs/PRD.md)
- [SRS](docs/SRS.md)
- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md)
