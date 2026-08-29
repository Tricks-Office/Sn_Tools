"""Markdown 입출력 공통 계약 (SRS 3.2절, FR-12~FR-14, FR-16).

- 인코딩: UTF-8 고정, 줄바꿈 LF 정규화(FR-12)
- 문법 프로필: CommonMark + 표 코어 규칙(FR-13)
- 제목/목록/표/본문 문단을 문서 순서대로 담은 Block 목록으로 파싱(FR-14)
- 비범위 인라인 서식(굵게/기울임/링크 등)은 마크업만 버리고 텍스트는 보존, 이미지는
  대체 텍스트만 보존(FR-16)
"""

from __future__ import annotations

import re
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
    # 인라인 원시 HTML 태그(예: <b>, </b>)도 서식 마크업으로 취급해 버린다.
    # 태그로 감싸인 텍스트는 별도의 text 토큰으로 이미 존재하므로 그대로 남는다.
    "html_inline",
}

# html_block에서 태그와 HTML 주석(<!-- ... -->)을 제거하기 위한 패턴.
# 주석은 내부에 '>'가 있어도 완전히 제거되도록 태그 제거보다 먼저, 비탐욕(lazy)
# 매칭으로 첫 "-->"까지를 통째로 지운다. 그 다음 남은 일반 태그를 제거한다.
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_HTML_TAG_RE = re.compile(r"<[^>]*>", re.DOTALL)


def _strip_html_markup(raw: str) -> str:
    without_comments = _HTML_COMMENT_RE.sub("", raw)
    return _HTML_TAG_RE.sub("", without_comments)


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

        if tok.type in ("fence", "code_block"):
            # 코드 블록(````` 또는 4칸 들여쓰기)은 지원 구조(제목/목록/표)는
            # 아니지만, PRD/SRS 어디에도 비범위로 명시되지 않았으므로 텍스트를
            # 조용히 버리지 않고 본문 문단으로 보존한다.
            text = (tok.content or "").replace("\r\n", "\n").strip("\n").replace("\n", " ")
            if text:
                blocks.append(ParagraphBlock(text=text))
            i += 1
            continue

        if tok.type == "html_block":
            # 원시 HTML 블록은 렌더링하지 않되, 태그·주석은 제거하고 표시
            # 텍스트만 남긴다(FR-16과 동일한 "마크업 제거, 텍스트 보존" 원칙).
            text = _strip_html_markup(tok.content or "").strip().replace("\n", " ")
            if text:
                blocks.append(ParagraphBlock(text=text))
            i += 1
            continue

        # 그 외 토큰(hr, blockquote_open/close 등)은 일반적으로 표시 텍스트가
        # 없다. 혹시 남아 있는 텍스트를 발견하면(향후 CommonMark 확장 등)
        # 조용히 버리지 않고 본문 문단으로 보존하는 안전망이다.
        leftover = getattr(tok, "content", "") or ""
        if leftover.strip():
            blocks.append(ParagraphBlock(text=leftover.strip().replace("\n", " ")))
        i += 1

    return blocks


def escape_table_cell(text: str) -> str:
    """Markdown 표 셀 텍스트를 이스케이프한다(FR-15).

    백슬래시를 먼저 이스케이프한 뒤 세로줄(파이프)을 이스케이프해야 이중
    이스케이프를 피할 수 있다. 셀 내부 줄바꿈은 표의 행 구조가 깨지지 않도록
    공백 1개로 치환한다.
    """
    text = text.replace("\\", "\\\\").replace("|", "\\|")
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", " ")
    return text


def render_table_lines(rows: List[List[str]]) -> List[str]:
    """행 목록을 Markdown 표 문법의 줄 목록으로 만든다(FR-15, FR-27/FR-40에서 사용).

    표의 첫 행을 헤더로 사용한다(원본에 별도 헤더 개념이 없는 PDF/DOCX 표 입력 공통).
    """
    if not rows:
        return []
    n_cols = max(len(row) for row in rows)

    def _padded(row: List[str]) -> List[str]:
        return row + [""] * (n_cols - len(row))

    def _line(row: List[str]) -> str:
        return "| " + " | ".join(escape_table_cell(cell) for cell in row) + " |"

    lines = [_line(_padded(rows[0])), "| " + " | ".join(["---"] * n_cols) + " |"]
    for row in rows[1:]:
        lines.append(_line(_padded(row)))
    return lines
