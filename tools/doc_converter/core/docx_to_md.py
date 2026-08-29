"""docx → md 변환 엔진 (SRS 3.5절, FR-15, FR-16, FR-36~FR-41, FR-47, FR-51~FR-53).

`Document.iter_inner_content()`(공식 API)로 문단·표를 문서 순서대로 순회하고,
제목 스타일/목록(numPr 우선, 스타일명 폴백)/표/본문 문단을 Markdown으로 직렬화한다.
문단 텍스트는 `paragraph.iter_inner_content()`로 Run/Hyperlink를 순서대로 얻어
하이퍼링크는 표시 텍스트만(URL 제거), 이미지는 `wp:docPr`의 `descr`(대체 텍스트)만
남긴다(FR-16). DOCX 암호화·손상 판정(FR-47)은 `precheck()`가 담당한다.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

import olefile
from docx import Document
from docx.oxml.ns import qn
from docx.table import Table as DocxTable
from docx.text.hyperlink import Hyperlink
from docx.text.paragraph import Paragraph as DocxParagraph

from .markdown_common import escape_table_cell, render_table_lines
from .models import EngineOutcome, ResultStatus

_ZIP_SIGNATURE = b"PK\x03\x04"
_OLE_SIGNATURE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_HEADING_STYLE_PREFIX = "Heading "
_ORDERED_NUM_FMTS = {"decimal", "lowerRoman", "upperRoman", "lowerLetter", "upperLetter"}
_UNSUPPORTED_REASON = "비밀번호로 보호된 DOCX"
_INVALID_FORMAT_REASON = "유효한 DOCX(OOXML) 형식이 아님(레거시 형식이거나 손상됨)"
_CORRUPTED_REASON = "손상되었거나 유효하지 않은 DOCX 파일"


def precheck(input_path: Path) -> Optional[Tuple[ResultStatus, str]]:
    """FR-47: 파일 시그니처와 OLE 스트림으로 암호화·손상 여부를 판정한다.

    반환값이 None이면 변환을 시도해도 된다는 뜻이다.
    """
    with open(input_path, "rb") as f:
        header = f.read(8)

    if header.startswith(_ZIP_SIGNATURE):
        # ZIP 시그니처만으로는 유효한 OOXML(.docx)인지 보장할 수 없다. 실제로
        # 열어 보고 실패하면 이 자리에서 고정 사유로 확정한다 — 그래야 이후
        # convert()에서 예외가 나 파이프라인의 일반 예외 문자열(타입명 접두사
        # 포함)로 기록되는 대신, FR-47이 요구하는 정확한 문구가 남는다.
        try:
            Document(str(input_path))
        except Exception:
            return (ResultStatus.FAILURE, _CORRUPTED_REASON)
        return None

    if header.startswith(_OLE_SIGNATURE):
        try:
            ole = olefile.OleFileIO(str(input_path))
        except Exception:
            return (ResultStatus.FAILURE, _CORRUPTED_REASON)
        try:
            stream_names = {"/".join(entry) for entry in ole.listdir()}
        finally:
            ole.close()
        has_encryption_info = any(
            name == "EncryptionInfo" or name.endswith("/EncryptionInfo") for name in stream_names
        )
        has_encrypted_package = any(
            name == "EncryptedPackage" or name.endswith("/EncryptedPackage") for name in stream_names
        )
        if has_encryption_info and has_encrypted_package:
            return (ResultStatus.UNSUPPORTED, _UNSUPPORTED_REASON)
        return (ResultStatus.FAILURE, _INVALID_FORMAT_REASON)

    return (ResultStatus.FAILURE, _CORRUPTED_REASON)


def _extract_paragraph_text(paragraph: DocxParagraph) -> str:
    """FR-16: 하이퍼링크는 표시 텍스트만(URL 제거), 이미지는 대체 텍스트만 남긴다."""
    parts: List[str] = []
    for item in paragraph.iter_inner_content():
        if isinstance(item, Hyperlink):
            parts.append(item.text)
        else:  # Run
            parts.append(item.text)
            for doc_pr in item._element.findall(".//" + qn("wp:docPr")):
                alt = doc_pr.get("descr")
                if alt:
                    parts.append(alt)
    return "".join(parts)


def _heading_level(paragraph: DocxParagraph) -> Optional[int]:
    style_name = paragraph.style.name if paragraph.style is not None else ""
    if style_name and style_name.startswith(_HEADING_STYLE_PREFIX):
        suffix = style_name[len(_HEADING_STYLE_PREFIX):].strip()
        if suffix.isdigit():
            level = int(suffix)
            if 1 <= level <= 6:
                return level
    return None


def _numpr_element(paragraph: DocxParagraph):
    p_pr = paragraph._p.find(qn("w:pPr"))
    if p_pr is None:
        return None
    return p_pr.find(qn("w:numPr"))


def _resolve_num_fmt(document: Document, num_id: str, ilvl: str) -> Optional[str]:
    try:
        numbering_element = document.part.numbering_part.element
    except Exception:
        return None

    for num_el in numbering_element.findall(qn("w:num")):
        if num_el.get(qn("w:numId")) != num_id:
            continue
        abstract_ref = num_el.find(qn("w:abstractNumId"))
        if abstract_ref is None:
            return None
        abstract_num_id = abstract_ref.get(qn("w:val"))
        for abstract_el in numbering_element.findall(qn("w:abstractNum")):
            if abstract_el.get(qn("w:abstractNumId")) != abstract_num_id:
                continue
            for lvl_el in abstract_el.findall(qn("w:lvl")):
                if lvl_el.get(qn("w:ilvl")) == ilvl:
                    fmt_el = lvl_el.find(qn("w:numFmt"))
                    return fmt_el.get(qn("w:val")) if fmt_el is not None else None
        return None
    return None


def _list_info(document: Document, paragraph: DocxParagraph) -> Optional[Tuple[bool, int]]:
    """FR-38: (순서 있음 여부, 중첩 깊이)를 반환하거나, 목록이 아니면 None을 반환한다."""
    numpr = _numpr_element(paragraph)
    if numpr is not None:
        num_id_el = numpr.find(qn("w:numId"))
        ilvl_el = numpr.find(qn("w:ilvl"))
        num_id = num_id_el.get(qn("w:val")) if num_id_el is not None else None
        ilvl = ilvl_el.get(qn("w:val")) if ilvl_el is not None else "0"
        if num_id is not None:
            num_fmt = _resolve_num_fmt(document, num_id, ilvl)
            ordered = num_fmt in _ORDERED_NUM_FMTS if num_fmt is not None else True
            return ordered, int(ilvl)

    style_name = paragraph.style.name if paragraph.style is not None else ""
    if style_name.startswith("List Bullet"):
        return False, 0
    if style_name.startswith("List Number"):
        return True, 0

    return None


def _extract_cell_text(cell) -> str:
    texts = [_extract_paragraph_text(p) for p in cell.paragraphs]
    return " ".join(t for t in texts if t)


def _extract_table_rows(table: DocxTable) -> Tuple[List[List[str]], bool]:
    """FR-51~53: 가로 병합은 python-docx가 이미 동일 텍스트로 채워주므로 그대로
    두고(FR-51), 세로 병합은 바로 위 행과 같은 물리 셀(tc)을 참조하는 연속 행을
    찾아 빈 문자열로 바꾼다(FR-52). 가로·세로 어느 쪽이든 병합이 있었으면
    두 번째 반환값(병합 정보 손실 여부, FR-53)을 True로 표시한다."""
    rows_cells = [row.cells for row in table.rows]
    result: List[List[str]] = []
    had_merge = False
    for r_idx, cells in enumerate(rows_cells):
        row_texts = []
        for c_idx, cell in enumerate(cells):
            if c_idx > 0 and cell._tc is cells[c_idx - 1]._tc:
                had_merge = True

            is_vertical_merge_continuation = (
                r_idx > 0 and cell._tc is rows_cells[r_idx - 1][c_idx]._tc
            )
            if is_vertical_merge_continuation:
                had_merge = True
                row_texts.append("")
            else:
                row_texts.append(_extract_cell_text(cell))
        result.append(row_texts)
    return result, had_merge


def convert(input_path: Path, output_path: Path) -> EngineOutcome:
    document = Document(str(input_path))
    lines: List[str] = []
    has_merged_cell_loss = False
    list_counters: dict = {}

    for item in document.iter_inner_content():
        if isinstance(item, DocxTable):
            rows, had_merge = _extract_table_rows(item)
            if had_merge:
                has_merged_cell_loss = True
            if rows:
                lines.extend(render_table_lines(rows))
                lines.append("")
            continue

        paragraph = item
        heading_level = _heading_level(paragraph)
        if heading_level is not None:
            text = _extract_paragraph_text(paragraph)
            lines.append(f"{'#' * heading_level} {text}")
            lines.append("")
            continue

        list_info = _list_info(document, paragraph)
        if list_info is not None:
            ordered, depth = list_info
            for stale_depth in [d for d in list_counters if d > depth]:
                del list_counters[stale_depth]
            if ordered:
                number = list_counters.get(depth, 1)
                marker = f"{number}."
                list_counters[depth] = number + 1
            else:
                list_counters.pop(depth, None)
                marker = "-"
            indent = "  " * depth
            text = _extract_paragraph_text(paragraph)
            lines.append(f"{indent}{marker} {text}")
            continue

        list_counters.clear()
        text = _extract_paragraph_text(paragraph)
        if text.strip():
            lines.append(text)
            lines.append("")

    output_path.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")

    if has_merged_cell_loss:
        return EngineOutcome(
            status=ResultStatus.WARNING,
            reason="표의 세로 병합 정보가 손실됨(각 물리적 셀 위치와 텍스트는 보존됨)",
        )
    return EngineOutcome(status=ResultStatus.SUCCESS)
