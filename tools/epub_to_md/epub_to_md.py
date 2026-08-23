"""
epub_to_md.py
EPUB 전자책의 텍스트 내용만 추출하여 Markdown(.md) 파일로 변환하는 GUI 도구.
이미지 등 미디어는 무시하고 제목(h1~h6)/문단/목록 수준의 텍스트만 변환한다.

설치: pip install ebooklib beautifulsoup4
"""

import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from pathlib import Path

import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup


# ═════════════════════════════════════════════
# EPUB → Markdown 변환 로직
# ═════════════════════════════════════════════

_BLOCK_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6", "p", "li")
_SKIP_TAGS = ("script", "style")


def _add_toc_entry(node, mapping: dict) -> None:
    href = getattr(node, "href", None)
    title = getattr(node, "title", None)
    if not href or not title:
        return
    file_name = href.split("#")[0]
    if file_name not in mapping:
        mapping[file_name] = title.strip()


def _flatten_toc(entries, mapping: dict) -> None:
    """book.toc(중첩된 Link/Section 구조)를 순회하며 {파일명: 챕터 제목} 매핑을 만든다."""
    for entry in entries:
        if isinstance(entry, tuple):
            node, children = entry
            _add_toc_entry(node, mapping)
            _flatten_toc(children, mapping)
        else:
            _add_toc_entry(entry, mapping)


def _html_to_markdown(html: str) -> str:
    """챕터 HTML에서 제목/문단/목록 텍스트만 뽑아 마크다운으로 변환한다. 이미지 등은 무시."""
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(_SKIP_TAGS):
        tag.decompose()

    lines = []
    for el in soup.find_all(_BLOCK_TAGS):
        text = " ".join(el.get_text(" ", strip=True).split())
        if not text:
            continue
        if el.name[0] == "h" and el.name[1:].isdigit():
            level = min(int(el.name[1]), 6)
            lines.append(f"{'#' * level} {text}")
        elif el.name == "li":
            lines.append(f"- {text}")
        else:  # p
            lines.append(text)

    return "\n\n".join(lines)


def convert_epub_to_md(epub_path: str, md_path: str, log_callback=None) -> str:
    """EPUB -> Markdown 변환. 결과 마크다운 텍스트를 md_path에 저장하고 반환한다."""
    log = log_callback or print

    log(f"[변환] EPUB 로딩: {Path(epub_path).name}")
    try:
        book = epub.read_epub(epub_path)
    except Exception as e:
        raise RuntimeError(f"EPUB 파일을 열 수 없습니다: {e}")

    toc_map = {}
    try:
        _flatten_toc(book.toc, toc_map)
    except Exception as e:
        log(f"[변환] ⚠️ 목차(TOC) 파싱 실패, 챕터 제목 없이 진행합니다: {e}")

    spine_ids = [idref for idref, _linear in book.spine]
    log(f"[변환] 총 {len(spine_ids)}개 스파인 항목 발견")

    chapters_md = []
    ok_count, fail_count = 0, 0

    for i, idref in enumerate(spine_ids, start=1):
        item = book.get_item_with_id(idref)
        if item is None or item.get_type() != ebooklib.ITEM_DOCUMENT:
            continue
        if isinstance(item, epub.EpubNav):
            # EPUB3 목차 페이지(nav.xhtml)는 TOC 링크를 다시 나열할 뿐인 내비게이션
            # 문서라서 본문 텍스트로 취급하지 않는다.
            continue

        file_name = item.get_name()
        log(f"[변환] ({i}/{len(spine_ids)}) 처리 중: {file_name}")

        try:
            html = item.get_content().decode("utf-8", errors="replace")
            body_md = _html_to_markdown(html)
        except Exception as e:
            fail_count += 1
            log(f"[변환] ❌ 챕터 파싱 실패 ({file_name}): {e} — 건너뜁니다")
            continue

        if not body_md:
            continue

        title = toc_map.get(file_name)
        chapters_md.append(f"## {title}\n\n{body_md}" if title else body_md)
        ok_count += 1

    if ok_count == 0:
        raise RuntimeError("EPUB에서 추출할 수 있는 텍스트를 찾지 못했습니다.")

    result = "\n\n".join(chapters_md) + "\n"
    Path(md_path).write_text(result, encoding="utf-8")

    log(f"[변환] 완료: {ok_count}개 챕터 성공, {fail_count}개 실패 → {md_path}")
    return result


