"""
BPM Corrector GUI - Suno 출력 파일을 정확한 목표 BPM으로 변환
MP3 입출력 지원, tkinter GUI
설치: pip install librosa soundfile numpy pydub mutagen
추가: ffmpeg 설치 필요 (MP3 인코딩용)
"""

import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

import numpy as np
import librosa
import soundfile as sf
from pydub import AudioSegment
from mutagen import File as MutagenFile
from mutagen.id3 import ID3, ID3NoHeaderError
from mutagen.easyid3 import EasyID3

# 비-MP3 입력에서 best-effort로 매핑하는 공통 텍스트 메타데이터 필드
# (mutagen easy 태그 키 -> EasyID3 키. 둘 다 동일한 이름을 쓴다)
COMMON_TEXT_TAGS = ("title", "artist", "album", "tracknumber")


class BPMCorrectorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("BPM Corrector")
        self.root.geometry("520x520")
        self.root.resizable(False, False)

        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.target_bpm = tk.DoubleVar(value=180.0)
        self.manual_bpm = tk.StringVar(value="")
        self.detected_bpm = tk.StringVar(value="-")
        self.verified_bpm = tk.StringVar(value="-")
        self.mp3_bitrate = tk.StringVar(value="320")

        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 10, "pady": 4}

        # --- 입력 파일 ---
        frm_input = ttk.LabelFrame(self.root, text="입력 파일", padding=8)
        frm_input.pack(fill="x", **pad)

        ttk.Entry(frm_input, textvariable=self.input_path, width=52).pack(side="left", padx=(0, 5))
        ttk.Button(frm_input, text="찾아보기", command=self._browse_input).pack(side="left")

        # --- BPM 설정 ---
        frm_bpm = ttk.LabelFrame(self.root, text="BPM 설정", padding=8)
        frm_bpm.pack(fill="x", **pad)

        row1 = ttk.Frame(frm_bpm)
        row1.pack(fill="x", pady=2)
        ttk.Label(row1, text="목표 BPM:").pack(side="left")
        ttk.Entry(row1, textvariable=self.target_bpm, width=8).pack(side="left", padx=5)
        ttk.Button(row1, text="BPM 감지", command=self._detect_bpm).pack(side="right")

        row2 = ttk.Frame(frm_bpm)
        row2.pack(fill="x", pady=2)
        ttk.Label(row2, text="현재 BPM (수동 지정, 비우면 자동 감지):").pack(side="left")
        ttk.Entry(row2, textvariable=self.manual_bpm, width=8).pack(side="left", padx=5)

        row3 = ttk.Frame(frm_bpm)
        row3.pack(fill="x", pady=2)
        ttk.Label(row3, text="감지된 BPM:").pack(side="left")
        ttk.Label(row3, textvariable=self.detected_bpm, foreground="blue", font=("", 11, "bold")).pack(side="left", padx=5)

        # --- 출력 설정 ---
        frm_output = ttk.LabelFrame(self.root, text="출력 설정", padding=8)
        frm_output.pack(fill="x", **pad)

        row_br = ttk.Frame(frm_output)
        row_br.pack(fill="x", pady=2)
        ttk.Label(row_br, text="MP3 비트레이트 (kbps):").pack(side="left")
        cb = ttk.Combobox(row_br, textvariable=self.mp3_bitrate, values=["128", "192", "256", "320"], width=6, state="readonly")
        cb.pack(side="left", padx=5)

        row_out = ttk.Frame(frm_output)
        row_out.pack(fill="x", pady=2)
        ttk.Entry(row_out, textvariable=self.output_path, width=52).pack(side="left", padx=(0, 5))
        ttk.Button(row_out, text="저장 위치", command=self._browse_output).pack(side="left")

        # --- 실행 ---
        ttk.Button(self.root, text="▶  변환 시작", command=self._run).pack(pady=10)

        # --- 진행 상태 ---
        frm_status = ttk.LabelFrame(self.root, text="진행 상태", padding=8)
        frm_status.pack(fill="x", **pad)

        self.progress = ttk.Progressbar(frm_status, mode="determinate", length=480)
        self.progress.pack(fill="x", pady=(0, 4))

        self.status_var = tk.StringVar(value="대기 중")
        ttk.Label(frm_status, textvariable=self.status_var, wraplength=480).pack(anchor="w")

        row_verify = ttk.Frame(frm_status)
        row_verify.pack(fill="x", pady=2)
        ttk.Label(row_verify, text="변환 후 BPM 검증:").pack(side="left")
        ttk.Label(row_verify, textvariable=self.verified_bpm, foreground="green", font=("", 11, "bold")).pack(side="left", padx=5)

    # --- 파일 선택 ---
    def _browse_input(self):
        path = filedialog.askopenfilename(
            filetypes=[("오디오 파일", "*.mp3 *.wav *.flac *.ogg *.m4a"), ("모든 파일", "*.*")]
        )
        if path:
            self.input_path.set(path)
            stem = Path(path).stem
            parent = Path(path).parent
            target = int(self.target_bpm.get())
            self.output_path.set(str(parent / f"{stem}_{target}bpm.mp3"))

    def _browse_output(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".mp3",
            filetypes=[("MP3", "*.mp3")]
        )
        if path:
            self.output_path.set(path)

    # --- BPM 감지 ---
    def _detect_bpm(self):
        inp = self.input_path.get()
        if not inp or not Path(inp).exists():
            messagebox.showwarning("경고", "입력 파일을 먼저 선택하세요.")
            return
        self.status_var.set("BPM 감지 중...")
        self.progress["value"] = 0
        threading.Thread(target=self._detect_bpm_thread, daemon=True).start()

    def _detect_bpm_thread(self):
        try:
            y, sr = librosa.load(self.input_path.get(), sr=None, mono=True)
            self._update_progress(50)
            tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
            if hasattr(tempo, '__len__'):
                tempo = float(tempo[0])
            bpm = round(tempo, 2)
            self.detected_bpm.set(str(bpm))
            self._update_progress(100)
            self.status_var.set(f"감지 완료: {bpm} BPM")
        except Exception as e:
            self.status_var.set(f"감지 실패: {e}")

    # --- 변환 ---
    def _run(self):
        inp = self.input_path.get()
        out = self.output_path.get()
        if not inp or not Path(inp).exists():
            messagebox.showwarning("경고", "입력 파일을 선택하세요.")
            return
        if not out:
            messagebox.showwarning("경고", "출력 경로를 지정하세요.")
            return
        self.progress["value"] = 0
        self.verified_bpm.set("-")
        threading.Thread(target=self._convert_thread, daemon=True).start()

    def _convert_thread(self):
        try:
            inp = self.input_path.get()
            out = self.output_path.get()
            target = self.target_bpm.get()
            bitrate = self.mp3_bitrate.get()

            # 1) 로딩
            self.status_var.set("오디오 로딩 중...")
            y, sr = librosa.load(inp, sr=None, mono=False)
            is_stereo = y.ndim == 2
            y_mono = librosa.to_mono(y) if is_stereo else y
            self._update_progress(15)

            # 1a) 메타데이터 추출
            # - MP3 입력: ID3 프레임 전체(텍스트 태그/가사/커버아트)를 그대로 보관
            # - 그 외 포맷(WAV/FLAC/OGG/M4A): 공통 텍스트 필드만 best-effort로 추출
            src_id3 = None
            common_meta = None
            self.status_var.set("입력 메타데이터 추출 중...")
            try:
                if Path(inp).suffix.lower() == ".mp3":
                    try:
                        src_id3 = ID3(inp)
                    except ID3NoHeaderError:
                        self.status_var.set("메타데이터 없음 (건너뜀)")
                else:
                    tagged = MutagenFile(inp, easy=True)
                    if tagged is not None and tagged.tags:
                        common_meta = {
                            k: tagged.tags[k][0]
                            for k in COMMON_TEXT_TAGS
                            if k in tagged.tags and tagged.tags[k]
                        }
                    if not common_meta:
                        common_meta = None
                        self.status_var.set("메타데이터 없음 (건너뜀)")
            except Exception as e:
                self.status_var.set(f"⚠️ 메타데이터 추출 실패: {e}")
            self._update_progress(20)

            # 2) BPM 결정
            manual = self.manual_bpm.get().strip()
            if manual:
                current_bpm = float(manual)
                self.status_var.set(f"수동 지정 BPM: {current_bpm}")
            else:
                self.status_var.set("BPM 자동 감지 중...")
                tempo, _ = librosa.beat.beat_track(y=y_mono, sr=sr)
                if hasattr(tempo, '__len__'):
                    tempo = float(tempo[0])
                current_bpm = round(tempo, 2)
                self.detected_bpm.set(str(current_bpm))
                self.status_var.set(f"감지된 BPM: {current_bpm}")
            self._update_progress(30)

            rate = target / current_bpm
            diff_pct = abs(rate - 1.0) * 100
            if diff_pct > 15:
                self.status_var.set(f"⚠️ 차이 {diff_pct:.1f}% — 수동 BPM 지정 권장. 변환 계속...")

            # 3) 타임스트레칭
            self.status_var.set(f"타임스트레칭 중... ({current_bpm} → {target} BPM, ×{rate:.4f})")
            if is_stereo:
                channels = []
                for i in range(y.shape[0]):
                    channels.append(librosa.effects.time_stretch(y[i], rate=rate))
                    self._update_progress(30 + (i + 1) * 20)
                y_out = np.stack(channels)
            else:
                y_out = librosa.effects.time_stretch(y, rate=rate)
                self._update_progress(70)

            # 4) WAV 임시 저장 → MP3 변환
            self.status_var.set("MP3 인코딩 중...")
            tmp_wav = Path(out).with_suffix(".tmp.wav")
            if is_stereo:
                sf.write(str(tmp_wav), y_out.T, sr)
            else:
                sf.write(str(tmp_wav), y_out, sr)
            self._update_progress(80)

            audio_seg = AudioSegment.from_wav(str(tmp_wav))
            audio_seg.export(out, format="mp3", bitrate=f"{bitrate}k")
            tmp_wav.unlink(missing_ok=True)
            self._update_progress(90)

            # 4a) 메타데이터 재삽입
            if src_id3 is not None:
                self.status_var.set("메타데이터 재삽입 중...")
                try:
                    src_id3.save(out)
                    self.status_var.set("메타데이터 보존 완료")
                except Exception as e:
                    self.status_var.set(f"⚠️ 메타데이터 보존 실패: {e}")
            elif common_meta:
                self.status_var.set("메타데이터 재삽입 중...")
                try:
                    try:
                        out_tags = EasyID3(out)
                    except ID3NoHeaderError:
                        out_tags = EasyID3()
                    for key, value in common_meta.items():
                        out_tags[key] = value
                    out_tags.save(out)
                    self.status_var.set("메타데이터 보존 완료 (공통 필드만)")
                except Exception as e:
                    self.status_var.set(f"⚠️ 메타데이터 보존 실패: {e}")
            self._update_progress(95)

            # 5) 검증
            self.status_var.set("BPM 검증 중...")
            y_v, sr_v = librosa.load(out, sr=None, mono=True)
            v_tempo, _ = librosa.beat.beat_track(y=y_v, sr=sr_v)
            if hasattr(v_tempo, '__len__'):
                v_tempo = float(v_tempo[0])
            self.verified_bpm.set(str(round(v_tempo, 2)))
            self._update_progress(100)

            self.status_var.set(f"✅ 완료: {out}")
            messagebox.showinfo("완료", f"변환 완료!\n{out}\n검증 BPM: {round(v_tempo, 2)}")

        except Exception as e:
            self.status_var.set(f"❌ 오류: {e}")
            messagebox.showerror("오류", str(e))

    def _update_progress(self, value):
        self.root.after(0, lambda: self.progress.configure(value=value))


if __name__ == "__main__":
    root = tk.Tk()
    app = BPMCorrectorApp(root)
    root.mainloop()
