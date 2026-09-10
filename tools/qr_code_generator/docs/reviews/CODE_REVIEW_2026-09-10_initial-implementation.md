---
toolname: qr_code_generator
description: qr_code_generator 최초 구현의 PRD 일치성 및 코드 품질 리뷰
status: completed
write date: 2026-09-10 22:09:30 +08:00
edit date: 2026-09-10 22:25:55 +08:00
tags: [code-review, qr_code_generator]
related doc: [../PRD.md, DOCUMENT_REVIEW_2026-09-10_PRD.md]
version: 1.1
review target: tools/qr_code_generator 작업 트리 최초 구현
reviewer: Codex
verdict: 승인
---

# Code Review: qr_code_generator / 최초 구현

## 1. 리뷰 개요

| 항목 | 내용 |
|---|---|
| 요청 목적 | 승인된 PRD와 최초 구현의 일치 여부 및 코드 품질 검증 |
| 리뷰 대상 | 기준 HEAD `3bc6921b0dbab98ec27e2045097e5aaa4ea34a18` 이후 작업 트리의 `tools/qr_code_generator/qr_code_generator.py`, `README.md`, `requirements.txt` |
| 기준 커밋 | `3bc6921b0dbab98ec27e2045097e5aaa4ea34a18` |
| 포함 범위 | 구현 코드, 직접 의존성, 실행·오류 흐름, PRD 추적성, README·requirements·TOOLS 동기화, 실행 가능한 검증 |
| 제외 범위 | 코드·설정·개발 문서 수정, 실제 사용자 QR 리더 전 기종 호환성, 비지원 OS 보장 |

대상 구현은 기준 커밋 이후의 untracked 작업 트리 파일이다. 재현 대상을 고정하기 위한 SHA-256은 다음과 같다.

| 파일 | SHA-256 |
|---|---|
| `qr_code_generator.py` | `90FD50A82F4B7B7A40976EE93CA6A55B9ED05F2ECD805394C1CB5897640B4A5C` |
| `README.md` | `79C9E9F0ECEB21CC4C9361D912F2D07F0493C1673B782F4D5F86E9515D904402` |
| `requirements.txt` | `7E1AD64E4866EC9441D1199D6CD80C233BA13CA6D79290B4D7F9D5F6651DDC07` |

## 2. 기준 문서

| 문서 | 버전/상태 | 이번 리뷰의 기준 |
|---|---|---|
| PRD | v1.0 / completed | 입력·미리보기 상태·PNG 저장·오류 처리·비범위·Windows 검증 환경 |
| PRD 문서 리뷰 | v1.1 / completed / 승인 | 승인 범위 및 구현 후 최소 검증 제안 |
| SRS | 없음 | 간단한 신규 자동화로 분류되어 해당 없음 |
| Implementation Plan | 없음 | Phase 구현이 아닌 단일 구현으로 해당 없음 |
| `AGENTS.md`, `CLAUDE.md` | 현재 기준 커밋 | 코드 리뷰 절차, 품질·안전·문서 동기화 기준 |

## 3. 요구사항 추적성

판정: `충족`, `부분 충족`, `미충족`, `확인 불가`, `해당 없음`

