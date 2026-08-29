# doc_converter

PDF/DOCX/Markdown 파일을 GUI에서 상호 변환하는 도구. 제목·목록·표 서식을 최대한
보존하고 이미지는 제외한다. 개별 파일 또는 폴더 단위로 일괄 처리할 수 있다.

**현재 구현 범위(Phase 0)**: md → docx 방향만 동작한다. PDF → md, md → PDF,
docx → md는 GUI에 탭은 있으나 "구현 예정" 상태이며 다음 Phase에서 순차적으로
활성화된다(자세한 일정은 [Implementation Plan](docs/IMPLEMENTATION_PLAN.md) 참고).

## 실행

```
pip install -r requirements.txt
python doc_converter.py
```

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
