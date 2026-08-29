"""md → docx 변환 엔진 (SRS 3.6절, FR-42~FR-44).

`python-docx`로 Heading 1~6 / List Bullet / List Number / 표 / 본문 문단을
문서 순서대로 매핑하고, 기본 폰트를 맑은 고딕(+ 동아시아 폰트 속성)으로 설정한다
(`tools/md_to_docx`와 동일 방식).
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from .markdown_common import (
    HeadingBlock,
    ListItemBlock,
    ParagraphBlock,
    TableBlock,
    load_markdown_text,
    parse_blocks,
)
from .models import EngineOutcome, ResultStatus

FONT_NAME = "맑은 고딕"


def _apply_korean_font(run, size: float | None = None) -> None:
    run.font.name = FONT_NAME
    rpr = run._element.get_or_add_rPr()  # noqa: SLF001 - python-docx 내부 API, md_to_docx와 동일 방식
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), FONT_NAME)
    if size is not None:
        run.font.size = Pt(size)


def _set_default_font(document: Document) -> None:
    style = document.styles["Normal"]
    style.font.name = FONT_NAME
    style.font.size = Pt(11)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), FONT_NAME)


def convert(input_path: Path, output_path: Path) -> EngineOutcome:
    markdown_text = load_markdown_text(input_path)
    blocks = parse_blocks(markdown_text)

    document = Document()
    _set_default_font(document)

    for block in blocks:
        if isinstance(block, HeadingBlock):
            level = min(max(block.level, 1), 9)
            heading = document.add_heading(level=level)
            run = heading.add_run(block.text)
            _apply_korean_font(run)
        elif isinstance(block, ListItemBlock):
            style_name = "List Number" if block.ordered else "List Bullet"
            paragraph = document.add_paragraph(style=style_name)
            paragraph.paragraph_format.left_indent = Cm(0.5 * block.depth)
            run = paragraph.add_run(block.text)
            _apply_korean_font(run)
        elif isinstance(block, TableBlock):
            if block.rows:
                n_cols = max(len(row) for row in block.rows)
                table = document.add_table(rows=len(block.rows), cols=n_cols)
                table.style = "Table Grid"
                for r_idx, row in enumerate(block.rows):
                    for c_idx in range(n_cols):
                        text = row[c_idx] if c_idx < len(row) else ""
                        cell = table.cell(r_idx, c_idx)
                        run = cell.paragraphs[0].add_run(text)
                        _apply_korean_font(run)
        else:  # ParagraphBlock
            assert isinstance(block, ParagraphBlock)
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.space_after = Pt(8)
            run = paragraph.add_run(block.text)
            _apply_korean_font(run)

    document.save(str(output_path))
    return EngineOutcome(status=ResultStatus.SUCCESS)