| 요구사항/완료 기준 | 관련 코드·테스트 | 판정 | 근거 및 비고 |
|---|---|---|---|
| 공백만 있는 입력 거부, 그 외 원문 보존 | `qr_code_generator.py:139–142`, `qr_code_generator.py:163–171` / 직접 호출 검증 | 충족 | 판정에는 `strip()`을 사용하지만 QR 생성에는 원본 `text`를 전달함 |
| L/M/Q/H 선택 및 기본 M | `qr_code_generator.py:23–29`, `qr_code_generator.py:80`, `qr_code_generator.py:105–109` / 4레벨 생성 검증 | 충족 | readonly 콤보와 상수 매핑 일치 |
| 생성 단계에서 파일을 쓰지 않고 미리보기 표시 | `qr_code_generator.py:32–46`, `qr_code_generator.py:176–194` / GUI 상태 검증 | 충족 | PIL 이미지를 메모리에 유지하고 Canvas에 표시 |
| 현재 입력·레벨과 미리보기 기준값이 같을 때만 저장 | `qr_code_generator.py:84–88`, `qr_code_generator.py:139–159`, `qr_code_generator.py:176–180`, `qr_code_generator.py:198–202` / GUI 상태 검증 | 충족 | 버튼 상태와 저장 핸들러 양쪽에서 재검사 |
| 입력 변경 및 생성 실패 후 이전 이미지 유지·저장 차단 | `qr_code_generator.py:150–159`, `qr_code_generator.py:163–188` / GUI 상태 검증 | 충족 | 기준값만 무효화하고 이미지 객체는 유지 |
| 저장 대화상자 취소 시 무변경 | `qr_code_generator.py:204–210` / 정적 분기 검토 | 충족 | 빈 경로 즉시 반환 |
| PNG 확장자 고정 | `qr_code_generator.py:204–220` / 저장 경로 모킹·경계값 검증 | 충족 | `.png`를 대소문자 무시 허용하고 그 외 경로는 `Path.with_suffix(".png")`로 정규화. CR-01 해결 |
| 기존 파일을 별도 확인 없이 교체 | `qr_code_generator.py:204–220` / 호출 인자 모킹·공식 계약 검토 | 충족 | `confirmoverwrite=False`가 명시되어 PRD 정책과 일치. CR-02 해결 |
| 신규·기존 경로 저장 실패 시 최종 경로 보호 | `qr_code_generator.py:49–66` / 정상·오류 주입 검증 | 충족 | 같은 디렉터리 임시 파일에 저장 후 `os.replace`; 실패 시 기존 바이트 유지 및 임시 파일 정리 확인 |
| 저장 완료·실패 상태 메시지 | `qr_code_generator.py:219–227` | 충족 | 상태 레이블과 메시지 상자로 결과 통지 |
| PNG와 미리보기 이미지 일치 | `qr_code_generator.py:45–46`, `qr_code_generator.py:59`, `qr_code_generator.py:176`, `qr_code_generator.py:220` / 저장 후 픽셀 비교 | 충족 | 동일 `current_qr_image` 저장, 저장 PNG를 다시 열어 픽셀 일치 확인 |
| 용량 초과 오류 | `qr_code_generator.py:32–44`, `qr_code_generator.py:170–174` / 50,000자 H 레벨 검증 | 충족 | 라이브러리 예외를 사용자 오류로 변환하고 생성 상태 무효화 |
| Windows/Tk 환경 및 로컬 의존성 | `requirements.txt:1–2`, `README.md:6–10` / import·Tk 초기화 | 충족 | Python 3.14.5, Tk 8.6.15 win32, qrcode 8.2, Pillow 12.3.0에서 검증 |
| 비범위 기능 미포함 | 구현 전체 | 충족 | vCard·꾸미기·배치·다른 코드 형식 없음 |

## 4. 발견 사항

심각도 집계: Critical 0 / High 0 / Medium 0 / Low 0. 재리뷰에서 새로운 발견 사항은 없다.

### [Medium] CR-01 — 사용자가 다른 확장자를 입력하면 PNG가 잘못된 파일명으로 저장됨

