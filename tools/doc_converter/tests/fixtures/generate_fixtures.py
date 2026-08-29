"""테스트용 바이너리 fixture(.docx/.pdf) 생성 헬퍼.

바이너리 fixture는 손으로 편집하지 않고 이 모듈의 함수로 재현 가능하게
생성한다(Implementation Plan Phase 0 범위). python-docx는 하이퍼링크 삽입,
이미지 대체 텍스트 설정, 커스텀 번호 목록(numPr) 삽입에 대한 고수준 API를
제공하지 않으므로, 이 파일에서만 제한적으로 저수준 OOXML을 직접 다룬다
(SRS 확인 사항, Implementation Plan Phase 2 범위).
"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Optional

from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

FIXTURES_DIR = Path(__file__).resolve().parent

# 1x1 픽셀 PNG (테스트에서 실제 이미지 내용은 중요하지 않음, 유효한 PNG여야
# python-docx의 이미지 파서가 오류 없이 처리한다).
_PNG_1X1_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


def add_hyperlink(paragraph: Paragraph, url: str, text: str):
    """문단에 외부 링크 하이퍼링크를 추가한다. python-docx에는 쓰기용 고수준
    API가 없어(읽기용 `Hyperlink` 클래스만 제공) 관계(relationship)를 등록하고
    `w:hyperlink` 요소를 직접 만든다."""
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    run.text = text
    hyperlink.append(run)
    paragraph._p.append(hyperlink)
    return hyperlink


def add_image_with_alt_text(paragraph: Paragraph, alt_text: str, width=None) -> None:
    """문단에 작은 이미지를 삽입하고 대체 텍스트(`wp:docPr`의 `descr`)를 설정한다.
    python-docx의 `add_picture()`는 대체 텍스트 인자를 받지 않으므로 삽입 후
    XML에서 직접 `descr` 속성을 채운다."""
    import io

    png_bytes = base64.b64decode(_PNG_1X1_BASE64)
    run = paragraph.add_run()
    run.add_picture(io.BytesIO(png_bytes), width=width)
    for doc_pr in run._element.findall(".//" + qn("wp:docPr")):
        doc_pr.set("descr", alt_text)


def add_custom_numbered_paragraph(
    document: Document,
    text: str,
    num_fmt: str,
    ilvl: int = 0,
    style_name: Optional[str] = "List Paragraph",
) -> Paragraph:
    """스타일명이 아닌 실제 `w:numPr`/`numFmt`로 목록임을 나타내는 문단을
    추가한다(FR-38 numPr 우선 판정 경로 테스트용). python-docx에는 커스텀
    번호 정의를 추가하는 고수준 API가 없어(SRS 확인 사항) numbering 파트
    XML에 `abstractNum`/`num`을 직접 추가한다."""
    numbering_part = document.part.numbering_part
    numbering_element = numbering_part.element

    existing_abstract_ids = [
        int(el.get(qn("w:abstractNumId")))
        for el in numbering_element.findall(qn("w:abstractNum"))
    ]
    existing_num_ids = [
        int(el.get(qn("w:numId"))) for el in numbering_element.findall(qn("w:num"))
    ]
    new_abstract_id = max(existing_abstract_ids, default=-1) + 1
    new_num_id = max(existing_num_ids, default=0) + 1

    abstract_num = OxmlElement("w:abstractNum")
    abstract_num.set(qn("w:abstractNumId"), str(new_abstract_id))
    lvl = OxmlElement("w:lvl")
    lvl.set(qn("w:ilvl"), str(ilvl))
    num_fmt_el = OxmlElement("w:numFmt")
    num_fmt_el.set(qn("w:val"), num_fmt)
    lvl.append(num_fmt_el)
    abstract_num.append(lvl)
    numbering_element.append(abstract_num)

    num_el = OxmlElement("w:num")
    num_el.set(qn("w:numId"), str(new_num_id))
    abstract_num_id_ref = OxmlElement("w:abstractNumId")
    abstract_num_id_ref.set(qn("w:val"), str(new_abstract_id))
    num_el.append(abstract_num_id_ref)
    numbering_element.append(num_el)

    paragraph = document.add_paragraph(text, style=style_name)
    p_pr = paragraph._p.get_or_add_pPr()
    num_pr = OxmlElement("w:numPr")
    ilvl_el = OxmlElement("w:ilvl")
    ilvl_el.set(qn("w:val"), str(ilvl))
    num_id_el = OxmlElement("w:numId")
    num_id_el.set(qn("w:val"), str(new_num_id))
    num_pr.append(ilvl_el)
    num_pr.append(num_id_el)
    p_pr.append(num_pr)
    return paragraph


# ---------------------------------------------------------------------------
# PDF fixture 생성 (Implementation Plan Phase 3). 저수준 reportlab canvas API로
# 줄 위치·글자 크기를 직접 제어해 SRS 9장의 PDF→md 시나리오(문단 분리, 다중
# 목록 항목 등)를 정밀하게 재현한다.
# ---------------------------------------------------------------------------

_PDF_FONT_NAME = "MalgunGothic"
_PDF_FONT_PATH = Path(r"C:\Windows\Fonts\malgun.ttf")
_pdf_font_registered = False


def _ensure_pdf_font_registered() -> None:
    global _pdf_font_registered
    if not _pdf_font_registered:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont

        pdfmetrics.registerFont(TTFont(_PDF_FONT_NAME, str(_PDF_FONT_PATH)))
        _pdf_font_registered = True


def build_pdf_from_lines(path: Path, lines, line_gap_factor: float = 1.3) -> None:
    """줄 목록으로 단일 페이지 PDF를 만든다(문자/줄/블록 그룹화 테스트용).

    `lines`는 `{"text": str, "size": float, "extra_gap": float(기본 0)}` 형태의
    dict 목록이다. 각 줄은 이전 줄 기준선에서 `size * line_gap_factor + extra_gap`
    만큼 아래로 이동한 위치에 그려진다. `extra_gap`으로 의도적으로 큰 간격(문단
    분리 조건인 대표 크기의 1.5배 초과)을 만들 수 있다.
    """
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    _ensure_pdf_font_registered()
    c = canvas.Canvas(str(path), pagesize=A4)
    _, height = A4
    y = height - 72
    for index, item in enumerate(lines):
        text = item["text"]
        size = item["size"]
        extra_gap = item.get("extra_gap", 0)
        if index > 0:
            y -= size * line_gap_factor + extra_gap
        c.setFont(_PDF_FONT_NAME, size)
        c.drawString(72, y, text)
    c.save()


def build_pdf_with_table(
    path: Path,
    rows,
    before_text: Optional[str] = None,
    after_text: Optional[str] = None,
    body_size: float = 11,
) -> None:
    """본문 문단 사이에 표가 있는 PDF를 만든다(FR-18/FR-23 표-본문 순서·중복
    제거 테스트, FR-15 이스케이프 테스트용). 표 셀은 일반 문자열로 전달해
    `|`·`\\` 같은 문자가 원문 그대로 렌더링되게 한다."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    _ensure_pdf_font_registered()
    document = SimpleDocTemplate(
        str(path), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm
    )
    style = ParagraphStyle("Body", fontName=_PDF_FONT_NAME, fontSize=body_size, leading=body_size * 1.4)
    story = []
    if before_text:
        story.append(Paragraph(before_text, style))
        story.append(Spacer(1, 12))
    data = [[str(cell) for cell in row] for row in rows]
    table = Table(data)
    table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("FONTNAME", (0, 0), (-1, -1), _PDF_FONT_NAME),
                ("FONTSIZE", (0, 0), (-1, -1), body_size),
            ]
        )
    )
    story.append(table)
    if after_text:
        story.append(Spacer(1, 12))
        story.append(Paragraph(after_text, style))
    document.build(story)


