---
toolname: bpm_corrector_gui
description: 입력 오디오의 메타데이터(ID3 태그) 보존 패치를 위한 구현 계획
status: completed
write date: 2026-08-25
edit date: 2026-08-25
tags: [audio, bpm, gui, tkinter, metadata]
related doc: [PRD.md, SRS.md]
version: 1.0
---

# Implementation Plan: bpm_corrector_gui (메타데이터 보존 패치)

## 1. 단계로 나누는 이유
입력 포맷마다 메타데이터 모델이 다르다(MP3의 ID3v2, FLAC의 Vorbis Comment, M4A의 iTunes
atom 등). 또한 커버아트(APIC) 재삽입은 텍스트 태그 재삽입과 달리 바이너리 프레임을 다뤄야
하고, mutagen의 `EasyID3`(단순 텍스트 태그)와 `ID3`(가사/커버아트 등 원시 프레임) API를
함께 써야 해서 한 번에 처리하기보다 핵심 시나리오(MP3 → MP3, SRS FR-9~FR-10)를 먼저
안전하게 구현한 뒤, 예외/누락 케이스(FR-11)와 비-MP3 입력의 best-effort 매핑을 이어서
붙이는 것이 리스크가 낮다.

## 2. Phase 개요
| Phase | 목표 | 관련 요구사항(SRS FR-ID) | 완료 기준 |
|---|---|---|---|
| Phase 1 | MP3 입력 기준 핵심 메타데이터(제목/아티스트/앨범/트랙번호/가사/커버아트) 추출 및 출력 MP3 재삽입 | FR-9, FR-10 | ID3 태그가 있는 MP3를 변환하면 출력 MP3에서 동일한 태그가 확인됨 |
| Phase 2 | 메타데이터 없음/추출·삽입 실패 처리, 비-MP3 입력(WAV/FLAC/OGG/M4A) best-effort 매핑, GUI 상태 메시지 보강 | FR-11 | 태그 없는 입력·비MP3 입력에서도 오류 없이 변환 완료, 상태창에 메타데이터 처리 결과가 표시됨 |

## 3. Phase별 상세

### Phase 1: MP3 핵심 메타데이터 보존
- 범위:
  - `requirements.txt`에 `mutagen` 추가
  - `_convert_thread` 파이프라인에 두 단계 추가:
    1. 오디오 로딩 직후(입력이 MP3인 경우) `mutagen.id3.ID3`로 입력 파일의 ID3 프레임을
       메모리로 읽어둠 (텍스트 프레임 TIT2/TPE1/TALB/TRCK, 가사 USLT, 커버아트 APIC 포함)
    2. MP3 인코딩 및 임시 WAV 삭제 직후, 읽어둔 프레임을 출력 MP3에 그대로 복사해 저장
       (pydub로 export한 MP3는 기본적으로 ID3 태그가 없거나 최소 정보만 가짐)
  - 상태창에 "메타데이터 보존 중..." / "메타데이터 보존 완료" 메시지 표시
- 이번 Phase에서 제외하는 것(다음 Phase로 미룸):
  - 입력이 MP3가 아닌 경우의 처리
  - 메타데이터가 없거나 읽기/쓰기 중 예외가 발생하는 경우의 세밀한 처리(우선 예외를 잡아
    변환 자체는 계속 진행하는 최소 수준까지만)
- 완료 기준(Definition of Done):
  - 제목/아티스트/앨범/가사/커버아트가 포함된 MP3를 변환했을 때, 출력 MP3를 다른 플레이어나
    mutagen으로 열어 동일한 값이 확인됨
  - 기존 BPM 변환/검증 흐름(FR-1~FR-8)이 회귀 없이 동작함

