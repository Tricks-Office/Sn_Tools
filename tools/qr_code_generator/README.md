# qr_code_generator

텍스트/URL 등을 입력받아 QR 코드 이미지를 생성하고, 미리보기로 확인한 뒤에만
PNG 파일로 저장하는 tkinter GUI 도구.

## 실행

```
pip install -r requirements.txt
python qr_code_generator.py
```

## 사용법

1. 입력창에 QR 코드로 만들 값을 입력하고, 필요하면 오류 정정 레벨(L/M/Q/H, 기본 M)을 선택한다.
2. "생성" 버튼으로 미리보기를 만든다.
3. 입력값이나 레벨을 바꾸면 저장 버튼이 비활성화된다 — "생성"을 다시 눌러야 저장할 수 있다.
4. 마음에 들면 "저장" 버튼으로 저장 위치를 지정해 PNG로 저장한다.

## 문서

- [PRD](docs/PRD.md)