def build_pdf_with_mixed_size_line(
    path: Path, before: str, emphasized: str, after: str, base_size: float = 11, big_size: float = 16
) -> None:
    """한 줄 안에 크기가 다른 텍스트가 섞인 PDF를 만든다(FR-20 대표 크기 테스트용).
    같은 세로 기준선(baseline)에 이어서 그려 시각적으로 한 줄처럼 보이게 한다."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    _ensure_pdf_font_registered()
    c = canvas.Canvas(str(path), pagesize=A4)
    _, height = A4
    y = height - 72
    x = 72
    c.setFont(_PDF_FONT_NAME, base_size)
    c.drawString(x, y, before)
    x += c.stringWidth(before, _PDF_FONT_NAME, base_size)
    c.setFont(_PDF_FONT_NAME, big_size)
    c.drawString(x, y, emphasized)
    x += c.stringWidth(emphasized, _PDF_FONT_NAME, big_size)
    c.setFont(_PDF_FONT_NAME, base_size)
    c.drawString(x, y, after)
    c.save()


def build_pdf_with_image_between_text(path: Path, before_text: str, after_text: str, size: float = 11) -> None:
    """본문 중간에 이미지가 삽입된 PDF를 만든다(FR-28 이미지 미추출 테스트용)."""
    import io

    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    _ensure_pdf_font_registered()
    png_bytes = base64.b64decode(_PNG_1X1_BASE64)
    image = ImageReader(io.BytesIO(png_bytes))

    c = canvas.Canvas(str(path), pagesize=A4)
    _, height = A4
    y = height - 72
    c.setFont(_PDF_FONT_NAME, size)
    c.drawString(72, y, before_text)
    y -= 60
    c.drawImage(image, 72, y, width=40, height=40, mask="auto")
    y -= 40
    c.setFont(_PDF_FONT_NAME, size)
    c.drawString(72, y, after_text)
    c.save()


def build_pdf_with_no_text_layer(path: Path) -> None:
    """텍스트 레이어가 없는(스캔 이미지 기반으로 추정되는) PDF를 만든다(FR-46
    테스트용). 문자를 그리지 않고 이미지/도형만 그린다."""
    import io

    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    png_bytes = base64.b64decode(_PNG_1X1_BASE64)
    image = ImageReader(io.BytesIO(png_bytes))

    c = canvas.Canvas(str(path), pagesize=A4)
    _, height = A4
    c.drawImage(image, 72, height - 200, width=400, height=150, mask="auto")
    c.save()


def main() -> None:
    print(
        "이 파일은 재사용 가능한 fixture 생성 헬퍼 모음입니다. "
        "각 tests/test_*.py가 필요할 때 임포트해서 사용합니다."
    )


if __name__ == "__main__":
    main()
