"""PDF → md 변환 엔진 (SRS 3.3절, FR-15~16, FR-17~29, FR-45~46).

문자(char) → 줄(line) → 블록(문단 후보) 3단계로 묶은 뒤, 표와 블록을 top 좌표
순으로 병합해 문서 순서를 복원하고, 기준 본문 크기 대비 큰 블록만 클러스터링해
제목으로 매핑한다. 표 영역 문자는 줄/블록 구성에서 제외해 본문과 중복되지
않게 한다.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import pdfplumber
import pypdf

from .markdown_common import render_table_lines
from .models import EngineOutcome, ResultStatus

_ENCRYPTED_REASON = "비밀번호로 보호된 PDF"
_NO_TEXT_LAYER_REASON = "텍스트 레이어 없음(스캔 이미지 기반 PDF로 추정)"
_HEADING_WARNING_REASON = "PDF 제목은 휴리스틱 추정값"

_MAX_HEADING_LEVELS = 4
_SIZE_CLUSTER_TOLERANCE = 0.5
_LINE_VERTICAL_TOLERANCE_RATIO = 0.5
_LINE_HORIZONTAL_GAP_RATIO = 3.0
_BLOCK_GAP_RATIO = 1.5

_BULLET_MARKER_RE = re.compile(r"^([-•*])\s*(.*)$")
_NUMBERED_MARKER_RE = re.compile(r"^(\d+)[.)]\s*(.*)$")


def precheck(input_path: Path) -> Optional[Tuple[ResultStatus, str]]:
    """FR-45~46: 암호화·텍스트 레이어 유무를 판정한다."""
    reader = pypdf.PdfReader(str(input_path))
    if reader.is_encrypted:
        return (ResultStatus.UNSUPPORTED, _ENCRYPTED_REASON)

    with pdfplumber.open(str(input_path)) as pdf:
        has_text = any((page.extract_text() or "").strip() for page in pdf.pages)
    if not has_text:
        return (ResultStatus.UNSUPPORTED, _NO_TEXT_LAYER_REASON)

    return None


@dataclass
class _Line:
    text: str
    top: float
    bottom: float
    size: float


@dataclass
class _Block:
    lines: List[_Line]
    top: float
    size: float


@dataclass
class _TableItem:
    top: float
    rows: List[List[str]]


@dataclass
class _AltTextItem:
    top: float
    text: str


def _round_size(size: float) -> float:
    return round(size, 2)


def _collect_alt_text_by_mcid(structure_elements) -> Dict[int, str]:
    mapping: Dict[int, str] = {}
    for element in structure_elements or []:
        alt = element.get("alt_text")
        if alt:
            for mcid in element.get("mcids") or []:
                mapping[mcid] = alt
        children = element.get("children")
        if children:
            mapping.update(_collect_alt_text_by_mcid(children))
    return mapping


def _collect_image_alt_text_items(page) -> List[_AltTextItem]:
    """FR-16(PDF 이미지 측): 이미지 자체는 추출하지 않되(FR-28), 태그된 PDF의
    경우 구조 트리에서 이미지에 연결된 alt_text를 찾아 그 자리에 텍스트만
    남긴다. 대다수의 태그되지 않은 PDF는 구조 트리가 없거나 이미지에 대응하는
    alt_text가 없으므로 빈 목록을 반환하며, 이는 정상 동작이다."""
    try:
        structure_elements = page.structure_tree
    except Exception:
        return []
    if not structure_elements:
        return []

    alt_by_mcid = _collect_alt_text_by_mcid(structure_elements)
    if not alt_by_mcid:
        return []

    items: List[_AltTextItem] = []
    for image in getattr(page, "images", None) or []:
        mcid = image.get("mcid")
        if mcid is not None and mcid in alt_by_mcid:
            items.append(_AltTextItem(top=image["top"], text=alt_by_mcid[mcid]))
    return items


def _char_in_any_bbox(char: dict, bboxes: List[Tuple[float, float, float, float]]) -> bool:
    cx = (char["x0"] + char["x1"]) / 2
    cy = (char["top"] + char["bottom"]) / 2
    for x0, top, x1, bottom in bboxes:
        if x0 <= cx <= x1 and top <= cy <= bottom:
            return True
    return False


def _group_chars_into_lines(chars: List[dict]) -> List[_Line]:
    """FR-19: doctop 차이가 두 문자 중 큰 크기의 50% 이내이고, 가로 간격이 앞
    문자 크기의 3배 이내이면 같은 줄로 묶는다.

    2단계로 나눠 처리한다: (1) doctop 근접도로만 세로 클러스터(줄 후보)를
    먼저 만든다 — 같은 줄이라도 글자 크기가 다르면 doctop이 서로 달라지므로
    x0를 함께 정렬 기준에 넣으면 안 된다(크기가 큰 글자의 doctop이 더 작아
    실제로는 줄 중간에 있는데도 정렬에서 맨 앞으로 밀려나는 문제가 생긴다).
    (2) 세로 클러스터가 정해진 뒤에야 x0로 좌→우 순서를 매기고, 그 안에서
    가로 간격이 너무 크면(다단 레이아웃 등) 다시 나눈다.
    """
    vertical_sorted = sorted(chars, key=lambda c: c["doctop"])
    vertical_clusters: List[List[dict]] = []
    current: List[dict] = []
    prev: Optional[dict] = None
    for ch in vertical_sorted:
        if prev is not None:
            max_size = max(ch["size"], prev["size"])
            if abs(ch["doctop"] - prev["doctop"]) > _LINE_VERTICAL_TOLERANCE_RATIO * max_size:
                vertical_clusters.append(current)
                current = []
        current.append(ch)
        prev = ch
    if current:
        vertical_clusters.append(current)

    raw_lines: List[List[dict]] = []
    for cluster in vertical_clusters:
        cluster_sorted = sorted(cluster, key=lambda c: c["x0"])
        current = []
        prev = None
        for ch in cluster_sorted:
            if prev is not None and (ch["x0"] - prev["x1"]) > _LINE_HORIZONTAL_GAP_RATIO * prev["size"]:
                raw_lines.append(current)
                current = []
            current.append(ch)
            prev = ch
        if current:
            raw_lines.append(current)

    lines: List[_Line] = []
    for line_chars in raw_lines:
        text = "".join(c["text"] for c in line_chars)
        top = min(c["top"] for c in line_chars)
        bottom = max(c["bottom"] for c in line_chars)
        size_counts = Counter(_round_size(c["size"]) for c in line_chars)
        representative_size = size_counts.most_common(1)[0][0]  # FR-20
        lines.append(_Line(text=text, top=top, bottom=bottom, size=representative_size))
    return lines


def _starts_with_marker(text: str) -> bool:
    return bool(_BULLET_MARKER_RE.match(text) or _NUMBERED_MARKER_RE.match(text))


def _group_lines_into_blocks(lines: List[_Line]) -> List[_Block]:
    """FR-21~22: 간격·크기 변화·목록 마커 기준으로 블록을 분리한다."""
    blocks: List[_Block] = []
    current: List[_Line] = []

    for line in lines:
        if current:
            prev = current[-1]
            gap = line.top - prev.bottom
            size_changed = _round_size(line.size) != _round_size(prev.size)
            is_marker = _starts_with_marker(line.text)
            if gap > _BLOCK_GAP_RATIO * line.size or size_changed or is_marker:
                blocks.append(_finalize_block(current))
                current = []
        current.append(line)
    if current:
        blocks.append(_finalize_block(current))
    return blocks


def _finalize_block(lines: List[_Line]) -> _Block:
    size_counts = Counter(_round_size(l.size) for l in lines)
    representative_size = size_counts.most_common(1)[0][0]
    return _Block(lines=lines, top=lines[0].top, size=representative_size)


def _cluster_sizes_descending(sizes: List[float]) -> List[List[float]]:
    unique_sorted = sorted(set(sizes), reverse=True)
    clusters: List[List[float]] = []
    for size in unique_sorted:
        if clusters and (clusters[-1][-1] - size) <= _SIZE_CLUSTER_TOLERANCE:
            clusters[-1].append(size)
        else:
            clusters.append([size])
    return clusters


def _split_marker(text: str) -> Tuple[Optional[bool], Optional[str], str]:
    match = _BULLET_MARKER_RE.match(text)
    if match:
        return False, None, match.group(2)
    match = _NUMBERED_MARKER_RE.match(text)
    if match:
        return True, match.group(1), match.group(2)
    return None, None, text


def _block_to_markdown_lines(block: _Block, heading_level: Optional[int]) -> List[str]:
    if heading_level is not None:
        text = " ".join(line.text for line in block.lines).strip()
        return [f"{'#' * heading_level} {text}", ""]

    ordered, number, remainder = _split_marker(block.lines[0].text)
    if ordered is not None:
        continuation = " ".join(line.text for line in block.lines[1:])
        text = (remainder + " " + continuation).strip() if continuation else remainder.strip()
        marker = f"{number}." if ordered else "-"
        return [f"{marker} {text}"]

    text = " ".join(line.text for line in block.lines).strip()
    return [text, ""] if text else []


def convert(input_path: Path, output_path: Path) -> EngineOutcome:
    lines_out: List[str] = []
    saw_heading = False

    all_char_sizes: List[float] = []
    ordered_items: List[Tuple[int, float, Union[_Block, _TableItem, _AltTextItem]]] = []

    with pdfplumber.open(str(input_path)) as pdf:
        for page_index, page in enumerate(pdf.pages):
            all_char_sizes.extend(_round_size(c["size"]) for c in page.chars)

            tables = page.find_tables()
            table_bboxes = [t.bbox for t in tables]
            for table in tables:
                rows = [
                    [cell if cell is not None else "" for cell in row]
                    for row in table.extract()
                ]
                ordered_items.append((page_index, table.bbox[1], _TableItem(top=table.bbox[1], rows=rows)))

            filtered_chars = [c for c in page.chars if not _char_in_any_bbox(c, table_bboxes)]
            page_lines = _group_chars_into_lines(filtered_chars)
            page_blocks = _group_lines_into_blocks(page_lines)
            for block in page_blocks:
                ordered_items.append((page_index, block.top, block))

            for alt_item in _collect_image_alt_text_items(page):
                ordered_items.append((page_index, alt_item.top, alt_item))

    ordered_items.sort(key=lambda item: (item[0], item[1]))  # FR-23: 페이지 순서·top 오름차순

    baseline_size = Counter(all_char_sizes).most_common(1)[0][0] if all_char_sizes else 0.0  # FR-24

    block_sizes_above_baseline = [
        item[2].size for item in ordered_items if isinstance(item[2], _Block) and item[2].size > baseline_size
    ]
    clusters = _cluster_sizes_descending(block_sizes_above_baseline)[:_MAX_HEADING_LEVELS]
    heading_level_by_size: Dict[float, int] = {
        size: level for level, cluster in enumerate(clusters, start=1) for size in cluster
    }

    for _, _, item in ordered_items:
        if isinstance(item, _TableItem):
            if item.rows:
                lines_out.extend(render_table_lines(item.rows))
                lines_out.append("")
            continue

        if isinstance(item, _AltTextItem):
            if item.text.strip():
                lines_out.append(item.text.strip())
                lines_out.append("")
            continue

        block = item
        heading_level = heading_level_by_size.get(block.size) if block.size > baseline_size else None
        if heading_level is not None:
            saw_heading = True
        lines_out.extend(_block_to_markdown_lines(block, heading_level))

    output_text = "\n".join(lines_out).rstrip("\n") + "\n"
    output_path.write_text(output_text, encoding="utf-8")

    if saw_heading:
        return EngineOutcome(status=ResultStatus.WARNING, reason=_HEADING_WARNING_REASON)
    return EngineOutcome(status=ResultStatus.SUCCESS)
