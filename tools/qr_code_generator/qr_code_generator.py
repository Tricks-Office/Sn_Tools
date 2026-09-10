"""
qr_code_generator.py
텍스트/URL 등을 입력받아 QR 코드 이미지를 생성하고, 미리보기 확인 후 PNG로 저장하는 GUI 도구.

설치: pip install qrcode Pillow
"""

import os
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox

import qrcode
from qrcode.constants import ERROR_CORRECT_H, ERROR_CORRECT_L, ERROR_CORRECT_M, ERROR_CORRECT_Q
from PIL import Image, ImageTk


# ═════════════════════════════════════════════
# QR 코드 생성/저장 로직
# ═════════════════════════════════════════════

LEVELS = ("L", "M", "Q", "H")
_LEVEL_MAP = {
    "L": ERROR_CORRECT_L,
    "M": ERROR_CORRECT_M,
    "Q": ERROR_CORRECT_Q,
    "H": ERROR_CORRECT_H,
}


def build_qr_image(text: str, level: str) -> Image.Image:
    """입력 문자열을 QR 코드 PNG용 PIL 이미지로 변환한다. 용량 초과 시 ValueError."""
    qr = qrcode.QRCode(error_correction=_LEVEL_MAP[level], box_size=6, border=4)
    qr.add_data(text)
    try:
        # fit=True로 버전을 자동 선택하되, 최대 버전(40)을 넘으면 라이브러리 내부에서
        # DataOverflowError 또는 ValueError("Invalid version")로 용량 초과를 알린다.
        qr.make(fit=True)
    except (qrcode.exceptions.DataOverflowError, ValueError):
        raise ValueError(
            f"입력값이 너무 깁니다 (오류 정정 레벨 {level} 기준 QR 코드 최대 용량 초과). "
            "값을 줄이거나 오류 정정 레벨을 낮추세요."
        )
    wrapper = qr.make_image(fill_color="black", back_color="white")
    return wrapper.get_image().convert("RGB")


def save_png_atomic(image: Image.Image, dest_path: str) -> None:
    """지정 경로에 임시 파일로 먼저 저장한 뒤 원자적으로 교체한다.

    저장 도중 오류가 발생해도 기존 파일이 훼손되지 않도록 같은 폴더의 임시 파일에
    쓰고 os.replace로 교체한다.
    """
    dest = Path(dest_path)
    fd, tmp_name = tempfile.mkstemp(prefix=".qr_tmp_", suffix=".png", dir=str(dest.parent))
    os.close(fd)
    try:
        image.save(tmp_name, format="PNG")
        os.replace(tmp_name, dest)
    except Exception:
        try:
            os.remove(tmp_name)
        except OSError:
            pass
        raise


# ═════════════════════════════════════════════
# GUI
# ═════════════════════════════════════════════

class QrCodeGeneratorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("QR 코드 생성기")
        self.root.geometry("640x680")
        self.root.minsize(480, 480)

        self.level_var = tk.StringVar(value="M")
        self.status_var = tk.StringVar(value="대기 중")
        self.match_var = tk.StringVar(value="")

        # 마지막으로 성공적으로 생성된 미리보기의 입력값/레벨("미리보기 기준값").
        # 현재 화면 입력이 이 값과 다르면 저장을 허용하지 않는다.
        self.preview_baseline = None
        self.current_qr_image = None
        self.preview_photo = None

        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 10, "pady": 4}

        frm_input = ttk.LabelFrame(self.root, text="인코딩할 값", padding=8)
        frm_input.pack(fill="x", **pad)
        self.text_entry = tk.Text(frm_input, height=5, wrap="word")
        self.text_entry.pack(fill="x", expand=True)
        self.text_entry.bind("<KeyRelease>", self._update_save_state)
        self.text_entry.bind("<<Paste>>", lambda e: self.root.after(1, self._update_save_state))

        frm_opts = ttk.Frame(self.root)
        frm_opts.pack(fill="x", **pad)
        ttk.Label(frm_opts, text="오류 정정 레벨:").pack(side="left")
        self.level_combo = ttk.Combobox(
            frm_opts, textvariable=self.level_var, values=LEVELS, state="readonly", width=4
        )
        self.level_combo.pack(side="left", padx=(4, 0))
        self.level_combo.bind("<<ComboboxSelected>>", self._update_save_state)

        frm_btns = ttk.Frame(self.root)
        frm_btns.pack(fill="x", **pad)
        ttk.Button(frm_btns, text="생성", command=self._generate).pack(side="left")
        self.save_button = ttk.Button(frm_btns, text="저장", command=self._save, state="disabled")
        self.save_button.pack(side="left", padx=(6, 0))
        ttk.Label(frm_btns, textvariable=self.match_var, foreground="#b45309").pack(
            side="left", padx=(10, 0)
        )

        frm_preview = ttk.LabelFrame(self.root, text="미리보기", padding=8)
        frm_preview.pack(fill="both", expand=True, **pad)
        canvas_frame = ttk.Frame(frm_preview)
        canvas_frame.pack(fill="both", expand=True)
        canvas_frame.rowconfigure(0, weight=1)
        canvas_frame.columnconfigure(0, weight=1)

        self.preview_canvas = tk.Canvas(canvas_frame, background="white")
        vsb = ttk.Scrollbar(canvas_frame, orient="vertical", command=self.preview_canvas.yview)
        hsb = ttk.Scrollbar(canvas_frame, orient="horizontal", command=self.preview_canvas.xview)
        self.preview_canvas.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.preview_canvas.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        ttk.Label(self.root, textvariable=self.status_var, anchor="w").pack(fill="x", **pad)

    # ── 입력 상태 ──────────────────────────────

    def _current_input(self):
        text = self.text_entry.get("1.0", "end-1c")
        level = self.level_var.get()
        return text, level

    def _is_match(self) -> bool:
        if self.preview_baseline is None:
            return False
        text, level = self._current_input()
        return text == self.preview_baseline["text"] and level == self.preview_baseline["level"]

    def _update_save_state(self, event=None):
        match = self._is_match()
        can_save = match and self.current_qr_image is not None
        self.save_button.config(state="normal" if can_save else "disabled")
        if self.preview_baseline is None:
            self.match_var.set("")
        elif match:
            self.match_var.set("저장 가능 (미리보기와 일치)")
        else:
            self.match_var.set("⚠ 입력이 변경됨 - 다시 생성해야 저장할 수 있습니다")

    # ── 생성 ──────────────────────────────────

    def _generate(self):
        text, level = self._current_input()

        if not text.strip():
            self._invalidate_baseline("입력값이 비어 있습니다. 값을 입력한 후 생성하세요.")
            return

        try:
            image = build_qr_image(text, level)
        except ValueError as e:
            self._invalidate_baseline(str(e))
            return

        self.current_qr_image = image
        self.preview_baseline = {"text": text, "level": level}
        self._render_preview(image)
        self._update_save_state()
        self.status_var.set("생성 완료")

    def _invalidate_baseline(self, message: str):
        # 이전 미리보기 이미지는 화면에 그대로 남기되(참고용), 기준값을 무효화하여
        # 저장 버튼은 비활성 상태로 유지한다.
        self.preview_baseline = None
        self._update_save_state()
        self.status_var.set(f"오류: {message}")
        messagebox.showerror("오류", message)

    def _render_preview(self, image: Image.Image):
        self.preview_photo = ImageTk.PhotoImage(image)
        self.preview_canvas.delete("all")
        self.preview_canvas.create_image(0, 0, anchor="nw", image=self.preview_photo)
        self.preview_canvas.configure(scrollregion=(0, 0, image.width, image.height))

    # ── 저장 ──────────────────────────────────

    def _save(self):
        if not self._is_match() or self.current_qr_image is None:
            messagebox.showwarning("경고", "미리보기가 현재 입력과 다릅니다. 먼저 다시 생성하세요.")
            self._update_save_state()
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG 이미지", "*.png")],
            confirmoverwrite=False,  # PRD: 기존 파일은 별도 확인 없이 교체
        )
        if not path:
            return  # 취소 시 아무 것도 변경하지 않음

        # defaultextension은 확장자 없는 이름에만 적용되므로, 사용자가 다른 확장자를
        # 직접 입력해도 최종 파일은 항상 .png로 고정한다(PRD §2 확장자 PNG 고정).
        path_obj = Path(path)
        if path_obj.suffix.lower() != ".png":
            path_obj = path_obj.with_suffix(".png")
            path = str(path_obj)

        try:
            save_png_atomic(self.current_qr_image, path)
        except Exception as e:
            self.status_var.set(f"저장 실패: {e}")
            messagebox.showerror("오류", f"저장 실패: {e}")
            return

        self.status_var.set(f"저장 완료: {path}")
        messagebox.showinfo("완료", f"저장 완료!\n{path}")


if __name__ == "__main__":
    root = tk.Tk()
    app = QrCodeGeneratorApp(root)
    root.mainloop()
