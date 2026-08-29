"""md → PDF 변환 엔진 (SRS 3.4절, FR-30~FR-35).

Phase 0의 공통 Markdown 파싱 모듈(FR-12~14, FR-16)을 재사용해 얻은 Block
목록을 `reportlab`으로 렌더링한다. 제목 레벨별 크기 차등, 목록(중첩·순서
있음/없음), 표, 본문 문단을 문서 순서대로 매핑하고 이미지는 렌더링하지
않는다(대체 텍스트만 FR-16에 따라 공통 모듈에서 이미 문단 텍스트에 반영됨).
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict
from xml.sax.saxutils import escape as _xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .markdown_common import (
    HeadingBlock,
    ListItemBlock,
    ParagraphBlock,
    TableBlock,
    load_markdown_text,
    parse_blocks,
)
from .models import EngineOutcome, ResultStatus

FONT_NAME = "MalgunGothic"
_FONT_PATH = Path(r"C:\Windows\Fonts\malgun.ttf")
_font_registered = False

_HEADING_SIZES = {1: 24, 2: 20, 3: 16, 4: 14, 5: 12, 6: 11}
_BODY_SIZE = 11
# 맑은 고딕에 글리프가 없는 기호(예: U+25E6 ◦)는 화면에 아무것도 그려지지 않고
# 사라지므로, 모든 깊이에서 폰트에 확실히 존재하는 문자만 사용한다(시각 확인으로
# 발견, manual_test_checklist.md 참고).
_BULLET_MARKERS = ["•", "-"]


def _ensure_font_registered() -> None:
    global _font_registered
    if not _font_registered:
        pdfmetrics.registerFont(TTFont(FONT_NAME, str(_FONT_PATH)))
        _font_registered = True


def _escape(text: str) -> str:
    """reportlab의 Paragraph는 텍스트를 mini-XML로 해석하므로 `<`/`>`/`&`를
    이스케이프해 원문 특수문자가 마크업으로 오인되지 않게 한다."""
    return _xml_escape(text)


def convert(input_path: Path, output_path: Path) -> EngineOutcome:
    _ensure_font_registered()

    markdown_text = load_markdown_text(input_path)
    blocks = parse_blocks(markdown_text)

    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )
    story = []
    list_counters: Dict[int, int] = {}

    for block in blocks:
        if isinstance(block, HeadingBlock):
            level = min(max(block.level, 1), 6)
            size = _HEADING_SIZES[level]
            style = ParagraphStyle(
                f"Heading{level}",
                fontName=FONT_NAME,
                fontSize=size,
                leading=size * 1.3,
                spaceBefore=12 if level <= 2 else 8,
                spaceAfter=8,
                wordWrap="CJK",
            )
            story.append(Paragraph(_escape(block.text), style))
        elif isinstance(block, ListItemBlock):
            depth = block.depth
            for stale_depth in [d for d in list_counters if d > depth]:
                del list_counters[stale_depth]

            if block.ordered:
                number = list_counters.get(depth, 1)
                marker = f"{number}."
                list_counters[depth] = number + 1
            else:
                list_counters.pop(depth, None)
                marker = _BULLET_MARKERS[depth % len(_BULLET_MARKERS)]

            indent = 0.5 * cm + depth * 0.7 * cm
            style = ParagraphStyle(
                f"List{depth}",
                fontName=FONT_NAME,
                fontSize=_BODY_SIZE,
                leftIndent=indent,
                leading=_BODY_SIZE * 1.3,
                spaceAfter=4,
                wordWrap="CJK",
            )
            story.append(Paragraph(f"{marker} {_escape(block.text)}", style))
        elif isinstance(block, TableBlock):
            if block.rows:
                # `Table`에 일반 문자열을 그대로 전달하면 ReportLab이 이를 마크업으로
                # 해석하지 않고 문자 그대로 그리므로, `_escape()`한 문자열을 넣으면
                # "&amp;" 같은 엔터티가 원문 대신 출력된다(FR-34 위반). 셀마다
                # `Paragraph`로 감싸야 mini-XML 이스케이프가 올바르게 해석되고,
                # 긴 텍스트의 줄바꿈도 함께 지원된다.
                cell_style = ParagraphStyle(
                    "TableCell", fontName=FONT_NAME, fontSize=_BODY_SIZE, leading=_BODY_SIZE * 1.2
                )
                data = [
                    [Paragraph(_escape(cell), cell_style) for cell in row] for row in block.rows
                ]
                table = Table(data)
                table.setStyle(
                    TableStyle(
                        [
                            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ]
                    )
                )
                story.append(table)
                story.append(Spacer(1, 8))
        else:  # ParagraphBlock
            assert isinstance(block, ParagraphBlock)
            style = ParagraphStyle(
                "Body",
                fontName=FONT_NAME,
                fontSize=_BODY_SIZE,
                leading=_BODY_SIZE * 1.4,
                spaceAfter=8,
                wordWrap="CJK",
            )
            story.append(Paragraph(_escape(block.text), style))

    document.build(story)
    return EngineOutcome(status=ResultStatus.SUCCESS)