- 상태: `Resolved`
- 위치: `tools/qr_code_generator/qr_code_generator.py:204`, `tools/qr_code_generator/qr_code_generator.py:211`
- 관련 기준: `tools/qr_code_generator/docs/PRD.md:27`의 "확장자는 PNG 고정", PRD:31·60의 `.png` 이미지 파일 출력, README:18.
- 문제: 저장 대화상자의 `defaultextension=".png"`은 확장자가 없는 파일명에만 `.png`를 붙이며, 사용자가 `result.jpg`처럼 확장자를 직접 입력한 경우 이를 거부하거나 `.png`로 정규화하지 않는다. 저장 함수는 경로와 무관하게 `format="PNG"`를 강제하므로 `result.jpg`라는 이름에 PNG 바이트가 기록된다. `filetypes`는 대화상자 표시 필터이며 확장자 계약을 강제하지 않는다. [Tk `tk_getSaveFile` 공식 문서](https://www.tcl-lang.org/man/tcl8.6/TkCmd/getOpenFile.htm)
- 영향: 확장자를 기준으로 파일 형식을 판단하는 프로그램에서 열기·업로드가 실패하거나 JPEG로 오인될 수 있다. PRD가 보장한 최종 파일명 계약도 위반한다.
- 근거/재현: `save_png_atomic(image, "result.jpg")` 호출 후 파일 시그니처가 `89 50 4E 47 0D 0A 1A 0A`(PNG)인 `.jpg` 파일이 생성됨을 확인했다. GUI는 대화상자가 반환한 경로를 그대로 이 함수에 전달한다.
- 권장 방향: 대화상자 반환 직후 최종 경로의 확장자를 대소문자 무시 `.png`로 강제하거나, 다른 확장자를 명확히 거부한다. 확장자 없음·`.PNG`·다른 확장자·점으로 끝나는 이름을 테스트한다.
- 재리뷰 결과: `qr_code_generator.py:212–217`에서 대화상자 반환 경로의 확장자를 검사하고 `.png`가 아니면 `Path.with_suffix(".png")`로 변환한다. 저장 함수를 모킹하여 `.jpg`, 확장자 없음, 복합 확장자, `.png`, `.PNG`, 끝점 이름이 모두 기대한 PNG 경로로 전달됨을 확인하여 해결됨.

### [Low] CR-02 — 기존 파일 저장 시 PRD와 달리 덮어쓰기 확인창이 표시됨

- 상태: `Resolved`
- 위치: `tools/qr_code_generator/qr_code_generator.py:204`
- 관련 기준: `tools/qr_code_generator/docs/PRD.md:66`의 "별도 확인 없이 진행".
- 문제: `asksaveasfilename()` 호출에서 `confirmoverwrite`를 지정하지 않는다. 이 대화상자가 호출하는 Tk `tk_getSaveFile`은 기존 파일 선택 시 확인창을 표시하며 `confirmoverwrite` 기본값은 true이다. 현재 검증 환경도 Tk 8.6.15 win32임을 확인했다. [Tk `tk_getSaveFile` 공식 문서](https://www.tcl-lang.org/man/tcl8.6/TkCmd/getOpenFile.htm)
- 영향: 기존 파일 교체 시 문서에 없는 추가 사용자 단계가 생긴다. 확인 후 저장하면 데이터 안전성과 결과 파일에는 영향이 없지만 명시된 UX와 다르다.
- 근거/재현: 코드에는 `confirmoverwrite=False`가 없고, Tk 공식 계약상 기존 파일은 기본 확인 대상이다. 자동 GUI 테스트에서 운영체제 네이티브 대화상자를 클릭하지는 않았다.
- 권장 방향: 승인된 정책을 유지하려면 `asksaveasfilename(..., confirmoverwrite=False)`로 호출하고, 기존 파일을 성공 시에만 교체하는 현재 임시 파일 흐름은 유지한다. 안전상 확인창을 유지하려면 코드가 아니라 PRD를 먼저 변경·재승인한다.
- 재리뷰 결과: `qr_code_generator.py:204–208`에 `confirmoverwrite=False`가 추가됐다. 대화상자 호출을 모킹해 옵션이 false로 전달되는 것을 확인했고, 기존 임시 파일 후 `os.replace` 흐름은 유지되어 해결됨.

## 5. 테스트 및 검증

| 검증 항목 | 명령/방법 | 결과 | 비고 |
|---|---|---|---|
| 문법·바이트코드 컴파일 | `python -m compileall -q tools/qr_code_generator` | 통과 | 구문 오류 없음 |
| 재리뷰 문법 검사 | `python -m py_compile tools/qr_code_generator/qr_code_generator.py` | 통과 | 수정 후 구문 오류 없음 |
| 지원 환경 확인 | Python·Tk·패키지 버전 조회 및 Tk root 초기화 | 통과 | Python 3.14.5, Tk 8.6.15/win32, qrcode 8.2, Pillow 12.3.0 |
| QR 생성 기본·L/M/Q/H·용량 초과 | `build_qr_image` 직접 호출 | 통과 | 4레벨 생성, RGB 정사각 이미지, 50,000자 H 입력 오류 확인 |
| PNG 저장 및 미리보기 픽셀 일치 | 임시 디렉터리에 저장 후 Pillow 재개방·픽셀 diff | 통과 | PNG 판별 및 픽셀 차이 없음 |
| 원자적 저장 실패 | 저장 중 일부 바이트 기록 후 `OSError`를 내는 테스트 객체 주입 | 통과 | 기존 파일 바이트 보존, `.qr_tmp_*` 잔여 없음 |
| GUI 최종 경로 정규화 | 저장 대화상자와 저장 함수를 모킹해 `.jpg`·확장자 없음·복합 확장자·`.png`·`.PNG`·끝점 입력 검사 | 통과 | 모든 경로가 `.png`/`.PNG` 최종 경로로 전달됨. CR-01 해결 |
| GUI 저장 상태 전이 | 숨긴 Tk root에서 생성 → 입력 변경 → 빈 입력 생성 실패 순서 검증 | 통과 | 저장 normal → disabled, 이전 이미지 유지 및 기준값 무효화 확인 |
| 저장 대화상자 덮어쓰기 정책 | 호출 인자 모킹 + Tk 공식 문서 대조 | 통과 | `confirmoverwrite=False` 전달 확인. CR-02 해결 |
| 재리뷰 회귀 검증 | QR 4레벨·용량 초과·PNG 픽셀 일치·저장 실패 원본 보존·GUI 상태 전이 재실행 | 통과 | 수정 범위가 기존 핵심 흐름을 깨뜨리지 않음 |
| 전체 QR 디코딩 | 외부 QR 디코더로 저장 결과를 역변환 | 미실행 | 환경에 디코더가 없으며 `cv2`도 미설치. 입력 전달·동일 이미지 저장은 코드 및 픽셀 비교로 대체 검증 |
| 정적 린트 | `python -m ruff check ...` | 미실행 | ruff 미설치 |
| 환경 의존성 일관성 | `python -m pip check` | 확인 불가 | 저장소 공용 전역 환경의 `openai-whisper`가 `torch` 누락으로 실패. 대상 Tool의 qrcode/Pillow/Tk import와 직접 실행 검증은 통과 |

## 6. 문서 및 운영 점검

- [x] README의 설치·실행·기본 상태 흐름 및 PNG 저장 설명이 실제 코드와 일치한다.
- [x] 외부 서비스와 비밀값이 없어 `.env.example`은 해당 없음.
- [x] `requirements.txt`의 qrcode·Pillow가 실제 import와 일치한다. tkinter는 표준 라이브러리/Tk 설치 조건임.
- [x] `TOOLS.md`에 Tool 경로·PRD 링크가 있으며 현재 상태는 구현 리뷰 중인 개발 상태와 모순되지 않는다. 리뷰 승인 후 상태 갱신 필요.
- [x] 로그 파일은 없고 로컬 GUI 오류 메시지에 API 키·토큰 등 민감정보를 기록하지 않는다. 사용자가 선택한 로컬 경로는 완료·오류 UI에 표시된다.
- [x] 데이터 교체 대상은 저장 대화상자가 반환한 단일 경로이며, 실패 시 기존 파일을 보존하는 흐름과 오류 주입 결과를 확인했다.

## 7. 확인 필요 사항 및 잔여 위험

- 확인 필요: 없음.
- 미실행 검증과 사유: 실제 QR 리더/디코더 역변환, 네이티브 저장 대화상자 클릭 자동화, 디스크 공간 부족·권한 오류의 OS 수준 주입, 비지원 OS 검증은 환경 또는 범위 제약으로 미실행했다. ruff도 환경에 설치되어 있지 않았다.
- 잔여 위험: 자동화된 저장소 테스트가 없어 입력 보존·상태 전이·원자적 교체의 향후 회귀를 CI에서 탐지하지 못한다. 이번 리뷰에서는 직접 호출 및 오류 주입으로 핵심 경로를 검증했으며, 수정 시 §5의 사례를 단위 테스트로 남기는 것을 권장한다.
- 환경 참고: 전역 Python 환경의 `pip check`는 다른 Tool의 openai-whisper/torch 누락 때문에 실패했으므로 이 Tool의 의존성 결함으로 판정하지 않았다.

## 8. 최종 판정

- 판정: `승인`
- 근거: CR-01·CR-02가 해결됐고, 승인된 PRD의 입력·미리보기 상태·PNG 저장·무확인 교체·실패 시 원본 보존 요구사항이 구현과 일치한다. 수정된 확장자·대화상자 흐름 및 기존 핵심 흐름의 회귀 검증이 통과했으며 차단 발견 사항이 남아 있지 않다.
- 승인 전 필수 조치: 없음.

## 9. 재리뷰 이력

| 일시 | 대상 커밋 | 확인 내용 | 발견 사항 상태 | 판정 |
|---|---|---|---|---|
| 2026-09-10 22:09:30 +08:00 | HEAD `3bc6921b`, 작업 트리 최초 구현 | 표준 템플릿으로 리뷰 문서 선행 생성 | 검토 중 | pending |
| 2026-09-10 22:18:30 +08:00 | HEAD `3bc6921b`, 코드 SHA-256 `1904E2C82DF59A66BCD18103379C0357AD9908502C028D9C0B27CD010621A505` | PRD 추적성, 코드·GUI 상태, 저장 오류 주입, 문서·의존성 및 대상 원본 보존 검토 | CR-01 Open, CR-02 Open | 변경 요청 |
| 2026-09-10 22:25:55 +08:00 | HEAD `3bc6921b`, 대상 SHA-256은 §1 참조 | CR-01·CR-02 수정, 확장자 경계·대화상자 옵션·핵심 흐름 회귀 및 대상 원본 보존 검증 | CR-01 Resolved, CR-02 Resolved | 승인 |
