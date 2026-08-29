"""테스트용 바이너리 fixture(.docx/.pdf) 생성 스크립트.

바이너리 fixture는 손으로 편집하지 않고 이 스크립트로 재생성한다
(Implementation Plan Phase 0 범위). Phase 0은 텍스트 기반 .md 입력만
다루므로 아직 생성할 바이너리 fixture가 없다. Phase 2(docx→md)에서
python-docx로 만든 .docx fixture를, Phase 3(PDF→md)에서 reportlab으로
만든 .pdf fixture(및 raw PDF로 직접 작성하는 tagged PDF fixture)를 이
파일에 추가한다.
"""

from __future__ import annotations

from pathlib import Path

FIXTURES_DIR = Path(__file__).resolve().parent


def main() -> None:
    print("생성할 바이너리 fixture가 아직 없습니다 (Phase 0).")


if __name__ == "__main__":
    main()
