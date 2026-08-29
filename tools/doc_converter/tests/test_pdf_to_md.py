"""PDF -> md 엔진 테스트 (SRS 9장: PDF→md 관련 시나리오).

바이너리 `.pdf` fixture는 `fixtures.generate_fixtures`의 저수준 reportlab
canvas 헬퍼로 매 테스트마다 재현 가능하게 생성한다. 줄 간격 상수는
`calibrate_pdf_fixtures` 방식으로 실제 pdfplumber 측정값을 사전에 확인해
FR-21의 임계값(대표 크기의 1.5배)을 확실히 넘거나 넘지 않도록 정했다.
"""

from pathlib import Path

import pypdf
import pytest

from core.models import ResultStatus
from core.pdf_to_md import convert, precheck
from core.pipeline import convert_single_file
from fixtures.generate_fixtures import (
    build_pdf_from_lines,
    build_pdf_with_image_between_text,
    build_pdf_with_mixed_size_line,
    build_pdf_with_no_text_layer,
    build_pdf_with_table,
)


def test_basic_structure_preserved_in_order(tmp_path: Path) -> None:
    pdf_path = tmp_path / "input.pdf"
    build_pdf_from_lines(
        pdf_path,
        [
            {"text": "Title One", "size": 20},
            {"text": "Title Two", "size": 14},
            {"text": "Body paragraph text.", "size": 11},
            {"text": "- Item one", "size": 11},
            {"text": "- Item two", "size": 11},
        ],
    )
    output_path = tmp_path / "output.md"

    outcome = convert(pdf_path, output_path)
    assert outcome.status is ResultStatus.WARNING  # 제목 휴리스틱 사용(FR-29)
    assert outcome.reason == "PDF 제목은 휴리스틱 추정값"

    text = output_path.read_text(encoding="utf-8")
    assert "# Title One" in text
    assert "## Title Two" in text
    assert "Body paragraph text." in text
    assert "- Item one" in text
    assert "- Item two" in text

    order = text.index
    assert order("Title One") < order("Title Two") < order("Body paragraph text.") < order("Item one")


def test_no_heading_when_all_text_is_uniform_size(tmp_path: Path) -> None:
    pdf_path = tmp_path / "input.pdf"
    build_pdf_from_lines(
        pdf_path,
        [
            {"text": "Just body text line one.", "size": 11},
            {"text": "Just body text line two.", "size": 11},
        ],
    )
    output_path = tmp_path / "output.md"

    outcome = convert(pdf_path, output_path)
    assert outcome.status is ResultStatus.SUCCESS

    text = output_path.read_text(encoding="utf-8")
    assert "#" not in text


def test_mixed_size_line_stays_single_block(tmp_path: Path) -> None:
    pdf_path = tmp_path / "input.pdf"
    build_pdf_with_mixed_size_line(pdf_path, "Normal text ", "BIG", " more normal", base_size=11, big_size=16)
    output_path = tmp_path / "output.md"

    outcome = convert(pdf_path, output_path)
    # 대표 크기(11pt, 다수 문자)가 기준 본문 크기와 같으므로 제목으로 승격되지 않는다.
    assert outcome.status is ResultStatus.SUCCESS

    text = output_path.read_text(encoding="utf-8")
    assert "Normal text BIG more normal" in text
    assert "#" not in text


def test_paragraph_gap_creates_separate_blocks(tmp_path: Path) -> None:
    pdf_path = tmp_path / "input.pdf"
    size = 11
    build_pdf_from_lines(
        pdf_path,
        [
            {"text": "Para1 Line1", "size": size},
            {"text": "Para1 Line2", "size": size},
            {"text": "Para2 Line1", "size": size, "extra_gap": size * 2},
        ],
    )
    output_path = tmp_path / "output.md"

    convert(pdf_path, output_path)
    text = output_path.read_text(encoding="utf-8")

    assert "Para1 Line1 Para1 Line2" in text
    assert "Para2 Line1" in text
    # 두 문단 사이에 빈 줄이 있어야 한다(블록 분리).
    para1_index = text.index("Para1 Line1 Para1 Line2")
    para2_index = text.index("Para2 Line1")
    between = text[para1_index:para2_index]
    assert "\n\n" in between


def test_multiple_bullet_items_stay_as_separate_items(tmp_path: Path) -> None:
    pdf_path = tmp_path / "input.pdf"
    build_pdf_from_lines(
        pdf_path,
        [
            {"text": "• Alpha", "size": 11},
            {"text": "• Beta", "size": 11},
            {"text": "• Gamma", "size": 11},
        ],
    )
    output_path = tmp_path / "output.md"

    convert(pdf_path, output_path)
    text = output_path.read_text(encoding="utf-8")
    list_lines = [line for line in text.splitlines() if line.startswith("- ")]

    assert list_lines == ["- Alpha", "- Beta", "- Gamma"]


def test_wrapped_list_item_continuation_merged_into_one_item(tmp_path: Path) -> None:
    pdf_path = tmp_path / "input.pdf"
    build_pdf_from_lines(
        pdf_path,
        [
            {"text": "1. First item", "size": 11},
            {"text": "continued description", "size": 11},
        ],
    )
    output_path = tmp_path / "output.md"

    convert(pdf_path, output_path)
    text = output_path.read_text(encoding="utf-8")
    list_lines = [line for line in text.splitlines() if line.strip().startswith(("1.", "2."))]

    assert list_lines == ["1. First item continued description"]


