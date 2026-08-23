"""
live_bpm_monitor.py
시스템에서 현재 재생 중인 오디오를 다운로드 없이 실시간으로 캡처해 BPM을 모니터링하는
GUI 도구. Windows WASAPI 루프백(soundcard)으로 기본 재생 장치의 소리를 읽어 지정한
주기(기본 12초) 단위로 BPM을 추정하고, 목표 BPM(러닝용 180/90 등) 대비 오차와
이력 꺾은선 그래프를 보여준다.

설치: pip install soundcard librosa numpy
"""

import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox

import numpy as np
import soundcard as sc
import librosa


# ═════════════════════════════════════════════
# 전역 설정
# ═════════════════════════════════════════════
DEFAULT_TARGET_BPM = 180
DEFAULT_PERIOD_SEC = 12
DEFAULT_SAMPLERATE = 44100
CHUNK_SEC = 0.5              # Stop 버튼 반응성을 위해 이 단위로 나눠서 녹음
SILENCE_RMS_THRESHOLD = 0.001
MAX_HISTORY_POINTS = 60


# ═════════════════════════════════════════════
# 오디오 캡처 / BPM 분석
# ═════════════════════════════════════════════

def list_playback_devices() -> list:
    """루프백 캡처가 가능한 재생 장치 이름 목록을 반환."""
    return [spk.name for spk in sc.all_speakers()]


def analyze_bpm(mono: np.ndarray, samplerate: int = DEFAULT_SAMPLERATE):
    """모노 오디오 구간의 RMS와 BPM을 계산. 무음으로 판단되면 bpm=None을 반환."""
    rms = float(np.sqrt(np.mean(mono ** 2))) if len(mono) else 0.0
    if rms < SILENCE_RMS_THRESHOLD:
        return rms, None

    tempo, _ = librosa.beat.beat_track(y=mono, sr=samplerate)
    if hasattr(tempo, "__len__"):
        tempo = float(tempo[0])
    return rms, round(float(tempo), 1)


def run_capture_loop(device_name: str, period_sec: float, stop_event: threading.Event,
                      on_result, on_error, samplerate: int = DEFAULT_SAMPLERATE):
    """중지 신호가 올 때까지 반복해서 period_sec만큼 녹음 -> 분석 -> on_result 콜백.

    CHUNK_SEC 단위로 나눠 녹음하면서 매 청크마다 stop_event를 확인하므로,
    최대 CHUNK_SEC 지연 내로 중지 버튼에 반응한다.
    """
    try:
        mic = sc.get_microphone(id=device_name, include_loopback=True)
    except Exception as e:
        on_error(f"캡처 장치를 찾을 수 없습니다: {e}")
        return

    chunk_frames = max(1, int(samplerate * CHUNK_SEC))
    target_frames = int(samplerate * period_sec)

    try:
        with mic.recorder(samplerate=samplerate) as rec:
            while not stop_event.is_set():
                collected = []
                total = 0
                while total < target_frames and not stop_event.is_set():
                    n = min(chunk_frames, target_frames - total)
                    data = rec.record(numframes=n)
                    collected.append(data)
                    total += len(data)

                if stop_event.is_set() or not collected:
                    break

                segment = np.concatenate(collected, axis=0).mean(axis=1)
                rms, bpm = analyze_bpm(segment, samplerate)
                on_result(rms, bpm)
    except Exception as e:
        on_error(f"오디오 캡처 중 오류가 발생했습니다: {e}")


# ═════════════════════════════════════════════
# GUI
# ═════════════════════════════════════════════

class LiveBpmMonitorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("실시간 BPM 모니터")
        self.root.geometry("640x700")
        self.root.minsize(560, 560)

        self.devices = list_playback_devices()
        try:
            default_device = sc.default_speaker().name
        except Exception:
            default_device = self.devices[0] if self.devices else ""

        self.target_bpm = tk.DoubleVar(value=DEFAULT_TARGET_BPM)
        self.device_var = tk.StringVar(value=default_device)
        self.period_var = tk.IntVar(value=DEFAULT_PERIOD_SEC)
        self.current_bpm_var = tk.StringVar(value="--")
        self.diff_var = tk.StringVar(value="")
        self.status_var = tk.StringVar(value="대기 중")

        self.history = []          # [(순번, bpm), ...] 무음 구간은 추가하지 않음
        self.next_index = 0
        self.stop_event = threading.Event()
        self.worker = None
        self.running = False

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── UI 구성 ──
    def _build_ui(self):
        pad = {"padx": 10, "pady": 4}

        frm_opt = ttk.LabelFrame(self.root, text="설정", padding=8)
        frm_opt.pack(fill="x", **pad)

        row1 = ttk.Frame(frm_opt)
        row1.pack(fill="x", pady=2)
        ttk.Label(row1, text="목표 BPM:").pack(side="left")
        ttk.Radiobutton(row1, text="180 (러닝)", variable=self.target_bpm, value=180
                         ).pack(side="left", padx=(5, 0))
        ttk.Radiobutton(row1, text="90 (러닝)", variable=self.target_bpm, value=90
                         ).pack(side="left", padx=5)
        ttk.Label(row1, text="직접 입력:").pack(side="left", padx=(10, 0))
        ttk.Entry(row1, textvariable=self.target_bpm, width=7).pack(side="left", padx=5)

        row2 = ttk.Frame(frm_opt)
        row2.pack(fill="x", pady=2)
        ttk.Label(row2, text="캡처 장치:").pack(side="left")
        ttk.Combobox(row2, textvariable=self.device_var, values=self.devices,
                     state="readonly", width=32).pack(side="left", padx=5)

        row3 = ttk.Frame(frm_opt)
        row3.pack(fill="x", pady=2)
        ttk.Label(row3, text="분석 주기(초):").pack(side="left")
        ttk.Spinbox(row3, from_=4, to=60, textvariable=self.period_var, width=5
                    ).pack(side="left", padx=5)
        ttk.Label(row3, text="— 이 간격마다 소리를 끊어서 BPM을 분석하고 그래프에 점을 찍음",
                  foreground="gray").pack(side="left")

        frm_btn = ttk.Frame(self.root)
        frm_btn.pack(fill="x", **pad)
        self.start_btn = ttk.Button(frm_btn, text="▶  감지 시작", command=self._start)
        self.start_btn.pack(side="left")
        self.stop_btn = ttk.Button(frm_btn, text="■  중지", command=self._stop,
                                    state="disabled")
        self.stop_btn.pack(side="left", padx=8)

        frm_gauge = ttk.LabelFrame(self.root, text="현재 BPM", padding=10)
        frm_gauge.pack(fill="x", **pad)
        ttk.Label(frm_gauge, textvariable=self.current_bpm_var,
                  font=("맑은 고딕", 32, "bold")).pack(side="left", padx=10)
        ttk.Label(frm_gauge, textvariable=self.diff_var,
                  font=("맑은 고딕", 12)).pack(side="left", padx=10)

        frm_graph = ttk.LabelFrame(self.root, text="BPM 이력 (무음 구간 제외)", padding=8)
        frm_graph.pack(fill="both", expand=True, **pad)
        self.canvas = tk.Canvas(frm_graph, bg="white", height=260, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self._redraw_graph())

        frm_status = ttk.Frame(self.root)
        frm_status.pack(fill="x", **pad)
        ttk.Label(frm_status, textvariable=self.status_var).pack(anchor="w")

    # ── 시작/중지 ──
    def _start(self):
        if self.running:
            return
        if not self.device_var.get():
            messagebox.showwarning("경고", "캡처 장치를 선택하세요.")
            return
        try:
            period = float(self.period_var.get())
            if period <= 0:
                raise ValueError("period must be positive")
        except (tk.TclError, ValueError):
            messagebox.showwarning("경고", "분석 주기는 0보다 큰 숫자여야 합니다.")
            return

        self.running = True
        self.stop_event = threading.Event()
        self.history.clear()
        self.next_index = 0
        self._redraw_graph()
        self.current_bpm_var.set("--")
        self.diff_var.set("")
        self.status_var.set("감지 중... (재생 중인 소리를 기다리는 중)")
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")

        device = self.device_var.get()
        self.worker = threading.Thread(
            target=run_capture_loop,
            args=(device, period, self.stop_event, self._on_result, self._on_error),
            daemon=True,
        )
        self.worker.start()

    def _stop(self):
        self.stop_event.set()
        self.running = False
        self.status_var.set("대기 중")
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")

    def _on_close(self):
        self.stop_event.set()
        self.root.destroy()

    # ── 캡처 스레드 콜백 (스레드 안전하게 after로 UI 갱신) ──
    def _on_result(self, rms, bpm):
        def _update():
            now = time.strftime("%H:%M:%S")
            if bpm is None:
                self.status_var.set(f"대기 중 (무음, {now} 기준)")
                self.current_bpm_var.set("--")
                self.diff_var.set("")
                return

            target = self.target_bpm.get()
            diff_pct = (bpm - target) / target * 100 if target else 0.0

            self.current_bpm_var.set(f"{bpm:.1f}")
            if abs(diff_pct) <= 2:
                verdict = "🎯 목표에 근접"
            elif abs(diff_pct) <= 5:
                verdict = "🟡 약간 차이"
            else:
                verdict = "⚠️ 차이 있음"
            self.diff_var.set(f"목표 {target:.0f} 대비 {diff_pct:+.1f}%  {verdict}")
            self.status_var.set(f"감지 중... (마지막 갱신 {now})")

            self.history.append((self.next_index, bpm))
            self.next_index += 1
            if len(self.history) > MAX_HISTORY_POINTS:
                self.history.pop(0)
            self._redraw_graph()

        self.root.after(0, _update)

    def _on_error(self, message: str):
        def _update():
            self.running = False
            self.status_var.set(f"오류: {message}")
            self.start_btn.configure(state="normal")
            self.stop_btn.configure(state="disabled")
            messagebox.showerror("오류", message)

        self.root.after(0, _update)

    # ── 그래프 ──
    def _redraw_graph(self):
        self.canvas.delete("all")
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 20 or h < 20:
            return

        if not self.history:
            self.canvas.create_text(w / 2, h / 2, text="감지된 값이 없습니다", fill="gray")
            return

        margin = 34
        target = self.target_bpm.get()
        bpms = [b for _, b in self.history]

        y_min = min(min(bpms), target) - 5
        y_max = max(max(bpms), target) + 5
        if y_max <= y_min:
            y_max = y_min + 10

        x0, x1 = margin, max(margin + 1, w - 10)
        y0, y1 = h - margin, 14  # y0=아래(작은 BPM), y1=위(큰 BPM)

        n = len(self.history)

        def x_at(i):
            return x0 if n == 1 else x0 + (x1 - x0) * i / (n - 1)

        def y_at(bpm):
            return y0 + (y1 - y0) * (bpm - y_min) / (y_max - y_min)

        # 목표 BPM 기준선
        ty = y_at(target)
        self.canvas.create_line(x0, ty, x1, ty, fill="#4CAF50", dash=(4, 2))
        self.canvas.create_text(x1, ty - 10, text=f"목표 {target:.0f}",
                                 fill="#4CAF50", anchor="e")

        # 꺾은선 + 점
        points = []
        for i, (_, bpm) in enumerate(self.history):
            points.extend([x_at(i), y_at(bpm)])
        if n >= 2:
            self.canvas.create_line(*points, fill="#2196F3", width=2)
        for i, (_, bpm) in enumerate(self.history):
            px, py = x_at(i), y_at(bpm)
            self.canvas.create_oval(px - 3, py - 3, px + 3, py + 3,
                                     fill="#2196F3", outline="")

        # y축 눈금(최소/최대)
        self.canvas.create_text(x0, y0 + 12, text=f"{y_min:.0f}", anchor="w", fill="gray")
        self.canvas.create_text(x0, y1 - 8, text=f"{y_max:.0f}", anchor="w", fill="gray")


if __name__ == "__main__":
    root = tk.Tk()
    app = LiveBpmMonitorApp(root)
    root.mainloop()
