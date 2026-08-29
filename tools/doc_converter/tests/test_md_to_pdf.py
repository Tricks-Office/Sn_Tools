"""md -> PDF 엔진 테스트 (SRS 9장: md→PDF 기본 변환, 잘못된 인코딩, 이미지 제외 확인).

생성된 PDF를 `pdfplumber`(테스트 전용 의존성, requirements-dev.txt)로 다시 읽어
구조를 검증한다. 시각적 레이아웃(폰트 렌더링 등)은 `manual_test_checklist.md`에
별도로 기록한다.
"""

from pathlib import Path

import pdfplumber
import pytest

from core.md_to_pdf import convert
from core.models import ResultStatus
from core.pipeline import convert_single_file


def _write_md(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "input.md"
    path.write_text(text, encoding="utf-8")
    return path


def test_basic_structure_preserved_in_order(tmp_path: Path) -> None:
    md_text = (
        "# 제목1\n\n"
        "## 제목2\n\n"
        "본문 문단입니다.\n\n"
        "- 항목1\n"
        "- 항목2\n\n"
        "1. 첫번째\n"
        "2. 두번째\n\n"
        "| a | b |\n"
        "| --- | --- |\n"
        "| 1 | 2 |\n"
    )
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.pdf"

    outcome = convert(input_path, output_path)
    assert outcome.status is ResultStatus.SUCCESS
    assert output_path.exists()

    with pdfplumber.open(str(output_path)) as pdf:
        assert len(pdf.pages) == 1
        page = pdf.pages[0]
        full_text = page.extract_text() or ""

        assert "제목1" in full_text
        assert "제목2" in full_text
        assert "본문 문단입니다." in full_text
        assert "항목1" in full_text
        assert "항목2" in full_text
        assert "첫번째" in full_text
        assert "두번째" in full_text

        # 문서 순서 보존 확인
        assert full_text.index("제목1") < full_text.index("제목2") < full_text.index(
            "본문 문단입니다."
        ) < full_text.index("항목1")

        tables = page.extract_tables()
        assert len(tables) == 1
        table = tables[0]
        assert table[0] == ["a", "b"]
        assert table[1] == ["1", "2"]


def test_table_cell_special_characters_are_rendered_literally(tmp_path: Path) -> None:
    """FR-34: 표 셀 텍스트는 그대로 반영돼야 한다. `Table`에 이미 이스케이프된 문자열을
    직접 넘기면 ReportLab이 마크업으로 해석하지 않아 "&amp;" 같은 엔터티 문자열이
    그대로 출력되는 결함이 있었다(코드 리뷰 발견 사항)."""
    md_text = "| a | b |\n| --- | --- |\n| A & B | 5 > 3 |\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.pdf"
    convert(input_path, output_path)

    with pdfplumber.open(str(output_path)) as pdf:
        table = pdf.pages[0].extract_tables()[0]

    assert table[1][0] == "A & B"
    assert table[1][1] == "5 > 3"
    assert "&amp;" not in table[1][0]
    assert "&gt;" not in table[1][1]


def test_nested_and_ordered_lists_have_distinct_markers(tmp_path: Path) -> None:
    md_text = "- 상위\n  - 하위1\n  - 하위2\n\n1. 순서1\n2. 순서2\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.pdf"
    convert(input_path, output_path)

    with pdfplumber.open(str(output_path)) as pdf:
        full_text = pdf.pages[0].extract_text() or ""

    assert "상위" in full_text
    assert "하위1" in full_text
    assert "하위2" in full_text
    assert "1." in full_text and "순서1" in full_text
    assert "2." in full_text and "순서2" in full_text


def test_inline_markup_and_link_text_preserved_without_markup(tmp_path: Path) -> None:
    md_text = "**굵게** 그리고 [링크텍스트](https://example.com) 텍스트\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.pdf"
    convert(input_path, output_path)

    with pdfplumber.open(str(output_path)) as pdf:
        full_text = pdf.pages[0].extract_text() or ""

    assert "굵게" in full_text
    assert "링크텍스트" in full_text
    assert "**" not in full_text
    assert "https://example.com" not in full_text


def test_image_alt_text_preserved_and_no_image_rendered(tmp_path: Path) -> None:
    md_text = "앞 텍스트 ![대체텍스트](image.png) 뒤 텍스트\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.pdf"
    convert(input_path, output_path)

    with pdfplumber.open(str(output_path)) as pdf:
        page = pdf.pages[0]
        full_text = page.extract_text() or ""
        assert "대체텍스트" in full_text
        assert "앞 텍스트" in full_text
        assert "뒤 텍스트" in full_text
        assert "![" not in full_text
        assert "image.png" not in full_text
        assert page.images == []


def test_invalid_utf8_input_raises_unicode_decode_error(tmp_path: Path) -> None:
    input_path = tmp_path / "bad.md"
    input_path.write_bytes(b"\xff\xfe\x00# broken")
    output_path = tmp_path / "output.pdf"

    with pytest.raises(UnicodeDecodeError):
        convert(input_path, output_path)


def test_invalid_utf8_input_reported_as_encoding_error_through_pipeline(tmp_path: Path) -> None:
    input_path = tmp_path / "bad.md"
    input_path.write_bytes(b"\xff\xfe\x00# broken")

    result = convert_single_file(
        input_path, None, ".pdf", convert, precheck=None, confirm_overwrite=lambda _p: True
    )
    assert result.status is ResultStatus.FAILURE
    assert result.reason == "인코딩 오류"
    assert not result.output_path.exists()
