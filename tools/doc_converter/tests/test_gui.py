"""GUI 계층 테스트: 입력 검증, 빈 폴더 안내, 출력 충돌 대화상자, 오류 후 재사용.

`manual_test_checklist.md`에 수동 확인으로 남아 있던 "개별 모드 덮어쓰기 대화상자
동작"과 "폴더 모드 배치 요약 표시"는 여기서 자동화한다(대화상자는 monkeypatch로
무음 처리해 테스트가 멈추지 않게 한다).
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from typing import Dict, List, Tuple

import pytest

from gui.app import DIRECTIONS, ConversionTab


@pytest.fixture
def silence_messagebox(monkeypatch: pytest.MonkeyPatch) -> Dict[str, List[Tuple[str, str]]]:
    """테스트 중 모달 대화상자가 실제로 뜨지 않도록 무음 처리하고 호출 내역을 기록한다."""
    calls: Dict[str, List[Tuple[str, str]]] = {"error": [], "askyesno": []}

    def fake_showerror(title: str, message: str) -> None:
        calls["error"].append((title, message))

    def fake_askyesno(title: str, message: str) -> bool:
        calls["askyesno"].append((title, message))
        return False

    monkeypatch.setattr("gui.app.messagebox.showerror", fake_showerror)
    monkeypatch.setattr("gui.app.messagebox.askyesno", fake_askyesno)
    return calls


@pytest.fixture(scope="session")
def tk_root():
    """Tk 루트 인터프리터를 세션당 하나만 생성한다.

    `tk.Tk()`는 매번 새 Tcl 인터프리터를 초기화하는데, 이를 테스트마다
    반복 생성/파괴하면 이 환경에서 간헐적으로 `invalid command name
    "tcl_findLibrary"` 같은 Tcl 전역 상태 오류가 발생해 테스트가 흔들린다.
    루트는 세션 동안 하나만 유지하고, 각 테스트는 그 자식 위젯(ConversionTab)만
    만들고 파괴한다.
    """
    root = tk.Tk()
    root.withdraw()
    yield root
    root.destroy()


@pytest.fixture
def md_to_docx_tab(tk_root: tk.Tk):
    config = dict(next(c for c in DIRECTIONS if c["key"] == "md_to_docx"))
    tab = ConversionTab(tk_root, config)
    try:
        yield tab
    finally:
        tab.destroy()


def _log_text(tab: ConversionTab) -> str:
    return tab.log_text.get("1.0", "end")


def test_empty_folder_shows_no_target_message_and_zero_summary(
    tmp_path: Path, md_to_docx_tab: ConversionTab, silence_messagebox
) -> None:
    md_to_docx_tab.mode_var.set("folder")
    md_to_docx_tab.input_var.set(str(tmp_path))

    md_to_docx_tab._run()

    assert "처리 대상 없음" in _log_text(md_to_docx_tab)
    for status_label in ("성공", "경고", "실패", "건너뜀", "미지원"):
        assert f"{status_label} 0" in md_to_docx_tab.summary_var.get()
    assert not silence_messagebox["error"]


def test_nonexistent_folder_shows_error_without_crashing(
    tmp_path: Path, md_to_docx_tab: ConversionTab, silence_messagebox
) -> None:
    md_to_docx_tab.mode_var.set("folder")
    md_to_docx_tab.input_var.set(str(tmp_path / "does_not_exist"))

    md_to_docx_tab._run()  # 예외 없이 끝나야 한다

    assert silence_messagebox["error"]


def test_wrong_extension_file_is_rejected_before_conversion(
    tmp_path: Path, md_to_docx_tab: ConversionTab, silence_messagebox
) -> None:
    wrong = tmp_path / "input.txt"
    wrong.write_text("hello", encoding="utf-8")

    md_to_docx_tab.mode_var.set("file")
    md_to_docx_tab.input_var.set(str(wrong))

    md_to_docx_tab._run()

    assert silence_messagebox["error"]
    assert not (tmp_path / "input.docx").exists()


def test_folder_mode_batch_summary_reflects_results(
    tmp_path: Path, md_to_docx_tab: ConversionTab, silence_messagebox
) -> None:
    (tmp_path / "a.md").write_text("# a", encoding="utf-8")
    (tmp_path / "b.md").write_text("# b", encoding="utf-8")

    md_to_docx_tab.mode_var.set("folder")
    md_to_docx_tab.input_var.set(str(tmp_path))

    md_to_docx_tab._run()

    assert "성공 2" in md_to_docx_tab.summary_var.get()
    assert (tmp_path / "a.docx").exists()
    assert (tmp_path / "b.docx").exists()


def test_individual_mode_conflict_invokes_confirmation_dialog(
    tmp_path: Path, md_to_docx_tab: ConversionTab, silence_messagebox
) -> None:
    input_path = tmp_path / "a.md"
    input_path.write_text("# a", encoding="utf-8")
    existing_output = tmp_path / "a.docx"
    existing_output.write_bytes(b"not a real docx")

    md_to_docx_tab.mode_var.set("file")
    md_to_docx_tab.input_var.set(str(input_path))

    md_to_docx_tab._run()

    # 사용자가 확인 대화상자에서 "아니오"를 선택한 것으로 대역 처리했으므로 건너뜀으로 기록되고
    # 기존 파일은 그대로 남아야 한다.
    assert silence_messagebox["askyesno"]
    assert "건너뜀" in _log_text(md_to_docx_tab)
    assert existing_output.read_bytes() == b"not a real docx"


def test_gui_continues_after_failure_with_next_conversion(
    tmp_path: Path, md_to_docx_tab: ConversionTab, silence_messagebox
) -> None:
    bad = tmp_path / "bad.md"
    bad.write_bytes(b"\xff\xfe# broken")

    md_to_docx_tab.mode_var.set("file")
    md_to_docx_tab.input_var.set(str(bad))
    md_to_docx_tab._run()

    assert "실패" in _log_text(md_to_docx_tab)

    good = tmp_path / "good.md"
    good.write_text("# ok", encoding="utf-8")
    md_to_docx_tab.input_var.set(str(good))
    md_to_docx_tab._run()

    assert (tmp_path / "good.docx").exists()
    assert "성공" in _log_text(md_to_docx_tab)
