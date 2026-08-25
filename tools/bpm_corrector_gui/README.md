# bpm_corrector_gui

오디오 파일(MP3 등)의 BPM을 감지하고, 목표 BPM으로 타임스트레칭하여 MP3로 저장하는
tkinter GUI 도구. Suno 등 AI 작곡 결과물의 BPM을 원하는 값으로 맞출 때 사용.

변환 중 원본 파일의 메타데이터(제목/아티스트/앨범/가사/커버아트 등)를 출력 MP3에
보존한다. MP3 입력은 ID3 태그 전체(가사·커버아트 포함)를 그대로 옮기고, WAV/FLAC/OGG/M4A
입력은 제목/아티스트/앨범/트랙번호 등 공통 텍스트 필드만 best-effort로 옮긴다. 메타데이터가
없거나 추출/삽입에 실패해도 BPM 변환 자체는 계속 진행된다.

## 실행

```
pip install -r requirements.txt
# ffmpeg가 시스템에 설치되어 있어야 함 (https://ffmpeg.org)
python bpm_corrector_gui.py
```

## 문서

- [PRD](docs/PRD.md)
- [SRS](docs/SRS.md)
- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md) (메타데이터 보존 패치)