### Phase 2: 예외 처리 및 비-MP3 입력 대응
- 범위:
  - 메타데이터 추출/삽입 각각을 try/except로 감싸 실패해도 상태창에 경고만 표시하고
    BPM 변환은 중단하지 않도록 처리(FR-11)
  - 입력 파일에 ID3 태그가 전혀 없는 경우를 정상 케이스로 처리(상태창에 "메타데이터 없음"
    표시, 빈 상태로 계속 진행)
  - WAV/FLAC/OGG/M4A 입력에 대해 mutagen의 공통 인터페이스(`mutagen.File` +
    `EasyID3`류 공통 키)로 제목/아티스트/앨범 등 텍스트 필드만 best-effort로 읽어 출력
    MP3의 ID3 태그로 매핑(커버아트/가사는 포맷별 구현 비용 대비 우선순위가 낮아 지원 시도만
    하고 실패해도 무시)
  - README.md 업데이트(메타데이터 보존 기능 및 제약사항 설명 추가)
- 이번 Phase에서 제외하는 것:
  - ID3 표준 외 비표준 메타데이터, 재생목록/재생 카운트 등(SRS 10. 비범위와 동일)
- 완료 기준(Definition of Done):
  - 태그 없는 MP3, FLAC/WAV 등 비-MP3 입력에서도 예외 없이 변환이 끝까지 완료됨
  - 메타데이터 처리 실패를 인위적으로 유발했을 때(예: 손상된 태그) BPM 변환 결과물은
    정상적으로 생성됨
  - SRS 9. 테스트 시나리오의 메타데이터 관련 3개 시나리오가 모두 통과함

## 4. 불확실 요소 / 선(先) 확인 필요 항목
| 항목 | 불확실한 이유 | 확인 방법(스파이크/프로토타입 등) | 어느 Phase 전에 확인해야 하는가 |
|---|---|---|---|
| pydub export 직후 MP3의 기존 ID3 프레임 유무 | ffmpeg 버전에 따라 최소한의 인코더 태그가 이미 붙어 있을 수 있어, 덮어쓰기 vs 병합 전략이 달라질 수 있음 | 샘플 파일로 `AudioSegment.export` 후 `mutagen.id3.ID3()`로 직접 확인 | Phase 1 |
| 커버아트(APIC) 재삽입 시 mutagen API (`ID3.setall`/`ID3.add`) 동작 | 여러 APIC 프레임(다른 type)이 있는 경우 처리 방식 확정 필요 | 커버아트 포함 샘플 MP3로 프로토타입 작성 후 재생 프로그램에서 확인 | Phase 1 |
| WAV/FLAC/M4A의 mutagen 공통 필드 매핑 범위 | 포맷별 태그 키 이름이 상이(Vorbis Comment vs MP4 atom vs ID3) | mutagen 문서 확인 + 샘플 파일별 `mutagen.File(easy=True)` 결과 비교 | Phase 2 |

## 5. Phase 간 의존성
Phase 2는 Phase 1에서 구축한 "입력에서 메타데이터를 추출해 출력에 재삽입" 파이프라인
구조를 그대로 확장하는 것이므로 Phase 1이 끝나야 시작할 수 있다. 두 Phase 모두 기존
BPM 변환 로직(FR-1~FR-8)은 건드리지 않으므로 병행 개발 리스크는 낮지만, 순서상 Phase 1의
핵심 동작(태그 있는 MP3 → MP3)이 검증되어야 Phase 2의 예외/비-MP3 확장이 의미가 있다.

## 6. 중단 시 상태
Phase 1만 완료되고 중단되어도 기존 BPM 변환 기능은 그대로 동작하며, MP3 입력의 핵심
메타데이터 보존이라는 이번 패치의 주 목적은 이미 달성된 상태다. 태그 없는 입력이나
비-MP3 입력에서 예외가 발생하면 기존과 동일하게 오류 메시지박스로 안내되며(FR-11 적용
전 상태), 이는 기존 예외 처리 방식(SRS 7)과 동일한 수준이므로 신규 회귀는 아니다.
