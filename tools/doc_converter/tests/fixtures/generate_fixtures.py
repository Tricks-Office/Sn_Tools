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


def main() -> None:
    print(
        "이 파일은 재사용 가능한 fixture 생성 헬퍼 모음입니다. "
        "각 tests/test_*.py가 필요할 때 임포트해서 사용합니다."
    )


if __name__ == "__main__":
    main()
