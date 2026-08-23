"""
Batch BPM Detector - 폴더 내 MP3 파일의 BPM을 일괄 감지하여 CSV로 저장
설치: pip install librosa numpy
"""

import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import csv
import time

import librosa


class BatchBPMDetectorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Batch BPM Detector")
        self.root.geometry("700x520")
        self.root.resizable(True, True)

        self.folder_path = tk.StringVar()
        self.status_var = tk.StringVar(value="대기 중")
        self.results = []
        self.running = False

        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 10, "pady": 4}

        # --- 폴더 선택 ---
        frm_folder = ttk.LabelFrame(self.root, text="MP3 폴더 선택", padding=8)
        frm_folder.pack(fill="x", **pad)

        ttk.Entry(frm_folder, textvariable=self.folder_path, width=60).pack(side="left", padx=(0, 5), fill="x", expand=True)
        ttk.Button(frm_folder, text="찾아보기", command=self._browse_folder).pack(side="left")

        # --- 버튼 ---
        frm_btn = ttk.Frame(self.root)
        frm_btn.pack(fill="x", **pad)
        ttk.Button(frm_btn, text="▶  BPM 감지 시작", command=self._run).pack(side="left")
        ttk.Button(frm_btn, text="CSV 저장", command=self._save_csv).pack(side="left", padx=10)

        # --- 결과 테이블 ---
        frm_table = ttk.LabelFrame(self.root, text="결과", padding=8)
        frm_table.pack(fill="both", expand=True, **pad)

        cols = ("no", "filename", "bpm", "duration")
        self.tree = ttk.Treeview(frm_table, columns=cols, show="headings", height=15)
        self.tree.heading("no", text="#")
        self.tree.heading("filename", text="파일명")
        self.tree.heading("bpm", text="BPM")
        self.tree.heading("duration", text="길이 (초)")
        self.tree.column("no", width=40, anchor="center")
        self.tree.column("filename", width=360)
        self.tree.column("bpm", width=80, anchor="center")
        self.tree.column("duration", width=80, anchor="center")

        scrollbar = ttk.Scrollbar(frm_table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # --- 상태 ---
        frm_status = ttk.Frame(self.root)
        frm_status.pack(fill="x", **pad)
        self.progress = ttk.Progressbar(frm_status, mode="determinate")
        self.progress.pack(fill="x", pady=(0, 4))
        ttk.Label(frm_status, textvariable=self.status_var).pack(anchor="w")

    def _browse_folder(self):
        path = filedialog.askdirectory()
        if path:
            self.folder_path.set(path)

    def _run(self):
        folder = self.folder_path.get()
        if not folder or not Path(folder).is_dir():
            messagebox.showwarning("경고", "폴더를 먼저 선택하세요.")
            return
        if self.running:
            return

        mp3_files = sorted(Path(folder).glob("*.mp3"))
        if not mp3_files:
            messagebox.showinfo("알림", "선택한 폴더에 MP3 파일이 없습니다.")
            return

        self.running = True
        self.results.clear()
        for row in self.tree.get_children():
            self.tree.delete(row)
        self.progress["value"] = 0

        threading.Thread(target=self._detect_thread, args=(mp3_files,), daemon=True).start()

    def _detect_thread(self, files):
        total = len(files)
        for i, fp in enumerate(files):
            self.status_var.set(f"감지 중 ({i+1}/{total}): {fp.name}")
            try:
                y, sr = librosa.load(str(fp), sr=None, mono=True)
                duration = round(len(y) / sr, 1)
                tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
                if hasattr(tempo, '__len__'):
                    tempo = float(tempo[0])
                bpm = round(tempo, 2)
            except Exception as e:
                bpm = f"오류: {e}"
                duration = "-"

            row = (i + 1, fp.name, bpm, duration)
            self.results.append(row)
            self.root.after(0, lambda r=row: self.tree.insert("", "end", values=r))
            self.root.after(0, lambda v=(i + 1) / total * 100: self.progress.configure(value=v))

        self.running = False
        self.status_var.set(f"✅ 완료: {total}개 파일 분석됨")

    def _save_csv(self):
        if not self.results:
            messagebox.showinfo("알림", "먼저 BPM 감지를 실행하세요.")
            return

        folder = self.folder_path.get()
        default_name = Path(folder).name + "_bpm_results.csv"
        path = filedialog.asksaveasfilename(
            initialdir=folder,
            initialfile=default_name,
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")]
        )
        if not path:
            return

        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["#", "파일명", "BPM", "길이(초)"])
            writer.writerows(self.results)

        self.status_var.set(f"CSV 저장 완료: {path}")
        messagebox.showinfo("완료", f"CSV 저장 완료!\n{path}")


if __name__ == "__main__":
    root = tk.Tk()
    app = BatchBPMDetectorApp(root)
    root.mainloop()
