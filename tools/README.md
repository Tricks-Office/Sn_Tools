# tools/

이 폴더는 개별 Tool들의 실제 위치입니다. 새 Tool은 아래 구조로 추가합니다.

```
tools/<tool_name>/
├── docs/
│   ├── PRD.md
│   ├── SRS.md                   # 복잡한 자동화만 작성
│   └── IMPLEMENTATION_PLAN.md   # 필요한 경우만 작성
├── src/ (또는 단일 .py 스크립트)
├── .env.example
├── requirements.txt
└── README.md
```

문서 템플릿은 [../docs/templates/](../docs/templates/)에 있습니다.
전체 Tool 목록은 저장소 루트의 `TOOLS.md`에서 관리합니다.
