"""docx -> md 엔진 테스트 (SRS 9장: docx→md 관련 시나리오).

바이너리 `.docx` fixture는 `fixtures.generate_fixtures`의 헬퍼로 매 테스트마다
재현 가능하게 생성한다(손으로 만든 고정 파일을 두지 않음).
"""

from pathlib import Path

import pytest
from docx import Document

from core.docx_to_md import convert, precheck
from core.models import ResultStatus
from core.pipeline import convert_single_file
from fixtures.generate_fixtures import (
    add_custom_numbered_paragraph,
    add_hyperlink,
    add_image_with_alt_text,
)


def _save(document: Document, tmp_path: Path, name: str = "input.docx") -> Path:
    path = tmp_path / name
    document.save(str(path))
    return path


def test_basic_structure_preserved_in_order(tmp_path: Path) -> None:
    document = Document()
    document.add_heading("제목1", level=1)
    document.add_paragraph("본문 문단입니다.")
    document.add_paragraph("항목1", style="List Bullet")
    document.add_paragraph("항목2", style="List Bullet")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "a"
    table.cell(0, 1).text = "b"
    table.cell(1, 0).text = "1"
    table.cell(1, 1).text = "2"
    input_path = _save(document, tmp_path)
    output_path = tmp_path / "output.md"

    outcome = convert(input_path, output_path)
    assert outcome.status is ResultStatus.SUCCESS

    text = output_path.read_text(encoding="utf-8")
    assert "# 제목1" in text
    assert "본문 문단입니다." in text
    assert "- 항목1" in text
    assert "- 항목2" in text
    assert "| a | b |" in text
    assert "| 1 | 2 |" in text

    # 문서 순서 보존 확인
    assert text.index("# 제목1") < text.index("본문 문단입니다.") < text.index(
        "- 항목1"
    ) < text.index("a")


def test_table_cell_special_characters_are_escaped(tmp_path: Path) -> None:
    document = Document()
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "a"
    table.cell(0, 1).text = "b"
    table.cell(1, 0).text = "1 | 2"
    table.cell(1, 1).text = "back\\slash"
    input_path = _save(document, tmp_path)
    output_path = tmp_path / "output.md"

    convert(input_path, output_path)
    text = output_path.read_text(encoding="utf-8")

    assert "1 \\| 2" in text
    assert "back\\\\slash" in text


def test_merged_cells_warning_and_text_preserved(tmp_path: Path) -> None:
    document = Document()
    table = document.add_table(rows=3, cols=3)
    a = table.cell(0, 0)
    a.text = "H-merged"
    a.merge(table.cell(0, 1))
    table.cell(0, 2).text = "C"
    c = table.cell(1, 0)
    c.text = "V-merged"
    c.merge(table.cell(2, 0))
    table.cell(1, 1).text = "E"
    table.cell(1, 2).text = "F"
    table.cell(2, 1).text = "G"
    table.cell(2, 2).text = "H"
    input_path = _save(document, tmp_path)
    output_path = tmp_path / "output.md"

    outcome = convert(input_path, output_path)
    assert outcome.status is ResultStatus.WARNING
    assert outcome.reason

    text = output_path.read_text(encoding="utf-8")
    rows = [
        line for line in text.splitlines() if line.startswith("|") and "---" not in line
    ]
    # 가로 병합: 병합된 두 칸 모두 같은 텍스트(FR-51)
    assert rows[0] == "| H-merged | H-merged | C |"
    # 세로 병합: 첫 물리 행에만 텍스트, 다음 행은 빈 문자열(FR-52)
    assert rows[1] == "| V-merged | E | F |"
    assert rows[2] == "|  | G | H |"


def test_ooxml_numbered_list_detected_without_list_number_style(tmp_path: Path) -> None:
    document = Document()
    add_custom_numbered_paragraph(document, "첫번째", num_fmt="decimal")
    add_custom_numbered_paragraph(document, "두번째", num_fmt="decimal")
    input_path = _save(document, tmp_path)
    output_path = tmp_path / "output.md"

    outcome = convert(input_path, output_path)
    assert outcome.status is ResultStatus.SUCCESS

    text = output_path.read_text(encoding="utf-8")
    assert "1. 첫번째" in text
    assert "2. 두번째" in text


def test_ooxml_bullet_list_via_numfmt(tmp_path: Path) -> None:
    document = Document()
    add_custom_numbered_paragraph(document, "글머리1", num_fmt="bullet")
    input_path = _save(document, tmp_path)
    output_path = tmp_path / "output.md"

    convert(input_path, output_path)
    text = output_path.read_text(encoding="utf-8")
    assert "- 글머리1" in text
    assert "1. 글머리1" not in text


