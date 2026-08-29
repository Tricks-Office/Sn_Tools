"""공통 인프라 테스트: 파일 목록, 출력 경로, 원자적 저장, 파이프라인(SRS 9장)."""

from pathlib import Path

import pytest

from core.file_discovery import list_target_files, resolve_output_path
from core.models import ConversionResult, EngineOutcome, ResultStatus
from core.pipeline import convert_batch, convert_single_file
from core.storage import atomic_write


def test_list_target_files_top_level_only_and_case_insensitive(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("a", encoding="utf-8")
    (tmp_path / "b.MD").write_text("b", encoding="utf-8")
    (tmp_path / "c.txt").write_text("c", encoding="utf-8")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "d.md").write_text("d", encoding="utf-8")

    names = sorted(p.name for p in list_target_files(tmp_path, ".md"))
    assert names == ["a.md", "b.MD"]


def test_list_target_files_excludes_symlink(tmp_path: Path) -> None:
    real = tmp_path / "real.md"
    real.write_text("x", encoding="utf-8")
    link = tmp_path / "link.md"
    try:
        link.symlink_to(real)
    except OSError:
        pytest.skip("symlink 생성 권한이 없는 환경")

    names = [p.name for p in list_target_files(tmp_path, ".md")]
    assert "link.md" not in names
    assert "real.md" in names


def test_resolve_output_path_default_same_folder(tmp_path: Path) -> None:
    input_path = tmp_path / "note.md"
    assert resolve_output_path(input_path, None, ".docx") == tmp_path / "note.docx"


def test_resolve_output_path_custom_dir_is_flat(tmp_path: Path) -> None:
    input_dir = tmp_path / "in"
    input_dir.mkdir()
    input_path = input_dir / "note.md"
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    assert resolve_output_path(input_path, out_dir, ".docx") == out_dir / "note.docx"


def test_atomic_write_success(tmp_path: Path) -> None:
    dest = tmp_path / "result.txt"

    def writer(tmp_file: Path) -> None:
        tmp_file.write_text("hello", encoding="utf-8")

    atomic_write(dest, writer)
    assert dest.read_text(encoding="utf-8") == "hello"


def test_atomic_write_failure_preserves_existing_and_cleans_temp(tmp_path: Path) -> None:
    dest = tmp_path / "result.txt"
    dest.write_text("original", encoding="utf-8")

    def writer(tmp_file: Path) -> None:
        tmp_file.write_text("partial", encoding="utf-8")
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        atomic_write(dest, writer)

    assert dest.read_text(encoding="utf-8") == "original"
    leftover = [p for p in tmp_path.iterdir() if p != dest]
    assert leftover == []


def test_convert_single_file_skips_on_conflict_without_confirmation(tmp_path: Path) -> None:
    input_path = tmp_path / "a.md"
    input_path.write_text("# t", encoding="utf-8")
    existing = tmp_path / "a.txt"
    existing.write_text("old", encoding="utf-8")

    def engine(_input_path: Path, out_path: Path) -> EngineOutcome:
        out_path.write_text("new", encoding="utf-8")
        return EngineOutcome(status=ResultStatus.SUCCESS)

    result = convert_single_file(
        input_path, None, ".txt", engine, precheck=None, confirm_overwrite=lambda _p: False
    )
    assert result.status is ResultStatus.SKIPPED
    assert existing.read_text(encoding="utf-8") == "old"


def test_convert_single_file_overwrites_when_confirmed(tmp_path: Path) -> None:
    input_path = tmp_path / "a.md"
    input_path.write_text("# t", encoding="utf-8")
    existing = tmp_path / "a.txt"
    existing.write_text("old", encoding="utf-8")

    def engine(_input_path: Path, out_path: Path) -> EngineOutcome:
        out_path.write_text("new", encoding="utf-8")
        return EngineOutcome(status=ResultStatus.SUCCESS)

    result = convert_single_file(
        input_path, None, ".txt", engine, precheck=None, confirm_overwrite=lambda _p: True
    )
    assert result.status is ResultStatus.SUCCESS
    assert existing.read_text(encoding="utf-8") == "new"