# ═════════════════════════════════════════════
# GUI
# ═════════════════════════════════════════════

class EpubToMdApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("EPUB → Markdown 변환기")
        self.root.geometry("640x520")
        self.root.minsize(560, 440)

        self.epub_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.status_var = tk.StringVar(value="대기 중")
        self.running = False

        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 10, "pady": 4}

        frm_in = ttk.LabelFrame(self.root, text="EPUB 파일", padding=8)
        frm_in.pack(fill="x", **pad)
        ttk.Entry(frm_in, textvariable=self.epub_path).pack(
            side="left", padx=(0, 5), fill="x", expand=True)
        ttk.Button(frm_in, text="찾아보기", command=self._browse_input).pack(side="left")

        frm_out = ttk.LabelFrame(self.root, text="출력 위치 (.md)", padding=8)
        frm_out.pack(fill="x", **pad)
        ttk.Entry(frm_out, textvariable=self.output_path).pack(
            side="left", padx=(0, 5), fill="x", expand=True)
        ttk.Button(frm_out, text="저장 위치", command=self._browse_output).pack(side="left")

        ttk.Button(self.root, text="▶  변환 시작", command=self._run).pack(pady=8)

        frm_log = ttk.LabelFrame(self.root, text="로그", padding=8)
        frm_log.pack(fill="both", expand=True, **pad)
        self.log_text = scrolledtext.ScrolledText(
            frm_log, height=16, state="disabled", wrap="word")
        self.log_text.pack(fill="both", expand=True)

        frm_status = ttk.Frame(self.root)
        frm_status.pack(fill="x", **pad)
        self.progress = ttk.Progressbar(frm_status, mode="indeterminate")
        self.progress.pack(fill="x", pady=(0, 4))
        ttk.Label(frm_status, textvariable=self.status_var).pack(anchor="w")

    def _browse_input(self):
        path = filedialog.askopenfilename(
            filetypes=[("EPUB 파일", "*.epub"), ("모든 파일", "*.*")])
        if path:
            self.epub_path.set(path)
            self.output_path.set(str(Path(path).with_suffix(".md")))

    def _browse_output(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".md", filetypes=[("Markdown", "*.md")])
        if path:
            self.output_path.set(path)

    def _run(self):
        if self.running:
            return

        epub_path = self.epub_path.get().strip()
        output_path = self.output_path.get().strip()

        if not epub_path or not Path(epub_path).exists():
            messagebox.showwarning("경고", "EPUB 파일을 먼저 선택하세요.")
            return
        if not output_path:
            messagebox.showwarning("경고", "출력 경로를 지정하세요.")
            return

        self.running = True
        self._clear_log()
        self.progress.start(12)
        self.status_var.set("변환 중...")
        threading.Thread(
            target=self._convert_thread, args=(epub_path, output_path), daemon=True
        ).start()

    def _convert_thread(self, epub_path, output_path):
        try:
            convert_epub_to_md(epub_path, output_path, self._log)
            self.root.after(0, lambda: self._on_done(output_path))
        except Exception as e:
            self.root.after(0, lambda: self._on_error(str(e)))

    def _on_done(self, output_path):
        self.running = False
        self.progress.stop()
        self.status_var.set(f"완료: {output_path}")
        messagebox.showinfo("완료", f"변환 완료!\n{output_path}")

    def _on_error(self, message):
        self.running = False
        self.progress.stop()
        self.status_var.set(f"오류: {message}")
        messagebox.showerror("오류", message)

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.configure(state="disabled")

    def _log(self, message: str):
        def _append():
            self.log_text.configure(state="normal")
            self.log_text.insert(tk.END, message + "\n")
            self.log_text.see(tk.END)
            self.log_text.configure(state="disabled")
        self.root.after(0, _append)


if __name__ == "__main__":
    root = tk.Tk()
    app = EpubToMdApp(root)
    root.mainloop()
