---
toolname: subtitle_tool
description: MP4 음성 추출·Whisper 자막 생성·SRT-TXT 변환·Claude AI 자막 교정을 통합한 GUI 도구
status: completed
write date: 2026-08-23
edit date: 2026-08-23
tags: [subtitle, whisper, srt, ai, gui, tkinter]
related doc: [SRS.md, IMPLEMENTATION_PLAN.md]
version: 1.1
---

# PRD: subtitle_tool

## 1. 배경 및 목적
영상에서 자막을 만드는 작업은 "음성 추출 → 음성 인식(STT) → 자막 다듬기 → 텍스트 추출"의
여러 단계를 거친다. 각 단계를 별도 스크립트로 실행하던 것을 하나의 GUI로 통합하고, 여러
영상을 폴더 단위로 일괄 처리할 수 있게 하며, 자동 인식 결과의 오탈자를 Claude AI로 교정해
품질을 높인다.

## 2. 입력
| 항목 | 타입 | 필수 여부 | 설명 |
|---|---|---|---|
| MP4 파일 (단일 파일 탭) | 파일 경로 | 필수 | 음성 추출 대상 |
| 폴더 (폴더 일괄 탭) | 폴더 경로 | 필수 | 내부 모든 MP4/MP3 대상 |
| SRT 파일/폴더 (SRT→TXT 탭) | 경로 | 필수 | 텍스트만 추출할 자막 |
| SRT 파일 + 영상 정보/지시사항 (AI 교정 탭) | 경로 + 텍스트 | 필수 | Claude 교정용 컨텍스트 |
| Whisper 모델/언어/엔진/디바이스 등 옵션 | 선택값 | 선택 | 기본값 존재, 모든 탭 공유 |
| Anthropic API Key | 문자열 | AI 교정 탭 사용 시 필수 | GUI에서 입력, 로컬에 저장(§7 참고) |

## 3. 출력
- 단일 파일: `.mp3`(음성), `.srt`(자막) — 선택적으로 단계별 실행 가능
- 폴더 일괄: 폴더 내 모든 대상에 대한 `.mp3`/`.srt`(+옵션 `.txt`), 처리 결과 요약 로그
- SRT→TXT: 타임라인/번호가 제거된 순수 텍스트 `.txt`
- AI 교정: Claude로 교정되고 재정렬된 `.srt`
- 모든 탭 공통: 실시간 작업 로그 패널

## 4. 처리 흐름 (개요)
1. **음성 추출**: ffmpeg로 MP4 → MP3(192kbps, 44.1kHz) 변환
2. **자막 생성**: faster-whisper(기본) 또는 openai-whisper로 MP3를 음성 인식해 SRT 생성,
   자막 블록당 최대 40자로 자동 분할
3. **폴더 일괄 처리 규칙**: MP3가 이미 있으면 추출 생략 / SRT가 이미 있으면 `_v2`, `_v3` ...
   버전으로 저장 / 옵션 시 새 SRT를 TXT까지 자동 변환
4. **SRT→TXT**: 정규식으로 타임스탬프·번호·HTML 태그를 제거해 순수 텍스트만 남김
5. **AI 교정**: SRT를 청크(최대 6000자) 단위로 나누어 Claude API에 전달, 교정 결과를 병합하고
   번호를 재정렬. 출력이 `max_tokens`에 걸리면 청크를 절반으로 나눠 재시도

## 5. 성공/실패 기준
- 성공: 요청한 산출물(mp3/srt/txt)이 지정 위치에 생성되고, 폴더 일괄 처리 시 성공/실패 개수가
  로그에 정확히 집계됨
- 실패 시 동작: 개별 파일/청크 단위 예외를 잡아 로그에 남기고 나머지 처리는 계속 진행
  (전체 배치가 한 파일의 실패로 중단되지 않음)

## 6. 제약사항 / 비범위
- 이번 버전에서 다루지 않는 것: 자막 번역(다국어 출력), SRT 이외 자막 포맷(VTT 등) 지원,
  GPU 없는 환경에서의 대형(large) 모델 실시간 처리 보장
- 알려진 제약: Whisper 자동 인식 품질은 배경 소음/발음/전문 용어에 따라 편차가 큼. AI 교정은
  Claude API 비용과 처리 시간이 자막 길이에 비례해 증가함

## 7. 의존성
- 외부 서비스/API: Anthropic Claude API (AI 교정 탭에서만 필요)
- 시스템 의존성: ffmpeg (음성 추출 필수)
- 필요한 Python 패키지(초안): `faster-whisper`, `anthropic`, `ffmpeg-python`, `python-dotenv`,
  (선택) `openai-whisper`, (선택) `torch`
- **비밀값 관리**: Anthropic API Key는 저장소 루트 `.env`의 `ANTHROPIC_API_KEY`로 관리한다
  (CLAUDE.md 3절 원칙 준수). 자세한 동작은 SRS 8절 참고.
