"""doc_converter GUI (SRS FR-1, FR-7~FR-9, FR-49~FR-50).

GUI는 얇은 레이어로 두고, 실제 변환·판정 로직은 core/ 패키지의 Tkinter에
의존하지 않는 함수들이 담당한다(Implementation Plan Phase 0).
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any, Dict, List, Optional

from core.docx_to_md import convert as docx_to_md_convert
from core.docx_to_md import precheck as docx_to_md_precheck
from core.file_discovery import list_target_files
from core.md_to_docx import convert as md_to_docx_convert
from core.md_to_pdf import convert as md_to_pdf_convert
from core.models import BatchSummary, ResultStatus
from core.pdf_to_md import convert as pdf_to_md_convert
from core.pdf_to_md import precheck as pdf_to_md_precheck
from core.pipeline import convert_batch

# 방향별 설정. PRD 1장의 4가지 변환 방향 순서(PDF→md / md→PDF / docx→md / md→docx)를
# 그대로 탭 순서로 사용한다. Implementation Plan Phase별로 하나씩 활성화했다
# (Phase 0: md→docx, Phase 1: md→PDF, Phase 2: docx→md, Phase 3: PDF→md).
DIRECTIONS: List[Dict[str, Any]] = [
    {
        "key": "pdf_to_md",
        "label": "PDF → md",
        "input_ext": ".pdf",
        "output_ext": ".md",
        "engine": pdf_to_md_convert,
        "precheck": pdf_to_md_precheck,
        "enabled": True,
    },
    {
        "key": "md_to_pdf",
        "label": "md → PDF",
        "input_ext": ".md",
        "output_ext": ".pdf",
        "engine": md_to_pdf_convert,
        "precheck": None,
        "enabled": True,
    },
    {
        "key": "docx_to_md",
        "label": "docx → md",
        "input_ext": ".docx",
        "output_ext": ".md",
        "engine": docx_to_md_convert,
        "precheck": docx_to_md_precheck,
        "enabled": True,
    },
    {
        "key": "md_to_docx",
        "label": "md → docx",
        "input_ext": ".md",
        "output_ext": ".docx",
        "engine": md_to_docx_convert,
        "precheck": None,
        "enabled": True,
    },
]


class ConversionTab(ttk.Frame):
    def __init__(self, parent: ttk.Notebook, config: Dict[str, Any]) -> None:
        super().__init__(parent, padding=10)
        self.config_ = config
        self.mode_var = tk.StringVar(value="file")
        self.input_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.summary_var = tk.StringVar(value="")

        self._build_widgets()
        if not config["enabled"]:
            self._disable_all()

    def _build_widgets(self) -> None:
        ttk.Label(self, text=self.config_["label"], font=("", 12, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w"
        )

        if not self.config_["enabled"]:
            ttk.Label(self, text="구현 예정입니다.", foreground="gray").grid(
                row=1, column=0, columnspan=3, sticky="w", pady=(4, 10)
            )

        mode_frame = ttk.Frame(self)
        mode_frame.grid(row=2, column=0, columnspan=3, sticky="w", pady=4)
        ttk.Radiobutton(mode_frame, text="개별 파일", variable=self.mode_var, value="file").pack(side="left")
        ttk.Radiobutton(mode_frame, text="폴더", variable=self.mode_var, value="folder").pack(
            side="left", padx=(10, 0)
        )

        ttk.Label(self, text="입력 경로").grid(row=3, column=0, sticky="w")
        ttk.Entry(self, textvariable=self.input_var, width=50).grid(row=3, column=1, sticky="we")
        ttk.Button(self, text="찾아보기", command=self._browse_input).grid(row=3, column=2, padx=(4, 0))

        ttk.Label(self, text="출력 경로(선택)").grid(row=4, column=0, sticky="w")
        ttk.Entry(self, textvariable=self.output_var, width=50).grid(row=4, column=1, sticky="we")
        ttk.Button(self, text="찾아보기", command=self._browse_output).grid(row=4, column=2, padx=(4, 0))

        ttk.Button(self, text="변환 실행", command=self._run).grid(row=5, column=0, pady=8, sticky="w")
        ttk.Label(self, textvariable=self.summary_var).grid(row=5, column=1, columnspan=2, sticky="w")

        self.log_text = tk.Text(self, height=14, width=80, state="disabled")
        self.log_text.grid(row=6, column=0, columnspan=3, sticky="nsew", pady=(8, 0))

        self.columnconfigure(1, weight=1)
        self.rowconfigure(6, weight=1)

    def _disable_all(self) -> None:
        for child in self.winfo_children():
            self._disable_recursive(child)

    def _disable_recursive(self, widget: tk.Widget) -> None:
        try:
            widget.state(["disabled"])  # type: ignore[attr-defined]
        except Exception:
            try:
                widget.configure(state="disabled")  # type: ignore[call-arg]
            except Exception:
                pass
        for child in widget.winfo_children():
            self._disable_recursive(child)

    def _browse_input(self) -> None:
        if self.mode_var.get() == "file":
            ext = self.config_["input_ext"]
            path = filedialog.askopenfilename(filetypes=[(ext, f"*{ext}")])
        else:
            path = filedialog.askdirectory()
        if path:
            self.input_var.set(path)

    def _browse_output(self) -> None:
        path = filedialog.askdirectory()
        if path:
            self.output_var.set(path)

    def _log(self, message: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.configure(state="disabled")
        self.log_text.see("end")

    def _confirm_individual(self, output_path: Path) -> bool:
        return messagebox.askyesno(
            "덮어쓰기 확인",
            f"'{output_path.name}' 파일이 이미 존재합니다. 덮어쓸까요?",
        )

    def _validate_before_run(
        self, input_path: Path, output_dir: Optional[Path], is_folder_mode: bool
    ) -> Optional[str]:
        """실행 전 입력/출력 경로를 검증한다(SRS 5.1). 문제가 있으면 오류
        메시지를, 없으면 None을 반환한다."""
        if is_folder_mode:
            if not input_path.is_dir():
                return f"'{input_path}' 폴더를 찾을 수 없습니다."
        else:
            if not input_path.is_file():
                return f"'{input_path}' 파일을 찾을 수 없습니다."
            expected_ext = self.config_["input_ext"].lower()
            if input_path.suffix.lower() != expected_ext:
                return f"입력 파일은 {self.config_['input_ext']} 확장자여야 합니다."
        if output_dir is not None and not output_dir.is_dir():
            return f"출력 폴더 '{output_dir}'를 찾을 수 없습니다."
        return None

    def _run(self) -> None:
        input_str = self.input_var.get().strip()
        if not input_str:
            messagebox.showerror("오류", "입력 경로를 선택하세요.")
            return
        input_path = Path(input_str)
        output_str = self.output_var.get().strip()
        output_dir: Optional[Path] = Path(output_str) if output_str else None

        is_folder_mode = self.mode_var.get() == "folder"

        validation_error = self._validate_before_run(input_path, output_dir, is_folder_mode)
        if validation_error:
            messagebox.showerror("오류", validation_error)
            return

        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self.summary_var.set("")

        if is_folder_mode:
            targets = list_target_files(input_path, self.config_["input_ext"])
            if not targets:
                self._log("처리 대상 없음")
                self.summary_var.set(BatchSummary.from_results([]).format())
                return
            confirm = lambda _path: False  # noqa: E731 - 폴더 모드 기본 정책(FR-50)
        else:
            targets = [input_path]
            confirm = self._confirm_individual

        results, summary = convert_batch(
            targets,
            output_dir,
            self.config_["output_ext"],
            self.config_["engine"],
            precheck=self.config_["precheck"],
            confirm_overwrite=confirm,
            is_folder_mode=is_folder_mode,
        )

        for result in results:
            reason_part = f" - {result.reason}" if result.reason else ""
            self._log(f"[{result.status.value}] {result.input_path.name}{reason_part}")

        if is_folder_mode:
            self.summary_var.set(summary.format())
        elif results[0].status is ResultStatus.FAILURE:
            messagebox.showerror("변환 실패", results[0].reason or "알 수 없는 오류")


def build_app() -> tk.Tk:
    root = tk.Tk()
    root.title("doc_converter")
    root.geometry("760x600")

    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True)

    for config in DIRECTIONS:
        tab = ConversionTab(notebook, config)
        notebook.add(tab, text=config["label"])

    return root


def main() -> None:
    root = build_app()
    root.mainloop()


if __name__ == "__main__":
    main()
