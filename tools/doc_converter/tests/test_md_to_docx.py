"""md -> docx 엔진 테스트 (SRS 9장: md→docx 기본 변환, 이미지 제외 확인 등)."""

from pathlib import Path

import pytest
from docx import Document

from core.md_to_docx import convert
from core.models import ResultStatus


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
    output_path = tmp_path / "output.docx"

    outcome = convert(input_path, output_path)
    assert outcome.status is ResultStatus.SUCCESS

    document = Document(str(output_path))
    paragraph_texts = [p.text for p in document.paragraphs]

    assert "제목1" in paragraph_texts
    assert "제목2" in paragraph_texts
    assert "본문 문단입니다." in paragraph_texts
    assert "항목1" in paragraph_texts
    assert "항목2" in paragraph_texts
    assert "첫번째" in paragraph_texts
    assert "두번째" in paragraph_texts

    assert len(document.tables) == 1
    table = document.tables[0]
    assert table.cell(0, 0).text == "a"
    assert table.cell(0, 1).text == "b"
    assert table.cell(1, 0).text == "1"
    assert table.cell(1, 1).text == "2"

    # 문서 순서 보존 확인: 제목1 -> 제목2 -> 본문 -> 목록 순으로 나타나야 한다.
    order = [t for t in paragraph_texts if t]
    assert order.index("제목1") < order.index("제목2") < order.index("본문 문단입니다.") < order.index("항목1")


def test_heading_uses_heading_style(tmp_path: Path) -> None:
    input_path = _write_md(tmp_path, "# 제목\n")
    output_path = tmp_path / "output.docx"
    convert(input_path, output_path)

    document = Document(str(output_path))
    heading_paragraph = next(p for p in document.paragraphs if p.text == "제목")
    assert heading_paragraph.style.name == "Heading 1"


def test_ordered_and_unordered_lists_use_distinct_styles(tmp_path: Path) -> None:
    md_text = "- 비순서\n\n1. 순서\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.docx"
    convert(input_path, output_path)

    document = Document(str(output_path))
    bullet = next(p for p in document.paragraphs if p.text == "비순서")
    number = next(p for p in document.paragraphs if p.text == "순서")
    assert bullet.style.name == "List Bullet"
    assert number.style.name == "List Number"


def test_nested_list_preserved(tmp_path: Path) -> None:
    md_text = "- 상위\n  - 하위1\n  - 하위2\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.docx"
    convert(input_path, output_path)

    document = Document(str(output_path))
    texts = [p.text for p in document.paragraphs]
    assert "상위" in texts
    assert "하위1" in texts
    assert "하위2" in texts


def test_inline_markup_and_link_text_preserved_without_markup(tmp_path: Path) -> None:
    md_text = "**굵게** 그리고 [링크텍스트](https://example.com) 텍스트\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.docx"
    convert(input_path, output_path)

    document = Document(str(output_path))
    full_text = "\n".join(p.text for p in document.paragraphs)

    assert "굵게" in full_text
    assert "링크텍스트" in full_text
    assert "**" not in full_text
    assert "https://example.com" not in full_text


def test_image_is_ignored_but_alt_text_preserved(tmp_path: Path) -> None:
    md_text = "앞 텍스트 ![대체텍스트](image.png) 뒤 텍스트\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.docx"
    convert(input_path, output_path)

    document = Document(str(output_path))
    full_text = "\n".join(p.text for p in document.paragraphs)

    assert "대체텍스트" in full_text
    assert "앞 텍스트" in full_text
    assert "뒤 텍스트" in full_text
    assert "![" not in full_text
    assert "image.png" not in full_text
    assert len(document.inline_shapes) == 0


def test_invalid_utf8_input_raises_unicode_decode_error(tmp_path: Path) -> None:
    input_path = tmp_path / "bad.md"
    input_path.write_bytes(b"\xff\xfe\x00# broken")
    output_path = tmp_path / "output.docx"

    with pytest.raises(UnicodeDecodeError):
        convert(input_path, output_path)


def test_invalid_utf8_input_reported_as_encoding_error_through_pipeline(tmp_path: Path) -> None:
    """FR-12 계약: 파이프라인을 통과하면 실패 사유가 정확히 '인코딩 오류'여야 한다."""
    from core.pipeline import convert_single_file

    input_path = tmp_path / "bad.md"
    input_path.write_bytes(b"\xff\xfe\x00# broken")

    result = convert_single_file(
        input_path, None, ".docx", convert, precheck=None, confirm_overwrite=lambda _p: True
    )
    assert result.status is ResultStatus.FAILURE
    assert result.reason == "인코딩 오류"
    assert not result.output_path.exists()


def test_fenced_code_block_text_is_preserved(tmp_path: Path) -> None:
    """지원 구조는 아니지만 PRD/SRS 비범위에 없으므로 코드 블록 텍스트도 유실되면 안 된다."""
    md_text = "Before\n\n```\nprint(\"lost\")\n```\n\nAfter\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.docx"

    outcome = convert(input_path, output_path)
    assert outcome.status is ResultStatus.SUCCESS

    document = Document(str(output_path))
    full_text = "\n".join(p.text for p in document.paragraphs)
    assert "Before" in full_text
    assert "print" in full_text and "lost" in full_text
    assert "After" in full_text


def test_indented_code_block_text_is_preserved(tmp_path: Path) -> None:
    md_text = "Before\n\n    indented code line\n\nAfter\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.docx"
    convert(input_path, output_path)

    document = Document(str(output_path))
    full_text = "\n".join(p.text for p in document.paragraphs)
    assert "Before" in full_text
    assert "indented code line" in full_text
    assert "After" in full_text


def test_html_block_text_is_preserved(tmp_path: Path) -> None:
    md_text = "Before\n\n<div>visible text</div>\n\nAfter\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.docx"
    convert(input_path, output_path)

    document = Document(str(output_path))
    full_text = "\n".join(p.text for p in document.paragraphs)
    assert "Before" in full_text
    assert "visible text" in full_text
    assert "After" in full_text
    assert "<div>" not in full_text
    assert "</div>" not in full_text


def test_html_inline_tags_are_stripped_but_surrounding_text_kept(tmp_path: Path) -> None:
    md_text = "before <b>bold</b> after\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.docx"
    convert(input_path, output_path)

    document = Document(str(output_path))
    full_text = "\n".join(p.text for p in document.paragraphs)
    assert "before" in full_text
    assert "bold" in full_text
    assert "after" in full_text
    assert "<b>" not in full_text
    assert "</b>" not in full_text


def test_html_comment_is_removed_entirely(tmp_path: Path) -> None:
    md_text = "Before\n\n<!-- secret comment -->\n\nAfter\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.docx"
    convert(input_path, output_path)

    document = Document(str(output_path))
    full_text = "\n".join(p.text for p in document.paragraphs)
    assert "Before" in full_text
    assert "After" in full_text
    assert "secret comment" not in full_text
    assert "<!--" not in full_text


def test_html_comment_containing_angle_bracket_is_removed_entirely(tmp_path: Path) -> None:
    """주석 내부에 '>'가 있어도(예: 코드/비교 연산자 인용) 통째로 제거돼야 한다."""
    md_text = "Before\n\n<!-- retained > suffix -->\n\nAfter\n"
    input_path = _write_md(tmp_path, md_text)
    output_path = tmp_path / "output.docx"
    convert(input_path, output_path)

    document = Document(str(output_path))
    full_text = "\n".join(p.text for p in document.paragraphs)
    assert "Before" in full_text
    assert "After" in full_text
    assert "retained" not in full_text
    assert "suffix" not in full_text
    assert "-->" not in full_text
