#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
md_to_docx.py
간단한 마크다운(.md) 파일을 워드(.docx) 문서로 변환하는 스크립트.

지원하는 문법:
  # / ## / ### / ####  -> 제목 스타일 (Heading 1~4)
  > 인용문             -> 들여쓰기 + 회색 인용 스타일
  - 또는 * 목록         -> 글머리 기호 목록
  **굵은 글씨**         -> 굵게
  ---                  -> 구분선(수평선)
  일반 문단             -> 본문 스타일

사용법:
  python md_to_docx.py 입력파일.md [출력파일.docx]

출력 파일명을 생략하면 입력 파일명과 같은 이름으로 .docx를 생성합니다.
"""

import sys
import re
from pathlib import Path

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


# ---------------------------------------------------------------------------
# 유틸리티 함수
# ---------------------------------------------------------------------------

def set_korean_font(run, font_name="맑은 고딕", size=None, bold=None):
    """런(run)에 한글 폰트를 제대로 적용 (동아시아 폰트 속성 별도 지정 필요)."""
    run.font.name = font_name
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.append(rFonts)
    rFonts.set(qn('w:eastAsia'), font_name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    return run


def add_horizontal_rule(paragraph):
    """문단 하단 테두리를 이용해 수평선을 그림."""
    p = paragraph._p
    pPr = p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), 'B0B0B0')
    pBdr.append(bottom)
    pPr.append(pBdr)


def add_runs_with_bold(paragraph, text, base_size=11, base_color=None, italic=False):
    """**굵게** 문법을 파싱하여 굵은 부분과 일반 부분을 나누어 추가."""
    tokens = re.split(r'(\*\*.*?\*\*)', text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith('**') and tok.endswith('**') and len(tok) >= 4:
            run = paragraph.add_run(tok[2:-2])
            set_korean_font(run, size=base_size, bold=True)
        else:
            run = paragraph.add_run(tok)
            set_korean_font(run, size=base_size, bold=False)
        if base_color is not None:
            run.font.color.rgb = base_color
        run.font.italic = italic


# ---------------------------------------------------------------------------
# 마크다운 -> 워드 변환 메인 로직
# ---------------------------------------------------------------------------

def convert_md_to_docx(md_path: str, docx_path: str):
    md_text = Path(md_path).read_text(encoding='utf-8')
    lines = md_text.split('\n')

    doc = Document()

    # 기본 스타일(본문) 폰트 설정
    normal_style = doc.styles['Normal']
    normal_style.font.name = '맑은 고딕'
    normal_style.font.size = Pt(11)
    normal_style.element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    # 페이지 여백
    for section in doc.sections:
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)

    i = 0
    n = len(lines)
    in_blockquote_block = False

    while i < n:
        raw_line = lines[i]
        line = raw_line.rstrip()
        stripped = line.strip()

        # 빈 줄
        if stripped == '':
            i += 1
            continue

        # 수평선 (--- 또는 *** 단독)
        if re.fullmatch(r'-{3,}', stripped) or re.fullmatch(r'\*{3,}', stripped):
            p = doc.add_paragraph()
            add_horizontal_rule(p)
            p.paragraph_format.space_after = Pt(12)
            i += 1
            continue

        # 제목 (#, ##, ###, ####)
        heading_match = re.match(r'^(#{1,4})\s+(.*)', stripped)
        if heading_match:
            level = len(heading_match.group(1))
            text = heading_match.group(2).strip()
            h = doc.add_heading(level=level)
            h.paragraph_format.space_before = Pt(16 if level <= 2 else 10)
            h.paragraph_format.space_after = Pt(8)
            add_runs_with_bold(h, text, base_size={1: 20, 2: 16, 3: 14, 4: 12}.get(level, 12))
            i += 1
            continue

        # 인용문 (>로 시작)
        if stripped.startswith('>'):
            quote_text = stripped.lstrip('>').strip()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1.0)
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            add_runs_with_bold(p, quote_text, base_size=11,
                                base_color=RGBColor(0x55, 0x55, 0x55), italic=True)
            i += 1
            continue

        # 글머리 기호 목록 (-, * 로 시작하되 굵게 강조 ** 와 구분)
        bullet_match = re.match(r'^[-*]\s+(.*)', stripped)
        if bullet_match and not re.fullmatch(r'-{3,}', stripped):
            text = bullet_match.group(1).strip()
            p = doc.add_paragraph(style='List Bullet')
            add_runs_with_bold(p, text, base_size=11)
            i += 1
            continue

        # 일반 문단
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.line_spacing = 1.3
        add_runs_with_bold(p, stripped, base_size=11)
        i += 1

    doc.save(docx_path)
    print(f"완료: '{docx_path}' 생성됨")


# ---------------------------------------------------------------------------
# 엔트리 포인트
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("사용법: python md_to_docx.py 입력파일.md [출력파일.docx]")
        sys.exit(1)

    input_path = sys.argv[1]
    if len(sys.argv) >= 3:
        output_path = sys.argv[2]
    else:
        output_path = str(Path(input_path).with_suffix('.docx'))

    convert_md_to_docx(input_path, output_path)
