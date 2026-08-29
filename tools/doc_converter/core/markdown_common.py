"""Markdown 입출력 공통 계약 (SRS 3.2절, FR-12~FR-14, FR-16).

- 인코딩: UTF-8 고정, 줄바꿈 LF 정규화(FR-12)
- 문법 프로필: CommonMark + 표 코어 규칙(FR-13)
- 제목/목록/표/본문 문단을 문서 순서대로 담은 Block 목록으로 파싱(FR-14)
- 비범위 인라인 서식(굵게/기울임/링크 등)은 마크업만 버리고 텍스트는 보존, 이미지는
  대체 텍스트만 보존(FR-16)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Union

from markdown_it import MarkdownIt

_MARKUP_TOKEN_TYPES = {
    "strong_open",
    "strong_close",
    "em_open",
    "em_close",
    "s_open",
    "s_close",
    "link_open",
    "link_close",
}


def get_parser() -> MarkdownIt:
    """CommonMark + 표 코어 규칙만 활성화한 파서를 반환한다(FR-13)."""
    return MarkdownIt("commonmark").enable("table")


def load_markdown_text(path: Path) -> str:
    """UTF-8로 읽고 CRLF/CR을 LF로 정규화한다. 디코딩 실패 시 UnicodeDecodeError를
    그대로 전파한다(FR-12, 호출자가 실패로 판정)."""
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def render_inline_text(tokens) -> str:
    """인라인 토큰 목록을 표시 텍스트로만 렌더링한다(FR-16).

    strong/em/s/link의 여는/닫는 토큰은 버리고 그 사이 텍스트는 그대로 남긴다.
    image 토큰은 별도의 alt 속성이 없으므로(공식 렌더러가 렌더링 시점에 children을
    일반 텍스트로 변환해 비로소 alt 속성을 만든다) 같은 함수를 image 토큰의
    children에 재귀 적용해 대체 텍스트를 직접 계산한다.
    """
    parts: List[str] = []
    for token in tokens or []:
        if token.type in _MARKUP_TOKEN_TYPES:
            continue
        if token.type == "image":
            parts.append(render_inline_text(token.children))
        elif token.type in ("softbreak", "hardbreak"):
            parts.append(" ")
        else:
            parts.append(token.content or "")
    return "".join(parts)


@dataclass
class HeadingBlock:
    level: int
    text: str


@dataclass
class ListItemBlock:
    ordered: bool
    depth: int
    text: str


@dataclass
class TableBlock:
    rows: List[List[str]]


@dataclass
class ParagraphBlock:
    text: str


Block = Union[HeadingBlock, ListItemBlock, TableBlock, ParagraphBlock]


def parse_blocks(markdown_text: str) -> List[Block]:
    """제목·목록·표·본문 문단을 문서에 등장한 순서 그대로 Block 목록으로 만든다(FR-14)."""
    md = get_parser()
    tokens = md.parse(markdown_text)
    blocks: List[Block] = []
    list_stack: List[bool] = []
    table_rows: Optional[List[List[str]]] = None
    row_cells: Optional[List[str]] = None

    i = 0
    n = len(tokens)
    while i < n:
        tok = tokens[i]

        if tok.type == "heading_open":
            level = int(tok.tag[1])
            text = render_inline_text(tokens[i + 1].children)
            blocks.append(HeadingBlock(level=level, text=text))
            i += 3
            continue

        if tok.type in ("bullet_list_open", "ordered_list_open"):
            list_stack.append(tok.type == "ordered_list_open")
            i += 1
            continue

        if tok.type in ("bullet_list_close", "ordered_list_close"):
            list_stack.pop()
            i += 1
            continue

        if tok.type == "paragraph_open":
            text = render_inline_text(tokens[i + 1].children)
            if list_stack:
                blocks.append(ListItemBlock(ordered=list_stack[-1], depth=len(list_stack) - 1, text=text))
            else:
                blocks.append(ParagraphBlock(text=text))
            i += 3
            continue

        if tok.type == "table_open":
            table_rows = []
            i += 1
            continue

        if tok.type == "table_close":
            blocks.append(TableBlock(rows=table_rows or []))
            table_rows = None
            i += 1
            continue

        if tok.type == "tr_open":
            row_cells = []
            i += 1
            continue

        if tok.type == "tr_close":
            if table_rows is not None and row_cells is not None:
                table_rows.append(row_cells)
            row_cells = None
            i += 1
            continue

        if tok.type in ("th_open", "td_open"):
            text = render_inline_text(tokens[i + 1].children)
            if row_cells is not None:
                row_cells.append(text)
            i += 3
            continue

        i += 1

    return blocks