def test_convert_single_file_failure_preserves_existing_output(tmp_path: Path) -> None:
    input_path = tmp_path / "a.md"
    input_path.write_text("# t", encoding="utf-8")
    existing = tmp_path / "a.txt"
    existing.write_text("old", encoding="utf-8")

    def engine(_input_path: Path, out_path: Path) -> EngineOutcome:
        out_path.write_text("partial", encoding="utf-8")
        raise RuntimeError("boom")

    result = convert_single_file(
        input_path, None, ".txt", engine, precheck=None, confirm_overwrite=lambda _p: True
    )
    assert result.status is ResultStatus.FAILURE
    assert existing.read_text(encoding="utf-8") == "old"


def test_precheck_short_circuits_before_conversion(tmp_path: Path) -> None:
    input_path = tmp_path / "a.pdf"
    input_path.write_text("dummy", encoding="utf-8")
    calls = []

    def engine(_input_path: Path, out_path: Path) -> EngineOutcome:
        calls.append(1)
        out_path.write_text("should not run", encoding="utf-8")
        return EngineOutcome(status=ResultStatus.SUCCESS)

    def precheck(_input_path: Path):
        return (ResultStatus.UNSUPPORTED, "비밀번호로 보호된 PDF")

    result = convert_single_file(
        input_path, None, ".md", engine, precheck=precheck, confirm_overwrite=lambda _p: True
    )
    assert result.status is ResultStatus.UNSUPPORTED
    assert result.reason == "비밀번호로 보호된 PDF"
    assert calls == []


def test_convert_batch_isolates_failures_and_summarizes(tmp_path: Path) -> None:
    good = tmp_path / "good.md"
    good.write_text("# ok", encoding="utf-8")
    bad = tmp_path / "bad.md"
    bad.write_text("# bad", encoding="utf-8")

    def engine(in_path: Path, out_path: Path) -> EngineOutcome:
        if in_path.name == "bad.md":
            raise RuntimeError("boom")
        out_path.write_text("ok", encoding="utf-8")
        return EngineOutcome(status=ResultStatus.SUCCESS)

    results, summary = convert_batch([good, bad], None, ".txt", engine, is_folder_mode=True)

    statuses = {r.input_path.name: r.status for r in results}
    assert statuses["good.md"] is ResultStatus.SUCCESS
    assert statuses["bad.md"] is ResultStatus.FAILURE
    assert summary.counts[ResultStatus.SUCCESS] == 1
    assert summary.counts[ResultStatus.FAILURE] == 1


def test_convert_batch_folder_mode_auto_skips_conflict(tmp_path: Path) -> None:
    input_path = tmp_path / "a.md"
    input_path.write_text("# t", encoding="utf-8")
    existing = tmp_path / "a.txt"
    existing.write_text("old", encoding="utf-8")

    def engine(_input_path: Path, out_path: Path) -> EngineOutcome:
        out_path.write_text("new", encoding="utf-8")
        return EngineOutcome(status=ResultStatus.SUCCESS)

    results, summary = convert_batch([input_path], None, ".txt", engine, is_folder_mode=True)

    assert results[0].status is ResultStatus.SKIPPED
    assert existing.read_text(encoding="utf-8") == "old"
    assert summary.counts[ResultStatus.SKIPPED] == 1


def test_batch_summary_format_includes_all_five_states() -> None:
    from core.models import BatchSummary

    summary = BatchSummary.from_results(
        [
            ConversionResult(Path("a"), Path("a.out"), ResultStatus.SUCCESS),
            ConversionResult(Path("b"), Path("b.out"), ResultStatus.WARNING, "경고 사유"),
        ]
    )
    formatted = summary.format()
    for status in ResultStatus:
        assert status.value in formatted
