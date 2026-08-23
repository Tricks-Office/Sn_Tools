# subtitle_tool

MP4 영상에서 MP3 음성 추출, Whisper 기반 SRT 자막 생성, SRT→TXT 변환, Claude AI 기반 SRT
자막 교정을 하나의 탭 UI로 제공하는 통합 자막 처리 GUI 도구.

## 실행

```
pip install -r requirements.txt
# ffmpeg가 시스템에 설치되어 있어야 함 (https://ffmpeg.org)
python subtitle_tool.py
```

AI 교정 탭을 쓰려면 Anthropic API Key가 필요합니다. 저장소 루트의 `.env`에 `ANTHROPIC_API_KEY`를
설정하면 실행 시 자동으로 불러옵니다 (`.env.example` 참고).

## 문서

- [PRD](docs/PRD.md)
- [SRS](docs/SRS.md)