def test_hyperlink_text_preserved_without_url(tmp_path: Path) -> None:
    document = Document()
    paragraph = document.add_paragraph("앞 ")
    add_hyperlink(paragraph, "https://example.com", "링크텍스트")
    paragraph.add_run(" 뒤")
    input_path = _save(document, tmp_path)
    output_path = tmp_path / "output.md"

    convert(input_path, output_path)
    text = output_path.read_text(encoding="utf-8")

    assert "링크텍스트" in text
    assert "https://example.com" not in text
    assert "앞" in text and "뒤" in text


def test_image_alt_text_preserved_and_image_not_extracted(tmp_path: Path) -> None:
    document = Document()
    paragraph = document.add_paragraph("앞 ")
    add_image_with_alt_text(paragraph, "대체텍스트")
    paragraph.add_run(" 뒤")
    input_path = _save(document, tmp_path)
    output_path = tmp_path / "output.md"

    convert(input_path, output_path)
    text = output_path.read_text(encoding="utf-8")

    assert "대체텍스트" in text
    assert "앞" in text and "뒤" in text
    assert "![" not in text


def test_precheck_zip_signature_allows_conversion(tmp_path: Path) -> None:
    document = Document()
    document.add_paragraph("hello")
    input_path = _save(document, tmp_path)

    assert precheck(input_path) is None


def test_precheck_encrypted_ole_is_unsupported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """실제 암호화된 OOXML 파일을 만드는 공식 오픈소스 도구가 없으므로(SRS 확인
    사항), OLE 시그니처 + `olefile.OleFileIO`의 스트림 목록을 테스트 대역으로
    재현해 FR-47의 암호화 판정 분기를 검증한다."""
    input_path = tmp_path / "encrypted.docx"
    input_path.write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 24)

    class FakeOle:
        def __init__(self, _path):
            pass

        def listdir(self):
            return [["EncryptionInfo"], ["EncryptedPackage"]]

        def close(self):
            pass

    monkeypatch.setattr("core.docx_to_md.olefile.OleFileIO", FakeOle)

    result = precheck(input_path)
    assert result is not None
    status, reason = result
    assert status is ResultStatus.UNSUPPORTED
    assert reason == "비밀번호로 보호된 DOCX"


def test_precheck_ole_without_encryption_streams_is_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """OLE 컨테이너이지만 암호화 스트림이 없는 경우(레거시 .doc 등)는 미지원이
    아니라 실패로 판정해야 한다(FR-47)."""
    input_path = tmp_path / "legacy.docx"
    input_path.write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 24)

    class FakeOle:
        def __init__(self, _path):
            pass

        def listdir(self):
            return [["WordDocument"]]

        def close(self):
            pass

    monkeypatch.setattr("core.docx_to_md.olefile.OleFileIO", FakeOle)

    result = precheck(input_path)
    assert result is not None
    status, reason = result
    assert status is ResultStatus.FAILURE
    assert "유효한 DOCX" in reason


def test_precheck_garbage_bytes_is_failure(tmp_path: Path) -> None:
    input_path = tmp_path / "garbage.docx"
    input_path.write_bytes(b"not a real docx file at all")

    result = precheck(input_path)
    assert result is not None
    status, reason = result
    assert status is ResultStatus.FAILURE


def test_precheck_zip_signature_but_corrupted_docx_has_fixed_reason(tmp_path: Path) -> None:
    """ZIP 로컬 파일 시그니처는 있지만 유효한 OOXML이 아닌 손상 파일도, 런타임
    예외 문자열이 아니라 FR-47이 요구하는 고정 사유로 판정돼야 한다(코드 리뷰
    발견 사항)."""
    input_path = tmp_path / "corrupted.docx"
    input_path.write_bytes(b"PK\x03\x04" + b"\x00" * 30)

    result = precheck(input_path)
    assert result is not None
    status, reason = result
    assert status is ResultStatus.FAILURE
    assert reason == "손상되었거나 유효하지 않은 DOCX 파일"


def test_precheck_short_circuits_conversion_via_pipeline(tmp_path: Path) -> None:
    input_path = tmp_path / "garbage.docx"
    input_path.write_bytes(b"not a real docx file at all")

    result = convert_single_file(
        input_path, None, ".md", convert, precheck=precheck, confirm_overwrite=lambda _p: True
    )
    assert result.status is ResultStatus.FAILURE
    assert not result.output_path.exists()


def test_corrupted_zip_docx_reported_with_fixed_reason_through_pipeline(tmp_path: Path) -> None:
    """precheck가 손상 ZIP-DOCX을 걸러내므로, 파이프라인을 통과해도 convert()의
    런타임 예외 문자열이 아니라 고정 사유가 그대로 기록돼야 한다."""
    input_path = tmp_path / "corrupted.docx"
    input_path.write_bytes(b"PK\x03\x04" + b"\x00" * 30)

    result = convert_single_file(
        input_path, None, ".md", convert, precheck=precheck, confirm_overwrite=lambda _p: True
    )
    assert result.status is ResultStatus.FAILURE
    assert result.reason == "손상되었거나 유효하지 않은 DOCX 파일"
    assert not result.output_path.exists()
