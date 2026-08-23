---
toolname: subtitle_tool
description: MP4 음성 추출·Whisper 자막 생성·SRT-TXT 변환·Claude AI 자막 교정을 통합한 GUI 도구
status: completed
write date: 2026-08-23
edit date: 2026-08-23
tags: [subtitle, whisper, srt, ai, gui, tkinter]
related doc: [PRD.md, IMPLEMENTATION_PLAN.md]
version: 1.1
---

# SRS: subtitle_tool

## 1. 개요
탭 4개(단일 파일 / 폴더 일괄 / SRT→TXT / AI 교정)로 구성된 tkinter GUI. 옵션(Whisper 모델,
언어, 엔진/디바이스/Compute, API Key)과 작업 로그는 모든 탭이 공유한다. 음성 인식은
faster-whisper(CTranslate2, 기본, CPU int8 최적화)와 openai-whisper(fallback) 두 엔진을
지원하며, 자막 교정은 Anthropic Claude API를 사용한다.

## 2. 용어 정의
| 용어 | 정의 |
|---|---|
| SRT | SubRip 자막 포맷. 번호/타임스탬프/텍스트 3줄 블록의 반복 |
| VAD | Voice Activity Detection, 무음 구간을 감지해 인식에서 제외하는 필터 |
| 청크(chunk) | AI 교정 시 SRT를 문자 수 기준으로 나눈 처리 단위(기본 최대 6000자) |
| 버전 접미사 | 동일 파일명이 이미 존재할 때 `_v2`, `_v3` ...를 붙여 충돌을 피하는 규칙 |

## 3. 기능 요구사항
| ID | 요구사항 설명 | 우선순위(필수/선택) |
|---|---|---|
| FR-1 | [단일 파일] MP4를 선택해 MP3 추출, SRT 생성을 각각 또는 순차로 실행할 수 있다 | 필수 |
| FR-2 | [폴더 일괄] 폴더 내 모든 MP4/MP3를 스캔해 MP3 추출→SRT 생성 파이프라인을 일괄 실행한다 | 필수 |
| FR-3 | 폴더 일괄 처리 시 이미 존재하는 MP3는 추출을 생략한다 | 필수 |
| FR-4 | 폴더 일괄 처리 시 이미 존재하는 SRT는 덮어쓰지 않고 `_v2`, `_v3` ... 버전으로 저장한다 | 필수 |
| FR-5 | 폴더 일괄 처리에 "TXT까지 원클릭 생성" 옵션이 있으며, 켜면 새로 만든 SRT를 TXT로도 변환한다 | 선택 |
| FR-6 | [SRT→TXT] 단일 SRT 또는 폴더 내 모든 SRT에서 타임라인/번호/HTML 태그를 제거한 TXT를 생성한다 | 필수 |
| FR-7 | [AI 교정] SRT 1개와 영상 정보/지시사항을 입력받아 Claude API로 자막을 교정한다 | 필수 |
| FR-8 | AI 교정 시 자막이 길면 청크로 분할해 순차 호출하고, 결과를 병합 후 번호를 재정렬한다 | 필수 |
| FR-9 | AI 교정 응답이 `max_tokens`에 도달하면 해당 청크를 절반으로 나누어 재시도한다 | 필수 |
| FR-10 | 자막 생성 시 한 블록이 40자를 넘으면 문장/구/공백 경계를 우선으로 자동 분할한다 | 필수 |
| FR-11 | 엔진(faster-whisper/openai-whisper), 디바이스(cpu/cuda/auto), Compute 타입, VAD 여부,
  CPU 스레드 수를 GUI에서 선택할 수 있다 | 필수 |