def test_table_with_surrounding_text_no_duplication_and_order(tmp_path: Path) -> None:
    pdf_path = tmp_path / "input.pdf"
    build_pdf_with_table(pdf_path, rows=[["a", "b"], ["1", "2"]], before_text="Before paragraph.", after_text="After paragraph.")
    output_path = tmp_path / "output.md"

    outcome = convert(pdf_path, output_path)
    assert outcome.status is ResultStatus.SUCCESS

    text = output_path.read_text(encoding="utf-8")
    assert text.count("Before paragraph.") == 1
    assert text.count("After paragraph.") == 1
    assert "| a | b |" in text
    assert "| 1 | 2 |" in text

    order = text.index
    assert order("Before paragraph.") < order("| a | b |") < order("After paragraph.")


def test_table_cell_special_characters_are_escaped(tmp_path: Path) -> None:
    pdf_path = tmp_path / "input.pdf"
    build_pdf_with_table(pdf_path, rows=[["a", "b"], ["1 | 2", "back\\slash"]])
    output_path = tmp_path / "output.md"

    convert(pdf_path, output_path)
    text = output_path.read_text(encoding="utf-8")

    assert "1 \\| 2" in text
    assert "back\\\\slash" in text


def test_image_between_text_not_extracted_but_text_preserved(tmp_path: Path) -> None:
    pdf_path = tmp_path / "input.pdf"
    build_pdf_with_image_between_text(pdf_path, "Before text", "After text")
    output_path = tmp_path / "output.md"

    outcome = convert(pdf_path, output_path)
    assert outcome.status is ResultStatus.SUCCESS

    text = output_path.read_text(encoding="utf-8")
    assert "Before text" in text
    assert "After text" in text


def test_precheck_normal_pdf_allows_conversion(tmp_path: Path) -> None:
    pdf_path = tmp_path / "input.pdf"
    build_pdf_from_lines(pdf_path, [{"text": "hello", "size": 11}])

    assert precheck(pdf_path) is None


def test_precheck_encrypted_pdf_is_unsupported(tmp_path: Path) -> None:
    pdf_path = tmp_path / "input.pdf"
    build_pdf_from_lines(pdf_path, [{"text": "hello", "size": 11}])
    encrypted_path = tmp_path / "encrypted.pdf"

    writer = pypdf.PdfWriter()
    writer.append(str(pdf_path))
    writer.encrypt(user_password="secret123")
    with open(encrypted_path, "wb") as f:
        writer.write(f)

    result = precheck(encrypted_path)
    assert result is not None
    status, reason = result
    assert status is ResultStatus.UNSUPPORTED
    assert reason == "비밀번호로 보호된 PDF"


def test_precheck_scanned_pdf_without_text_layer_is_unsupported(tmp_path: Path) -> None:
    pdf_path = tmp_path / "scanned.pdf"
    build_pdf_with_no_text_layer(pdf_path)

    result = precheck(pdf_path)
    assert result is not None
    status, reason = result
    assert status is ResultStatus.UNSUPPORTED
    assert reason == "텍스트 레이어 없음(스캔 이미지 기반 PDF로 추정)"


def test_precheck_short_circuits_conversion_via_pipeline(tmp_path: Path) -> None:
    pdf_path = tmp_path / "scanned.pdf"
    build_pdf_with_no_text_layer(pdf_path)

    result = convert_single_file(
        pdf_path, None, ".md", convert, precheck=precheck, confirm_overwrite=lambda _p: True
    )
    assert result.status is ResultStatus.UNSUPPORTED
    assert not result.output_path.exists()


class _FakeImage(dict):
    pass


class _FakePage:
    """`_collect_image_alt_text_items()`의 로직만 검증하기 위한 최소 대역.

    오픈소스 reportlab으로는 태그된(tagged) PDF를 만들 수 없으므로(SRS 확인
    사항, ReportLab Plus 전용 기능) 실제 태그된 PDF 파일 대신, pdfplumber가
    태그된 PDF에서 반환할 구조 트리·이미지 데이터 형태를 그대로 흉내 낸
    대역으로 순수 로직만 자동 검증한다. 전체 파이프라인 통합은
    manual_test_checklist.md에 사유와 함께 기록한다."""

    def __init__(self, structure_tree, images):
        self.structure_tree = structure_tree
        self.images = images


def test_collect_image_alt_text_items_finds_matching_mcid() -> None:
    from core.pdf_to_md import _collect_image_alt_text_items

    page = _FakePage(
        structure_tree=[
            {"type": "Figure", "mcids": [3], "alt_text": "대체텍스트"},
            {"type": "P", "mcids": [1, 2], "children": []},
        ],
        images=[_FakeImage(top=100.0, mcid=3), _FakeImage(top=50.0, mcid=1)],
    )

    items = _collect_image_alt_text_items(page)
    assert len(items) == 1
    assert items[0].top == 100.0
    assert items[0].text == "대체텍스트"


def test_collect_image_alt_text_items_returns_empty_without_structure_tree() -> None:
    from core.pdf_to_md import _collect_image_alt_text_items

    class _NoStructurePage:
        images = [_FakeImage(top=10.0, mcid=1)]

        @property
        def structure_tree(self):
            raise Exception("no structure tree in untagged PDF")

    assert _collect_image_alt_text_items(_NoStructurePage()) == []
