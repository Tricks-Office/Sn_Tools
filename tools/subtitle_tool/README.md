# subtitle_tool

MP4 영상에서 MP3 음성 추출, Whisper 기반 SRT 자막 생성, SRT→TXT 변환, Claude AI 기반 SRT
자막 교정을 하나의 탭 UI로 제공하는 통합 자막 처리 GUI 도구.

## 실행

```
pip install -r requirements.txt
# ffmpeg가 시스템에 설치되어 있어야 함 (https://ffmpeg.org)
python subtitle_tool.py
```

AI 교정 탭을 쓰려면 Anthropic API Key가 필요합니다. `.env.example`을 참고하세요.
(현재 구현은 `.env`가 아닌 `~/.subtitle_tool_api_key`에 키를 저장합니다 — [SRS](docs/SRS.md) 8절 참고)

## 문서

- [PRD](docs/PRD.md)
- [SRS](docs/SRS.md)