| FR-12 | 디바이스가 `auto`이면 GPU 존재 및 저사양 여부를 감지해 cpu/cuda를 자동 결정한다 | 필수 |
| FR-13 | GPU 모델 로딩이 실패하면 CPU int8로 자동 폴백한다 | 필수 |
| FR-14 | 저장소 루트 `.env`의 `ANTHROPIC_API_KEY`를 실행 시 자동으로 읽어 API Key 입력란 기본값으로 채운다. 입력란에서 값을 바꿔도 `.env`에는 반영되지 않는(세션 한정) override로 동작한다 | 필수 |
| FR-15 | 모든 처리 단계는 별도 스레드에서 실행되어 GUI가 멈추지 않는다 | 필수 |
| FR-16 | 모든 탭의 진행 상황은 공용 로그 패널에 실시간으로 출력된다 | 필수 |

## 4. 비기능 요구사항
- 성능: faster-whisper + CPU int8 + VAD를 기본값으로 사용해 openai-whisper 대비 최대 4배
  빠른 처리를 목표로 함. 모델은 (엔진, 디바이스, Compute, 스레드) 조합별로 캐시되어 재사용됨
- 신뢰성: 폴더 일괄 처리·AI 교정 청크 처리 모두 개별 실패가 전체 배치를 중단시키지 않고
  성공/실패 카운트를 로그로 집계
- 보안: Anthropic API Key를 다루며, 저장소 루트 `.env`(git 추적 제외)를 통해 관리(§8 참고)
- 로깅/모니터링: 공용 로그 패널에 타임스탬프 없는 단계별 로그 출력(파일 저장은 하지 않음)

## 5. 입출력 명세
### 5.1 입력
| 항목 | 타입 | 필수 여부 | 유효성 규칙 | 설명 |
|---|---|---|---|---|
| MP4/MP3 경로 | str | 탭별 필수 | 파일 존재 | 단일 파일/폴더 일괄 탭 |
| 폴더 경로 | str | 탭별 필수 | 디렉토리 존재 | 폴더 일괄/SRT→TXT 탭 |
| SRT 경로 | str | 탭별 필수 | 파일 존재, 유효한 SRT 블록 포함 | SRT→TXT/AI 교정 탭 |
| Whisper 모델 | str | 필수 | tiny/base/small/medium/large | 기본 medium |
| 언어 | str | 필수 | auto/ko/en/ja/zh | 기본 ko |
| 엔진 | str | 필수 | faster-whisper/openai-whisper | 기본 faster-whisper |
| 디바이스 | str | 필수 | cpu/cuda/auto | 기본 cpu |
| Compute 타입 | str | 필수 | int8/int8_float16/float16/float32 | 기본 int8, CPU에서 float16류는 int8로 자동 보정 |
| API Key | str | AI 교정 시 필수 | 비어있지 않아야 함 | Anthropic API Key |
| 사용자 프롬프트(AI 교정) | str | 필수 | - | 영상 정보/교정 지시사항 |

### 5.2 출력
| 항목 | 타입 | 설명 |
|---|---|---|
| .mp3 | 오디오 | libmp3lame, 192kbps, 44.1kHz |
| .srt | 자막 | 블록당 최대 40자, `HH:MM:SS,mmm` 타임스탬프 |
| .txt | 텍스트 | 타임라인/번호/HTML 태그 제거된 순수 텍스트 |
| 교정된 .srt | 자막 | 원본과 동일한 블록 수를 목표로 하되, AI가 생략/병합 시 로그로 경고 |

## 6. 상태/흐름
- **단일 파일**: 대기 → 파일 선택 → (선택) 추출 → (선택) 자막 생성 → 완료
- **폴더 일괄**: 대기 → 폴더 스캔(추출 대상/스킵 대상 산정) → MP4→MP3 순차 추출 →
  MP3→SRT 순차 생성(버전 충돌 시 `_v2`+) → (옵션) SRT→TXT 순차 변환 → 결과 요약 로그
- **SRT→TXT**: 대기 → 파일/폴더 선택 → 인코딩 자동 판별 읽기 → 변환 → 저장(버전 충돌 시 `_v2`+)
- **AI 교정**: 대기 → SRT 선택 및 프롬프트 입력 → 블록 파싱 → 청크 분할 → 청크별 Claude 호출
  (max_tokens 도달 시 해당 청크만 재분할 재시도) → 결과 병합 → 번호 재정렬 → 길이 재검증(40자)
  → 완료

