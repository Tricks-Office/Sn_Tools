---
toolname: subtitle_tool
description: API Key 저장 방식을 로컬 파일(~/.subtitle_tool_api_key)에서 저장소 루트 .env 기반으로 전환하는 패치
status: completed
write date: 2026-08-23
edit date: 2026-08-23
tags: [subtitle, security, env, patch]
related doc: [PRD.md, SRS.md]
version: 1.0
---

# Implementation Plan: subtitle_tool — API Key 저장 방식을 .env 기반으로 전환

## 1. 단계로 나누는 이유
패치 자체는 단일 파일 내 소규모 변경(약 20~30줄)이라 여러 Phase로 나눌 필요는 없다. 다만
CLAUDE.md 규칙(완료된 기능의 패치는 Implementation Plan을 먼저 세운다)에 따라 계획을 남기며,
Phase는 1개(Phase 0)만 정의한다.

## 2. Phase 개요
| Phase | 목표 | 관련 요구사항(SRS) | 완료 기준 |
|---|---|---|---|
| Phase 0 | API Key 로딩/저장을 로컬 파일 → 저장소 루트 `.env` 기반으로 전환 | FR-14 (변경) | GUI 실행 시 루트 `.env`의 `ANTHROPIC_API_KEY`가 자동 로드되고, 로컬 파일 저장 코드가 제거됨 |

## 3. Phase별 상세
### Phase 0: .env 기반 API Key 로딩으로 전환
- 범위:
  - `python-dotenv`로 저장소 루트의 `.env`를 로드 (`load_dotenv()` — 호출 파일 위치 기준 상위
    디렉토리를 자동 탐색하므로 `tools/subtitle_tool/subtitle_tool.py`에서 호출해도
    저장소 루트 `.env`까지 탐색됨)
  - GUI 시작 시 `os.getenv("ANTHROPIC_API_KEY", "")`로 API Key 입력란 기본값을 설정
  - `API_KEY_FILE` 상수, `_load_api_key()`, `_save_api_key()`, "저장" 버튼 제거
    → `.env`가 API Key의 단일 진실 공급원이 되며, GUI 입력란은 세션 중 임시 override 용도로만
    남김(값을 바꿔도 `.env`에 다시 쓰지 않음)
  - `tools/subtitle_tool/requirements.txt`에 `python-dotenv` 추가
- 이번 Phase에서 제외하는 것:
  - `OPENAI_API_KEY` 등 다른 키 사용(subtitle_tool은 Anthropic만 사용, 변경 없음)
  - API Key 형식 사전 검증 등 신규 기능 추가
- 완료 기준(Definition of Done):
  - `~/.subtitle_tool_api_key` 관련 코드가 모두 제거됨
  - 루트 `.env`에 `ANTHROPIC_API_KEY`가 있으면 GUI 실행 시 입력란에 자동으로 채워짐
  - `.env`가 없거나 값이 비어 있어도 입력란은 빈 상태로 정상 시작(수동 입력 가능)
  - PRD.md / SRS.md의 관련 항목(§7 / §8)이 새 방식으로 업데이트됨

## 4. 불확실 요소 / 선(先) 확인 필요 항목
| 항목 | 불확실한 이유 | 확인 방법 | 어느 Phase 전에 확인해야 하는가 |
|---|---|---|---|
| `load_dotenv()`가 서브폴더(`tools/subtitle_tool/`)에서 실행돼도 저장소 루트 `.env`까지 탐색하는지 | 라이브러리가 호출 위치 기준 상위 디렉토리를 탐색하는 동작에 의존 | 코드 작성 후 실제 실행하여 API Key 입력란에 값이 채워지는지 확인 | Phase 0 완료 전 |

## 5. Phase 간 의존성
Phase가 1개뿐이므로 해당 없음.

## 6. 중단 시 상태
Phase 0 시작 전 상태(로컬 파일 기반 저장)로 되돌아가도 기존 기능은 그대로 동작하므로, 패치가
중단되어도 기존 사용자 흐름은 깨지지 않는다.
