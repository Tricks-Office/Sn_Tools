# bpm_corrector_gui

오디오 파일(MP3 등)의 BPM을 감지하고, 목표 BPM으로 타임스트레칭하여 MP3로 저장하는
tkinter GUI 도구. Suno 등 AI 작곡 결과물의 BPM을 원하는 값으로 맞출 때 사용.

## 실행

```
pip install -r requirements.txt
# ffmpeg가 시스템에 설치되어 있어야 함 (https://ffmpeg.org)
python bpm_corrector_gui.py
```

## 문서

- [PRD](docs/PRD.md)
- [SRS](docs/SRS.md)