## 7. 예외 처리
| 상황 | 처리 방식 |
|---|---|
| ffmpeg 미설치/실행 실패 | `RuntimeError`로 설치 안내 메시지를 로그/메시지박스에 표시 |
| MP4 파일 없음 | `FileNotFoundError` 발생, 로그에 기록 |
| faster-whisper/openai-whisper 미설치 | 설치 명령 안내와 함께 `RuntimeError` |
| GPU 모델 로딩 실패 | CPU int8로 자동 폴백 후 계속 진행 |
| 폴더 일괄 처리 중 개별 파일 실패 | 해당 파일만 실패로 집계하고 나머지 계속 진행 |
| SRT 파일 인코딩 문제 | `utf-8-sig`, `utf-8`, `cp949`, `euc-kr`, `utf-16` 순으로 재시도, 모두 실패 시 예외 |
| Anthropic 인증 실패 | "API Key가 유효하지 않습니다" 안내 후 중단 |
| Anthropic レート 제한 | "API 호출 한도 도달, 잠시 후 재시도" 안내 후 중단 |
| AI 응답이 max_tokens 도달 | 해당 청크를 절반으로 나누어 재시도 |
| AI 교정 후 블록 수 감소 | 경고 로그만 남기고 결과는 그대로 반환(사용자 확인 필요) |

## 8. 외부 의존성
- 외부 API/서비스: Anthropic Claude API (`model=claude-sonnet-4-6`, AI 교정 탭 전용)
- 인증 방식 및 필요한 자격 증명: Anthropic API Key
  - `python-dotenv`의 `load_dotenv()`가 `subtitle_tool.py` 위치 기준 상위 디렉토리를 탐색해
    저장소 루트 `.env`를 로드한다.
  - GUI 시작 시 `os.getenv("ANTHROPIC_API_KEY", "")`로 입력란 기본값을 채운다.
  - `.env`가 단일 진실 공급원이며, 로컬 파일(`~/.subtitle_tool_api_key`) 저장 방식은 제거됨
    (2026-08-23 패치, [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) 참고).
- 시스템 의존성: ffmpeg (PATH 등록 필요)
- Python 패키지: `faster-whisper`, `anthropic`, `ffmpeg-python`, `python-dotenv`,
  (선택) `openai-whisper`, (선택) `torch`(GPU 감지)

## 9. 테스트 시나리오
| 시나리오 | 입력 | 기대 결과 |
|---|---|---|
| 단일 파일 전체 파이프라인 | MP4 1개 | MP3, SRT가 순서대로 생성됨 |
| 폴더 일괄 - MP3 기존 존재 | MP4+동명 MP3가 있는 폴더 | 해당 MP4는 추출 스킵, SRT는 정상 생성 |
| 폴더 일괄 - SRT 충돌 | 이미 SRT가 있는 MP3 | `_v2.srt`로 저장됨 |
| SRT→TXT 변환 | 타임스탬프/번호 포함 SRT | 순수 텍스트만 남은 TXT 생성 |
| AI 교정 - 짧은 자막 | 6000자 이하 SRT | 단일 청크 호출로 처리, 블록 수 유지 |
| AI 교정 - 긴 자막 | 6000자 초과 SRT | 여러 청크로 분할 호출 후 번호 재정렬되어 병합 |
| AI 교정 - max_tokens 도달 | 매우 긴 청크 | 절반으로 재분할 후 재시도되어 결과 반환 |
| GPU 없는 환경에서 device=auto | CUDA 미설치 환경 | cpu로 자동 선택되어 정상 처리 |

## 10. 제약사항 / 비범위
- 이번 버전에서 다루지 않는 것: 자막 번역, VTT 등 SRT 이외 포맷, 다중 화자 분리(diarization)
- 알려진 제약: API Key를 GUI에서 바꿔도 `.env`에는 반영되지 않으므로, 영구적으로 키를
  바꾸려면 `.env` 파일을 직접 수정해야 함
