"""
자막 도구 통합판 (Subtitle Tool Integrated, 속도 최적화판)
==============================================================
하나의 GUI로 통합된 자막 처리 도구.

변경점 (속도 최적화):
  - faster-whisper(CTranslate2) 엔진을 기본으로 사용
    → openai-whisper 대비 동일 정확도에서 최대 4배 빠름
  - CPU int8 모드를 기본 디바이스로 사용 (저전력 GPU에서 더 빠름)
  - VAD(음성 활동 감지) 필터 기본 활성화 → 무음 구간 자동 스킵
  - GPU/CPU/Compute 모드를 GUI에서 직접 선택 가능
  - 기존 openai-whisper도 Fallback으로 유지

지원 기능 (탭 단위):
  [단일 파일]   MP4 1개 → MP3 → SRT (선택적 단계 실행)
  [폴더 일괄]   폴더 내 모든 MP4 자동 처리 (옵션: TXT까지 원클릭)
  [SRT → TXT]  자막 파일에서 타임라인 제거하여 순수 텍스트 추출
  [AI 교정]     SRT 1개를 골라 Claude AI로 자연스럽게 교정

폴더 일괄 처리 규칙:
  - 같은 이름의 MP3가 이미 있으면        → 음성 추출 생략
  - MP4가 없어도 MP3만 있으면              → 자막 생성 대상에 포함
  - 같은 이름의 SRT가 이미 있으면          → "_v2", "_v3" ... 로 버전 추가
  - 원클릭 옵션이 켜져 있으면 새 SRT를     → 동일 규칙으로 TXT까지 자동 생성

필요 패키지 설치:
  pip install faster-whisper anthropic ffmpeg-python
  (openai-whisper도 사용 가능: pip install openai-whisper)

시스템 요구사항:
  - ffmpeg 설치 필요 (https://ffmpeg.org)
  - Anthropic API Key 필요 (AI 교정 사용 시)
"""

import os
import re
import sys
import threading
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from pathlib import Path
from datetime import datetime


# ═════════════════════════════════════════════
# 전역 설정
# ═════════════════════════════════════════════
CLAUDE_MODEL = "claude-sonnet-4-6"
WHISPER_MODEL = "medium"  # tiny, base, small, medium, large

# ── 속도 최적화 기본값 (v4) ──
# 사용자 환경(MX550 2GB / i5-1335U)에서 CPU int8이 GPU fp16보다 빠름이 일반적임:
#   • MX550은 텐서 코어가 없어 fp16 가속이 거의 없음 (TU117 칩)
#   • 2GB VRAM은 medium(~1.5GB fp16)에 빡빡함
#   • i5-1335U는 12스레드 + AVX2로 faster-whisper int8과 잘 맞음
DEFAULT_ENGINE = "faster-whisper"   # "faster-whisper" or "openai-whisper"
DEFAULT_DEVICE = "cpu"              # "cpu", "cuda", "auto"
DEFAULT_COMPUTE_TYPE = "int8"       # "int8", "int8_float16", "float16", "float32"
DEFAULT_USE_VAD = True              # 무음 구간 자동 스킵 (큰 속도 향상)
DEFAULT_BEAM_SIZE = 5               # faster-whisper 기본값
DEFAULT_CPU_THREADS = 0             # 0 = 자동 (ctranslate2가 결정)

API_KEY_FILE = os.path.join(os.path.expanduser("~"), ".subtitle_tool_api_key")

# 한 자막 블록(한 줄)의 최대 글자 수
MAX_SUBTITLE_CHARS = 40

# AI 교정 청크 크기 
CHUNK_MAX_CHARS = 6000
MAX_OUTPUT_TOKENS = 16384

# Whisper 모델 캐시 (엔진/디바이스/Compute 조합별로 별도 보관)
_whisper_cache = {"key": None, "model": None}


# ═════════════════════════════════════════════
# Section 1: 음성 추출 / 자막 생성
# ═════════════════════════════════════════════

def extract_audio(mp4_path: str, mp3_path: str, log_callback=None):
    """MP4에서 MP3 음성 추출 (ffmpeg 사용)"""
    log = log_callback or print

    if not os.path.exists(mp4_path):
        raise FileNotFoundError(f"MP4 파일을 찾을 수 없습니다: {mp4_path}")

    log(f"[음성 추출] 시작: {os.path.basename(mp4_path)}")
    log(f"[음성 추출] 출력: {os.path.basename(mp3_path)}")

    cmd = [
        "ffmpeg", "-y",
        "-i", mp4_path,
        "-vn",
        "-acodec", "libmp3lame",
        "-ab", "192k",
        "-ar", "44100",
        mp3_path
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace"
        )
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg 오류:\n{result.stderr[-500:]}")
        log(f"[음성 추출] 완료! → {mp3_path}")
    except FileNotFoundError:
        raise RuntimeError(
            "ffmpeg를 찾을 수 없습니다.\n"
            "ffmpeg를 설치해주세요: https://ffmpeg.org/download.html"
        )


def _get_gpu_info():
    """GPU 정보를 dict로 반환. CUDA 없으면 None."""
    try:
        import torch
    except ImportError:
        return None
    if not torch.cuda.is_available():
        return None
    try:
        return {
            "name": torch.cuda.get_device_name(0),
            "vram_gb": torch.cuda.get_device_properties(0).total_memory / (1024 ** 3),
            "cuda_version": torch.version.cuda,
        }
    except Exception:
        return None


def _is_low_end_gpu(gpu_info: dict) -> bool:
    """저전력/저용량 GPU 감지. 이런 GPU는 CPU가 더 빠를 가능성이 높다.

    감지 기준:
      - VRAM 4GB 미만 (medium 모델 fp16에 불충분)
      - 이름에 'MX', 'P400', 'T400', 'GT ' 같은 저전력 표기 포함
    """
    if not gpu_info:
        return False
    if gpu_info["vram_gb"] < 4.0:
        return True
    name_upper = gpu_info["name"].upper()
    LOW_END_MARKERS = (" MX", "MX1", "MX2", "MX3", "MX4", "MX5",
                       " P400", " T400", " T500", " GT ")
    return any(marker in name_upper for marker in LOW_END_MARKERS)


def _detect_optimal_compute(log) -> dict:
    """현재 환경에서 권장되는 엔진/디바이스/Compute 조합을 반환 (참고용 정보).

    실제 동작은 GUI 설정값이 우선. 이 함수는 첫 실행 시 추천을 로그로 알려주기 위함.
    """
    has_faster = False
    try:
        import faster_whisper  # noqa: F401
        has_faster = True
    except ImportError:
        pass

    has_openai = False
    try:
        import whisper  # noqa: F401
        has_openai = True
    except ImportError:
        pass

    gpu = _get_gpu_info()

    log(f"[환경 감지] faster-whisper: {'✅ 설치됨' if has_faster else '❌ 미설치'}")
    log(f"[환경 감지] openai-whisper: {'✅ 설치됨' if has_openai else '❌ 미설치'}")

    if gpu:
        log(f"[환경 감지] 🎮 GPU: {gpu['name']} (VRAM {gpu['vram_gb']:.1f} GB, "
            f"CUDA {gpu['cuda_version']})")
        if _is_low_end_gpu(gpu):
            log(f"[환경 감지] ⚠️ 저전력/저용량 GPU 감지 → CPU 모드를 추천합니다")
            log(f"[환경 감지]    이유: 텐서 코어 부재 / VRAM 부족으로 CPU int8보다 느릴 수 있음")
    else:
        log(f"[환경 감지] 💻 CUDA GPU 미감지 → CPU 모드로 실행")

    # 추천 (참고만)
    if has_faster:
        if not gpu or _is_low_end_gpu(gpu):
            log("[환경 감지] 💡 추천: faster-whisper + CPU + int8")
        elif gpu["vram_gb"] >= 4.0:
            log("[환경 감지] 💡 추천: faster-whisper + GPU + float16 (또는 int8_float16)")
    elif has_openai:
        log("[환경 감지] 💡 faster-whisper 설치 권장: pip install faster-whisper "
            "(현재 대비 최대 4배 빠름)")

    return {"has_faster": has_faster, "has_openai": has_openai, "gpu": gpu}


def generate_srt(mp3_path: str, srt_path: str,
                 whisper_model: str = WHISPER_MODEL,
                 language: str = None,
                 engine: str = DEFAULT_ENGINE,
                 device: str = DEFAULT_DEVICE,
                 compute_type: str = DEFAULT_COMPUTE_TYPE,
                 use_vad: bool = DEFAULT_USE_VAD,
                 cpu_threads: int = DEFAULT_CPU_THREADS,
                 beam_size: int = DEFAULT_BEAM_SIZE,
                 log_callback=None):
    """MP3 → SRT 자막 생성. 엔진별로 적절한 함수에 디스패치."""
    log = log_callback or print

    if not os.path.exists(mp3_path):
        raise FileNotFoundError(f"MP3 파일을 찾을 수 없습니다: {mp3_path}")

    # device가 "auto"인 경우 자동 결정
    if device == "auto":
        gpu = _get_gpu_info()
        if gpu and not _is_low_end_gpu(gpu):
            device = "cuda"
        else:
            device = "cpu"
        log(f"[자막 생성] device=auto → {device.upper()} 자동 선택")

    if engine == "faster-whisper":
        return _generate_srt_faster(
            mp3_path, srt_path,
            whisper_model=whisper_model,
            language=language,
            device=device,
            compute_type=compute_type,
            use_vad=use_vad,
            cpu_threads=cpu_threads,
            beam_size=beam_size,
            log_callback=log,
        )
    elif engine == "openai-whisper":
        return _generate_srt_openai(
            mp3_path, srt_path,
            whisper_model=whisper_model,
            language=language,
            device=device,
            log_callback=log,
        )
    else:
        raise ValueError(f"알 수 없는 엔진: {engine}")


def _generate_srt_faster(mp3_path: str, srt_path: str,
                         whisper_model: str,
                         language: str,
                         device: str,
                         compute_type: str,
                         use_vad: bool,
                         cpu_threads: int,
                         beam_size: int,
                         log_callback):
    """faster-whisper(CTranslate2) 기반 자막 생성. 동일 정확도에서 최대 4배 빠름."""
    log = log_callback or print

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise RuntimeError(
            "faster-whisper 패키지가 설치되지 않았습니다.\n"
            "설치: pip install faster-whisper"
        )

    # CPU 모드에서 fp16/int8_float16 같은 GPU 전용 모드를 받으면 자동 보정
    if device == "cpu" and compute_type in ("float16", "int8_float16"):
        log(f"[자막 생성] ⚠️ CPU에서는 {compute_type} 사용 불가 → int8로 자동 변경")
        compute_type = "int8"

    # 캐시 키
    cache_key = f"faster::{whisper_model}@{device}@{compute_type}@th{cpu_threads}"

    if _whisper_cache["key"] == cache_key and _whisper_cache["model"] is not None:
        model = _whisper_cache["model"]
        log(f"[자막 생성] 캐시된 모델 재사용 ({cache_key})")
    else:
        log(f"[자막 생성] faster-whisper 모델 로딩 중... "
            f"(모델={whisper_model}, 디바이스={device.upper()}, "
            f"compute={compute_type}, threads={cpu_threads or 'auto'})")
        kwargs = {"device": device, "compute_type": compute_type}
        if device == "cpu" and cpu_threads > 0:
            kwargs["cpu_threads"] = cpu_threads
        try:
            model = WhisperModel(whisper_model, **kwargs)
        except Exception as e:
            # GPU 로드 실패 시 CPU로 자동 폴백
            if device == "cuda":
                log(f"[자막 생성] ⚠️ GPU 모델 로딩 실패 ({e}) → CPU int8로 자동 폴백")
                kwargs = {"device": "cpu", "compute_type": "int8"}
                if cpu_threads > 0:
                    kwargs["cpu_threads"] = cpu_threads
                model = WhisperModel(whisper_model, **kwargs)
                cache_key = f"faster::{whisper_model}@cpu@int8@th{cpu_threads}"
            else:
                raise

        _whisper_cache["key"] = cache_key
        _whisper_cache["model"] = model
        log(f"[자막 생성] 모델 로딩 완료!")

    log(f"[자막 생성] 음성 인식 중... → {os.path.basename(mp3_path)}"
        f"{' (VAD 필터 ON)' if use_vad else ''}")

    # transcribe 옵션
    transcribe_kwargs = {
        "beam_size": beam_size,
        "vad_filter": use_vad,
    }
    if language:
        transcribe_kwargs["language"] = language
    if use_vad:
        # 무음 200ms 이상이면 분리. 너무 짧게 잡으면 단어 사이까지 자름.
        transcribe_kwargs["vad_parameters"] = {"min_silence_duration_ms": 500}

    segments_gen, info = model.transcribe(mp3_path, **transcribe_kwargs)

    log(f"[자막 생성] 감지된 언어: {info.language} "
        f"(확률 {info.language_probability:.2f}, 길이 {info.duration:.1f}초)")

    # 제너레이터를 dict 리스트로 (openai-whisper 형식과 맞춰서 _segments_to_srt 재사용)
    segments = []
    for s in segments_gen:
        segments.append({"start": s.start, "end": s.end, "text": s.text})
        # 진행 상황 로그 (10세그먼트마다)
        if len(segments) % 10 == 0:
            log(f"[자막 생성] 진행: {len(segments)}개 세그먼트 처리됨 "
                f"(~{s.end:.0f}초 / {info.duration:.0f}초)")

    log(f"[자막 생성] 음성 인식 완료: 총 {len(segments)}개 세그먼트")

    srt_content = _segments_to_srt(segments)

    seg_count_before = len(segments)
    srt_content = _enforce_max_length_on_srt(srt_content, MAX_SUBTITLE_CHARS)
    seg_count_after = len(_parse_srt_blocks(srt_content))
    if seg_count_after > seg_count_before:
        log(f"[자막 생성] 긴 자막 분할 적용: {seg_count_before} → {seg_count_after}개 "
            f"(블록당 최대 {MAX_SUBTITLE_CHARS}자)")

    with open(srt_path, "w", encoding="utf-8") as f:
        f.write(srt_content)

    log(f"[자막 생성] 완료! 총 {seg_count_after}개 블록 → {srt_path}")
    return srt_content


def _generate_srt_openai(mp3_path: str, srt_path: str,
                         whisper_model: str,
                         language: str,
                         device: str,
                         log_callback):
    """openai-whisper 기반 자막 생성 (Fallback / 호환용)."""
    log = log_callback or print

    try:
        import whisper
    except ImportError:
        raise RuntimeError(
            "whisper 패키지가 설치되지 않았습니다.\n"
            "설치: pip install openai-whisper\n"
            "또는 faster-whisper를 사용하세요: pip install faster-whisper"
        )

    use_fp16 = (device == "cuda")
    cache_key = f"openai::{whisper_model}@{device}"

    if _whisper_cache["key"] == cache_key and _whisper_cache["model"] is not None:
        model = _whisper_cache["model"]
        log(f"[자막 생성] 캐시된 모델 재사용 ({cache_key})")
    else:
        log(f"[자막 생성] openai-whisper 모델 로딩 중... ({device.upper()} 모드)")
        model = whisper.load_model(whisper_model, device=device)
        _whisper_cache["key"] = cache_key
        _whisper_cache["model"] = model
        log(f"[자막 생성] 모델 로딩 완료! ({device.upper()})")

    log(f"[자막 생성] 음성 인식 중... → {os.path.basename(mp3_path)}")
    transcribe_options = {"verbose": False, "fp16": use_fp16}
    if language:
        transcribe_options["language"] = language

    result = model.transcribe(mp3_path, **transcribe_options)
    detected_lang = result.get("language", "unknown")
    log(f"[자막 생성] 감지된 언어: {detected_lang}")

    srt_content = _segments_to_srt(result["segments"])

    seg_count_before = len(result["segments"])
    srt_content = _enforce_max_length_on_srt(srt_content, MAX_SUBTITLE_CHARS)
    seg_count_after = len(_parse_srt_blocks(srt_content))
    if seg_count_after > seg_count_before:
        log(f"[자막 생성] 긴 자막 분할 적용: {seg_count_before} → {seg_count_after}개 "
            f"(블록당 최대 {MAX_SUBTITLE_CHARS}자)")

    with open(srt_path, "w", encoding="utf-8") as f:
        f.write(srt_content)

    log(f"[자막 생성] 완료! 총 {seg_count_after}개 블록 → {srt_path}")
    return srt_content


def _segments_to_srt(segments: list) -> str:
    """Whisper 세그먼트를 SRT 포맷 문자열로 변환"""
    lines = []
    for i, seg in enumerate(segments, start=1):
        start = _format_timestamp(seg["start"])
        end = _format_timestamp(seg["end"])
        text = seg["text"].strip()
        lines.append(f"{i}")
        lines.append(f"{start} --> {end}")
        lines.append(text)
        lines.append("")
    return "\n".join(lines)


def _format_timestamp(seconds: float) -> str:
    """초 → SRT 타임스탬프 (HH:MM:SS,mmm)"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


# ─────────────────────────────────────────────
# 자막 길이 제한 (한 블록당 최대 글자 수)
# ─────────────────────────────────────────────

def _parse_srt_timestamp_to_ms(ts: str) -> int:
    h, m, rest = ts.split(':')
    s, ms = rest.split(',')
    return int(h) * 3600000 + int(m) * 60000 + int(s) * 1000 + int(ms)


def _format_ms_to_srt_timestamp(total_ms: int) -> str:
    if total_ms < 0:
        total_ms = 0
    h = total_ms // 3600000
    total_ms %= 3600000
    m = total_ms // 60000
    total_ms %= 60000
    s = total_ms // 1000
    ms = total_ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _split_text_by_length(text: str, max_chars: int) -> list:
    """텍스트를 max_chars 이하의 여러 조각으로 자연스럽게 분할."""
    text = text.strip()
    if len(text) <= max_chars:
        return [text] if text else []

    SENTENCE_END = ['. ', '! ', '? ', '。', '！', '？', '… ', '…', '...']
    PHRASE_BREAK = [', ', '; ', '、', '，', '；', ' - ', ' — ']

    parts = []
    remaining = text

    while len(remaining) > max_chars:
        window = remaining[:max_chars]
        split_at = -1

        for marker in SENTENCE_END:
            idx = window.rfind(marker)
            if idx > max_chars * 0.4:
                split_at = max(split_at, idx + len(marker.rstrip()))

        if split_at == -1:
            for marker in PHRASE_BREAK:
                idx = window.rfind(marker)
                if idx > max_chars * 0.4:
                    split_at = max(split_at, idx + len(marker.rstrip()))

        if split_at == -1:
            idx = window.rfind(' ')
            if idx > max_chars * 0.3:
                split_at = idx

        if split_at == -1:
            split_at = max_chars

        chunk = remaining[:split_at].strip()
        if chunk:
            parts.append(chunk)
        remaining = remaining[split_at:].strip()

    if remaining:
        parts.append(remaining)

    return parts


def _split_block_by_length(block: dict, max_chars: int) -> list:
    """블록 한 개를 max_chars 이하의 여러 블록으로 분할."""
    text = ' '.join(block['text'].split()).strip()

    if len(text) <= max_chars:
        return [{
            'number': block['number'],
            'timestamp': block['timestamp'],
            'text': text,
        }]

    parts = _split_text_by_length(text, max_chars)
    if len(parts) <= 1:
        return [{
            'number': block['number'],
            'timestamp': block['timestamp'],
            'text': text,
        }]

    try:
        start_str, end_str = block['timestamp'].split(' --> ')
        start_ms = _parse_srt_timestamp_to_ms(start_str.strip())
        end_ms = _parse_srt_timestamp_to_ms(end_str.strip())
    except (ValueError, KeyError):
        return [{
            'number': block['number'],
            'timestamp': block['timestamp'],
            'text': text,
        }]

    duration_ms = max(end_ms - start_ms, 0)
    total_chars = sum(len(p) for p in parts)
    if total_chars == 0:
        return []

    new_blocks = []
    cursor_ms = start_ms
    char_cursor = 0

    for i, part in enumerate(parts):
        char_cursor += len(part)
        if i == len(parts) - 1:
            part_end_ms = end_ms
        else:
            part_end_ms = start_ms + (duration_ms * char_cursor // total_chars)

        new_blocks.append({
            'number': block['number'],
            'timestamp': (
                f"{_format_ms_to_srt_timestamp(cursor_ms)} --> "
                f"{_format_ms_to_srt_timestamp(part_end_ms)}"
            ),
            'text': part,
        })
        cursor_ms = part_end_ms

    return new_blocks


def _enforce_max_length(blocks: list, max_chars: int = MAX_SUBTITLE_CHARS) -> list:
    """모든 블록이 max_chars 이하가 되도록 분할하고 번호 재정렬."""
    result = []
    for b in blocks:
        result.extend(_split_block_by_length(b, max_chars))
    for i, b in enumerate(result, 1):
        b['number'] = str(i)
    return result


def _enforce_max_length_on_srt(srt_content: str,
                               max_chars: int = MAX_SUBTITLE_CHARS) -> str:
    blocks = _parse_srt_blocks(srt_content)
    if not blocks:
        return srt_content
    enforced = _enforce_max_length(blocks, max_chars)
    return _blocks_to_srt(enforced)


# ═════════════════════════════════════════════
# Section 2: SRT 파싱/직렬화 + AI 교정
# ═════════════════════════════════════════════

def _parse_srt_blocks(srt_content: str) -> list:
    """SRT 텍스트 → 블록 리스트"""
    raw_blocks = re.split(r'\n\s*\n', srt_content.strip())
    blocks = []
    for raw in raw_blocks:
        lines = [l for l in raw.strip().split('\n') if l.strip()]
        if len(lines) >= 3 and '-->' in lines[1]:
            blocks.append({
                'number': lines[0].strip(),
                'timestamp': lines[1].strip(),
                'text': '\n'.join(lines[2:]).strip()
            })
        elif len(lines) >= 2 and '-->' in lines[0]:
            blocks.append({
                'number': str(len(blocks) + 1),
                'timestamp': lines[0].strip(),
                'text': '\n'.join(lines[1:]).strip()
            })
    return blocks


def _blocks_to_srt(blocks: list) -> str:
    parts = []
    for b in blocks:
        parts.append(f"{b['number']}\n{b['timestamp']}\n{b['text']}")
    return "\n\n".join(parts) + "\n"


def _split_blocks_into_chunks(blocks: list, max_chars: int = CHUNK_MAX_CHARS) -> list:
    chunks = []
    current = []
    current_size = 0

    for block in blocks:
        block_text = f"{block['number']}\n{block['timestamp']}\n{block['text']}\n\n"
        block_size = len(block_text)

        if current_size + block_size > max_chars and current:
            chunks.append(current)
            current = [block]
            current_size = block_size
        else:
            current.append(block)
            current_size += block_size

    if current:
        chunks.append(current)

    return chunks


def _strip_code_fence(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        if lines[-1].strip() == "```":
            lines = lines[1:-1]
        else:
            lines = lines[1:]
        text = "\n".join(lines)
    return text.strip()


def _renumber_srt(srt_content: str) -> str:
    blocks = _parse_srt_blocks(srt_content)
    for i, b in enumerate(blocks, 1):
        b['number'] = str(i)
    return _blocks_to_srt(blocks)


def _build_system_prompt(is_chunk: bool = False, chunk_info: str = "") -> str:
    base = f"""당신은 영상 자막 교정 전문가입니다. 
사용자가 제공하는 SRT 형식의 자막 파일을 교정해야 합니다.

## 교정 규칙
1. SRT 형식(번호, 타임스탬프, 텍스트)을 반드시 유지하세요.
2. 타임스탬프는 절대 변경하지 마세요.
3. 블록 번호도 입력과 동일하게 유지하세요. (나중에 재정렬됩니다)
4. 음성 인식 오류로 보이는 단어를 문맥에 맞게 수정하세요.
5. 사용자가 제공한 영상 정보(발표자, 주제, 개요)를 참고하여 전문 용어나 고유명사를 올바르게 교정하세요.
6. 자연스러운 문장이 되도록 띄어쓰기와 맞춤법을 교정하세요.
7. 의미가 불분명한 부분은 문맥을 고려하여 가장 적절한 표현으로 수정하세요.
8. 교정된 SRT 내용만 출력하세요. 설명이나 부가 텍스트는 포함하지 마세요.
9. 입력된 모든 블록을 빠짐없이 출력하세요. 블록을 생략하거나 합치지 마세요.
10. **각 자막 블록의 텍스트는 {MAX_SUBTITLE_CHARS}자 이내로 유지하세요.** 한 블록이 한 줄을 넘지 않아야 합니다. 입력이 이미 짧다면 굳이 늘리지 마세요. 입력이 {MAX_SUBTITLE_CHARS}자에 가깝다면 그대로 두거나 더 짧게 만드세요.
11. 한 블록의 텍스트는 한 줄로 작성하세요. 블록 내부에 줄바꿈을 넣지 마세요.

## 출력 형식
수정된 SRT 내용만 그대로 출력하세요. ```이나 코드 블록 없이 순수 SRT 텍스트만 반환하세요."""

    if is_chunk:
        base += f"\n\n## 분할 처리 안내\n{chunk_info}\n현재 청크의 자막만 교정하여 출력하세요. 다른 청크는 별도로 처리됩니다."

    return base


def _call_claude_for_chunk(client, chunk_srt: str, user_prompt: str,
                           is_chunk: bool, chunk_info: str, log) -> tuple:
    """청크 하나를 Claude API로 교정."""
    import anthropic

    system_prompt = _build_system_prompt(is_chunk, chunk_info)

    user_message = f"""## 영상 정보 및 교정 지시사항
{user_prompt}

## 교정할 SRT 자막 내용
{chunk_srt}"""

    try:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=MAX_OUTPUT_TOKENS,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}]
        )

        refined = _strip_code_fence(response.content[0].text)
        stop_reason = response.stop_reason
        if stop_reason == "max_tokens":
            log(f"[AI 교정] ⚠️ 출력이 max_tokens 한계에 도달했습니다. "
                f"청크 크기를 더 줄여야 할 수 있습니다.")

        return (refined,
                response.usage.input_tokens,
                response.usage.output_tokens,
                stop_reason)

    except anthropic.AuthenticationError:
        raise RuntimeError("API Key가 유효하지 않습니다. 키를 확인해주세요.")
    except anthropic.RateLimitError:
        raise RuntimeError("API 호출 한도에 도달했습니다. 잠시 후 다시 시도해주세요.")
    except Exception as e:
        raise RuntimeError(f"AI API 호출 실패: {str(e)}")


def refine_srt_with_ai(srt_content: str, user_prompt: str, api_key: str,
                       log_callback=None,
                       chunk_max_chars: int = CHUNK_MAX_CHARS) -> str:
    """Claude AI를 활용한 SRT 자막 교정 (긴 자막은 자동 분할 처리)"""
    log = log_callback or print

    try:
        import anthropic
    except ImportError:
        raise RuntimeError(
            "anthropic 패키지가 설치되지 않았습니다.\n"
            "설치: pip install anthropic"
        )

    if not api_key or api_key.strip() == "":
        raise ValueError("Anthropic API Key가 설정되지 않았습니다.")

    blocks = _parse_srt_blocks(srt_content)
    if not blocks:
        raise ValueError("SRT 파일에서 유효한 블록을 찾을 수 없습니다.")

    log(f"[AI 교정] 총 {len(blocks)}개 자막 블록 파싱 완료")

    chunks = _split_blocks_into_chunks(blocks, chunk_max_chars)
    total_chunks = len(chunks)

    if total_chunks == 1:
        log(f"[AI 교정] 자막이 짧아 단일 호출로 처리합니다.")
    else:
        log(f"[AI 교정] 자막이 길어 {total_chunks}개 청크로 분할합니다. "
            f"(청크당 약 {chunk_max_chars}자)")

    client = anthropic.Anthropic(api_key=api_key.strip())

    refined_chunks = []
    total_input_tokens = 0
    total_output_tokens = 0

    for i, chunk_blocks in enumerate(chunks, start=1):
        chunk_srt = _blocks_to_srt(chunk_blocks)
        first_num = chunk_blocks[0]['number']
        last_num = chunk_blocks[-1]['number']

        log(f"[AI 교정] 청크 {i}/{total_chunks} 처리 중... "
            f"(블록 #{first_num} ~ #{last_num}, {len(chunk_blocks)}개 블록, "
            f"{len(chunk_srt)}자)")

        chunk_info = (
            f"전체 자막은 {total_chunks}개 청크로 나뉘어 처리되며, "
            f"이번은 {i}번째 청크입니다 (블록 #{first_num}~#{last_num})."
        )

        refined, in_tok, out_tok, stop_reason = _call_claude_for_chunk(
            client, chunk_srt, user_prompt,
            is_chunk=(total_chunks > 1),
            chunk_info=chunk_info,
            log=log
        )

        if stop_reason == "max_tokens" and len(chunk_blocks) > 1:
            log(f"[AI 교정] ↻ 청크 {i} 출력이 잘려서 절반 크기로 재시도합니다.")
            half = len(chunk_blocks) // 2
            sub_chunks = [chunk_blocks[:half], chunk_blocks[half:]]
            sub_refined_parts = []
            for j, sub_blocks in enumerate(sub_chunks, 1):
                sub_srt = _blocks_to_srt(sub_blocks)
                log(f"[AI 교정]   ↳ 하위 청크 {j}/2 처리 중 ({len(sub_blocks)}개 블록)")
                sub_info = (
                    f"상위 청크 {i}을 다시 절반으로 나눈 {j}/2 부분입니다."
                )
                sub_refined, sub_in, sub_out, _ = _call_claude_for_chunk(
                    client, sub_srt, user_prompt,
                    is_chunk=True, chunk_info=sub_info, log=log
                )
                sub_refined_parts.append(sub_refined)
                total_input_tokens += sub_in
                total_output_tokens += sub_out
            refined = "\n\n".join(sub_refined_parts)
        else:
            total_input_tokens += in_tok
            total_output_tokens += out_tok

        refined_chunks.append(refined)
        log(f"[AI 교정] 청크 {i}/{total_chunks} 완료 "
            f"(입력 {in_tok}토큰, 출력 {out_tok}토큰)")

    log(f"[AI 교정] 모든 청크 처리 완료. 결과 병합 및 번호 재정렬 중...")
    combined = "\n\n".join(refined_chunks)
    final_srt = _renumber_srt(combined)

    pre_blocks = _parse_srt_blocks(final_srt)
    final_srt = _enforce_max_length_on_srt(final_srt, MAX_SUBTITLE_CHARS)
    final_blocks = _parse_srt_blocks(final_srt)
    if len(final_blocks) > len(pre_blocks):
        log(f"[AI 교정] 길이 초과 블록 후처리 분할: "
            f"{len(pre_blocks)} → {len(final_blocks)}개 "
            f"(블록당 최대 {MAX_SUBTITLE_CHARS}자)")

    log(f"[AI 교정] ✅ 최종 결과: {len(final_blocks)}개 블록 "
        f"(원본 {len(blocks)}개 → 결과 {len(final_blocks)}개)")
    log(f"[AI 교정] 누적 토큰 사용량: "
        f"입력 {total_input_tokens:,} / 출력 {total_output_tokens:,}")

    if len(final_blocks) < len(blocks):
        log(f"[AI 교정] ⚠️ 블록 수가 원본보다 적습니다. "
            f"AI가 일부 블록을 생략/병합했을 수 있습니다.")

    return final_srt


# ═════════════════════════════════════════════
# Section 3: SRT → TXT 변환 (srt_to_txt.py 통합)
# ═════════════════════════════════════════════

# SRT 타이밍 라인 패턴 (예: 00:00:01,000 --> 00:00:04,000)
_TIMING_PATTERN = re.compile(
    r"\d{2}:\d{2}:\d{2}[,.]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[,.]\d{3}"
)
# 자막 번호 라인
_INDEX_PATTERN = re.compile(r"^\d+$")
# HTML 태그
_TAG_PATTERN = re.compile(r"<[^>]+>")


def srt_to_text(srt_content: str, keep_blank_lines: bool = True) -> str:
    """SRT 텍스트를 받아 타임스탬프/번호 제거된 순수 텍스트로 변환."""
    lines = srt_content.splitlines()
    result = []
    prev_blank = False

    for line in lines:
        stripped = line.strip()

        if _TIMING_PATTERN.search(stripped):
            continue
        if _INDEX_PATTERN.match(stripped):
            continue

        if not stripped:
            if keep_blank_lines and not prev_blank and result:
                result.append("")
                prev_blank = True
            continue

        cleaned = _TAG_PATTERN.sub("", stripped)
        result.append(cleaned)
        prev_blank = False

    while result and not result[-1]:
        result.pop()

    return "\n".join(result)


def read_srt(path: Path) -> str:
    """여러 인코딩을 시도하여 SRT 파일을 읽음."""
    encodings = ["utf-8-sig", "utf-8", "cp949", "euc-kr", "utf-16"]
    last_error = None
    for enc in encodings:
        try:
            return path.read_text(encoding=enc)
        except UnicodeDecodeError as e:
            last_error = e
            continue
    raise UnicodeDecodeError(
        f"지원하는 인코딩으로 파일을 읽을 수 없습니다: {path}"
    ) from last_error


def convert_srt_file_to_txt(srt_path, output_dir=None,
                            keep_blank_lines: bool = True,
                            log_callback=None) -> Path:
    """단일 SRT → TXT 변환. 결과 경로 반환."""
    log = log_callback or print
    srt_path = Path(srt_path)
    if not srt_path.exists():
        raise FileNotFoundError(f"파일이 존재하지 않습니다: {srt_path}")

    content = read_srt(srt_path)
    text = srt_to_text(content, keep_blank_lines=keep_blank_lines)

    if output_dir is None:
        target = srt_path.with_suffix(".txt")
    else:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / (srt_path.stem + ".txt")

    out_path = get_versioned_path(target)
    out_path.write_text(text, encoding="utf-8")
    if out_path != target:
        log(f"[TXT 변환] 동일 파일 존재 → 버전 추가: {out_path.name}")
    log(f"[TXT 변환] 완료: {srt_path.name} → {out_path.name}")
    return out_path


# ═════════════════════════════════════════════
# Section 4: 폴더 일괄 처리 헬퍼
# ═════════════════════════════════════════════

def get_versioned_path(target: Path) -> Path:
    """대상 경로가 이미 존재하면 _v2, _v3 ... 접미사를 붙여 새 경로 반환.
    존재하지 않으면 원래 경로를 그대로 반환."""
    target = Path(target)
    if not target.exists():
        return target

    base = target.stem
    ext = target.suffix
    parent = target.parent

    version = 2
    while True:
        new_path = parent / f"{base}_v{version}{ext}"
        if not new_path.exists():
            return new_path
        version += 1


def scan_folder_for_pipeline(folder: Path) -> dict:
    """폴더를 스캔해 처리 계획을 만든다.

    반환: {
        'mp4_to_extract':  [Path, ...]   # MP3가 없어 추출이 필요한 MP4들
        'mp4_skipped':     [Path, ...]   # 이미 MP3가 있어 스킵될 MP4들
        'mp3_to_transcribe': [Path, ...] # 자막 생성 대상 (= 모든 MP3)
    }
    """
    folder = Path(folder)
    mp4_files = sorted([p for p in folder.glob("*.mp4") if p.is_file()])
    # 대소문자 다른 확장자도 포함
    mp4_files += sorted([p for p in folder.glob("*.MP4") if p.is_file()
                         and p not in mp4_files])

    mp4_to_extract = []
    mp4_skipped = []
    for mp4 in mp4_files:
        mp3 = mp4.with_suffix(".mp3")
        if mp3.exists():
            mp4_skipped.append(mp4)
        else:
            mp4_to_extract.append(mp4)

    # 이 시점에서 폴더 내 "처리 시점에 존재할" MP3 목록 = 기존 MP3 + 곧 만들어질 MP3
    mp3_files_existing = sorted([p for p in folder.glob("*.mp3") if p.is_file()])
    mp3_files_new = [m.with_suffix(".mp3") for m in mp4_to_extract]
    mp3_all = sorted(set(mp3_files_existing) | set(mp3_files_new))

    return {
        "mp4_to_extract": mp4_to_extract,
        "mp4_skipped": mp4_skipped,
        "mp3_to_transcribe": mp3_all,
    }


def folder_pipeline(folder: Path, whisper_model: str, language,
                    generate_txt: bool = False,
                    log_callback=None,
                    keep_blank_lines: bool = True,
                    engine: str = DEFAULT_ENGINE,
                    device: str = DEFAULT_DEVICE,
                    compute_type: str = DEFAULT_COMPUTE_TYPE,
                    use_vad: bool = DEFAULT_USE_VAD,
                    cpu_threads: int = DEFAULT_CPU_THREADS,
                    beam_size: int = DEFAULT_BEAM_SIZE) -> dict:
    """폴더 일괄 처리 메인 루틴.

    1) 폴더 내 MP4 → MP3 추출 (MP3 있으면 스킵)
    2) 폴더 내 모든 MP3 → SRT 생성 (SRT 충돌 시 _v2, _v3 ... 로 저장)
    3) generate_txt=True 이면 새로 만든 SRT 각각을 TXT로 변환
    """
    log = log_callback or print
    folder = Path(folder)

    plan = scan_folder_for_pipeline(folder)

    log("=" * 50)
    log(f"[폴더 일괄] 대상 폴더: {folder}")
    log(f"[폴더 일괄] 엔진: {engine} / 디바이스: {device} / compute: {compute_type} "
        f"/ VAD: {'ON' if use_vad else 'OFF'}")
    log(f"[폴더 일괄] MP3 추출 대상: {len(plan['mp4_to_extract'])}개 / "
        f"이미 MP3 있어 스킵: {len(plan['mp4_skipped'])}개")
    log(f"[폴더 일괄] 자막 생성 대상 MP3: {len(plan['mp3_to_transcribe'])}개")
    log(f"[폴더 일괄] TXT 변환 옵션: {'ON' if generate_txt else 'OFF'}")
    log("=" * 50)

    # 1) MP4 → MP3
    extract_ok, extract_fail = 0, 0
    for mp4 in plan["mp4_to_extract"]:
        mp3 = mp4.with_suffix(".mp3")
        try:
            extract_audio(str(mp4), str(mp3), log)
            extract_ok += 1
        except Exception as e:
            extract_fail += 1
            log(f"[음성 추출] ❌ 실패 ({mp4.name}): {e}")

    for mp4 in plan["mp4_skipped"]:
        log(f"[음성 추출] ⏭️ 스킵 (MP3 이미 존재): {mp4.name}")

    # 2) MP3 → SRT
    new_srts = []
    transcribe_ok, transcribe_fail = 0, 0
    # 이 시점의 실제 폴더 상태를 다시 스캔 (방금 만든 MP3 포함)
    mp3_files_now = sorted([p for p in folder.glob("*.mp3") if p.is_file()])

    for mp3 in mp3_files_now:
        target_srt = mp3.with_suffix(".srt")
        srt_path = get_versioned_path(target_srt)
        if srt_path != target_srt:
            log(f"[자막 생성] 동일 SRT 존재 → 버전 추가: {srt_path.name}")
        try:
            generate_srt(str(mp3), str(srt_path),
                         whisper_model=whisper_model,
                         language=language,
                         engine=engine,
                         device=device,
                         compute_type=compute_type,
                         use_vad=use_vad,
                         cpu_threads=cpu_threads,
                         beam_size=beam_size,
                         log_callback=log)
            new_srts.append(srt_path)
            transcribe_ok += 1
        except Exception as e:
            transcribe_fail += 1
            log(f"[자막 생성] ❌ 실패 ({mp3.name}): {e}")

    # 3) 옵션: 새 SRT → TXT
    txt_ok, txt_fail = 0, 0
    new_txts = []
    if generate_txt:
        for srt in new_srts:
            try:
                out = convert_srt_file_to_txt(srt,
                                              keep_blank_lines=keep_blank_lines,
                                              log_callback=log)
                new_txts.append(out)
                txt_ok += 1
            except Exception as e:
                txt_fail += 1
                log(f"[TXT 변환] ❌ 실패 ({srt.name}): {e}")

    log("=" * 50)
    log(f"[폴더 일괄] 결과 요약")
    log(f"  MP3 추출: 성공 {extract_ok} / 실패 {extract_fail}")
    log(f"  SRT 생성: 성공 {transcribe_ok} / 실패 {transcribe_fail}")
    if generate_txt:
        log(f"  TXT 변환: 성공 {txt_ok} / 실패 {txt_fail}")
    log("=" * 50)

    return {
        "extracted": extract_ok,
        "extracted_failed": extract_fail,
        "transcribed": transcribe_ok,
        "transcribed_failed": transcribe_fail,
        "txt_converted": txt_ok,
        "txt_failed": txt_fail,
        "new_srts": new_srts,
        "new_txts": new_txts,
    }


def folder_srt_to_txt(folder: Path,
                      keep_blank_lines: bool = True,
                      log_callback=None) -> list:
    """폴더 내 모든 SRT → TXT 일괄 변환."""
    log = log_callback or print
    folder = Path(folder)
    srt_files = sorted([p for p in folder.rglob("*.srt") if p.is_file()])

    log(f"[SRT→TXT] 폴더 스캔 완료: {len(srt_files)}개 SRT 파일")
    converted = []
    for srt in srt_files:
        try:
            out = convert_srt_file_to_txt(srt,
                                          keep_blank_lines=keep_blank_lines,
                                          log_callback=log)
            converted.append(out)
        except Exception as e:
            log(f"[SRT→TXT] ❌ 실패 ({srt.name}): {e}")

    log(f"[SRT→TXT] 일괄 완료: {len(converted)}/{len(srt_files)}개 변환")
    return converted


# ═════════════════════════════════════════════
# Section 5: GUI (탭 기반 통합)
# ═════════════════════════════════════════════

class SubtitleToolApp:
    """탭 기반 통합 자막 도구.
    - 단일 파일 / 폴더 일괄 / SRT→TXT / AI 교정 4개 탭
    - 옵션(Whisper 모델·언어·API Key)과 로그는 모든 탭이 공유
    """

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("자막 도구 통합 v4  |  faster-whisper 속도 최적화 + AI 교정")
        self.root.geometry("1080x920")
        self.root.minsize(1000, 820)
        self.root.configure(bg="#f5f5f5")

        # 스타일
        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass
        self._configure_styles()

        # ── 공유 변수 ──
        # 옵션
        self.whisper_model = tk.StringVar(value=WHISPER_MODEL)
        self.language = tk.StringVar(value="ko")
        self.api_key = tk.StringVar()
        # ── v4 신규: 속도 최적화 옵션 ──
        self.engine = tk.StringVar(value=DEFAULT_ENGINE)
        self.device = tk.StringVar(value=DEFAULT_DEVICE)
        self.compute_type = tk.StringVar(value=DEFAULT_COMPUTE_TYPE)
        self.use_vad = tk.BooleanVar(value=DEFAULT_USE_VAD)
        self.cpu_threads = tk.IntVar(value=DEFAULT_CPU_THREADS)
        self.beam_size = tk.IntVar(value=DEFAULT_BEAM_SIZE)

        # 단일 파일 탭
        self.mp4_path = tk.StringVar()
        self.mp3_name = tk.StringVar()
        self.srt_name = tk.StringVar()

        # 폴더 일괄 탭
        self.batch_folder = tk.StringVar()
        self.batch_make_txt = tk.BooleanVar(value=False)

        # SRT → TXT 탭
        self.srt2txt_folder = tk.StringVar()
        self.keep_blank_lines = tk.BooleanVar(value=True)

        # AI 교정 탭
        self.ai_srt_path = tk.StringVar()

        # 작업 상태
        self.is_running = False

        # API 키 자동 로드
        self._load_api_key()

        # UI 빌드
        self._build_ui()

        # 시작 시 환경 진단 1회 실행 (UI 준비 완료 후)
        self.root.after(200, lambda: _detect_optimal_compute(self._log))

    # ── 스타일 ──
    def _configure_styles(self):
        self.style.configure("Title.TLabel", font=("맑은 고딕", 14, "bold"),
                             background="#f5f5f5")
        self.style.configure("Section.TLabelframe.Label",
                             font=("맑은 고딕", 10, "bold"))
        self.style.configure("Action.TButton", font=("맑은 고딕", 10, "bold"),
                             padding=(15, 8))
        self.style.configure("Small.TButton", font=("맑은 고딕", 9),
                             padding=(8, 4))
        self.style.configure("TNotebook.Tab", font=("맑은 고딕", 10), padding=(16, 6))

    # ── 전체 UI ──
    def _build_ui(self):
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill=tk.BOTH, expand=True)

        # 제목
        ttk.Label(main, text="🎬 자막 도구 통합 v4  |  속도 최적화 (faster-whisper)",
                  style="Title.TLabel").pack(pady=(0, 8))

        # ── 공통 옵션 (상단) ──
        opt_frame = ttk.LabelFrame(main, text="⚙️ 공통 옵션 (모든 탭 공유)",
                                   padding=10, style="Section.TLabelframe")
        opt_frame.pack(fill=tk.X, pady=(0, 8))
        self._build_options_section(opt_frame)

        # ── 탭 ──
        self.notebook = ttk.Notebook(main)
        self.notebook.pack(fill=tk.X, pady=(0, 8))

        # 탭 1: 단일 파일
        tab_single = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab_single, text="📄 단일 파일")
        self._build_tab_single(tab_single)

        # 탭 2: 폴더 일괄
        tab_folder = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab_folder, text="📂 폴더 일괄")
        self._build_tab_folder(tab_folder)

        # 탭 3: SRT → TXT
        tab_srt2txt = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab_srt2txt, text="📝 SRT → TXT")
        self._build_tab_srt2txt(tab_srt2txt)

        # 탭 4: AI 교정
        tab_ai = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab_ai, text="🤖 AI 교정")
        self._build_tab_ai(tab_ai)

        # ── 로그 ──
        log_frame = ttk.LabelFrame(main, text="📋 작업 로그",
                                   padding=5, style="Section.TLabelframe")
        log_frame.pack(fill=tk.BOTH, expand=True)
        self._build_log_section(log_frame)

    # ── 공통 옵션 ──
    def _build_options_section(self, parent):
        # 1행: 모델/언어/API 키 (기존)
        row1 = ttk.Frame(parent)
        row1.pack(fill=tk.X, pady=(0, 4))

        ttk.Label(row1, text="Whisper 모델:").pack(side=tk.LEFT, padx=(0, 5))
        models = ["tiny", "base", "small", "medium", "large"]
        ttk.Combobox(row1, textvariable=self.whisper_model,
                     values=models, width=10, state="readonly"
                     ).pack(side=tk.LEFT, padx=(0, 20))

        ttk.Label(row1, text="언어:").pack(side=tk.LEFT, padx=(0, 5))
        languages = ["auto", "ko", "en", "ja", "zh"]
        ttk.Combobox(row1, textvariable=self.language,
                     values=languages, width=8, state="readonly"
                     ).pack(side=tk.LEFT, padx=(0, 20))

        ttk.Label(row1, text="API Key:").pack(side=tk.LEFT, padx=(0, 5))
        ttk.Entry(row1, textvariable=self.api_key, show="•", width=30).pack(
            side=tk.LEFT, padx=(0, 5))
        ttk.Button(row1, text="저장", command=self._save_api_key,
                   style="Small.TButton").pack(side=tk.LEFT)

        # 2행: 엔진/디바이스/Compute/스레드/VAD (v4 신규 - 속도 최적화)
        row2 = ttk.Frame(parent)
        row2.pack(fill=tk.X, pady=(2, 0))

        ttk.Label(row2, text="엔진:").pack(side=tk.LEFT, padx=(0, 5))
        engines = ["faster-whisper", "openai-whisper"]
        ttk.Combobox(row2, textvariable=self.engine, values=engines,
                     width=15, state="readonly"
                     ).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(row2, text="디바이스:").pack(side=tk.LEFT, padx=(0, 5))
        devices = ["cpu", "cuda", "auto"]
        ttk.Combobox(row2, textvariable=self.device, values=devices,
                     width=6, state="readonly"
                     ).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(row2, text="Compute:").pack(side=tk.LEFT, padx=(0, 5))
        compute_types = ["int8", "int8_float16", "float16", "float32"]
        ttk.Combobox(row2, textvariable=self.compute_type, values=compute_types,
                     width=12, state="readonly"
                     ).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(row2, text="스레드:").pack(side=tk.LEFT, padx=(0, 5))
        ttk.Spinbox(row2, from_=0, to=32, width=4,
                    textvariable=self.cpu_threads
                    ).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Label(row2, text="(0=자동)", foreground="gray"
                  ).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Checkbutton(row2, text="VAD 필터 (무음 스킵)",
                        variable=self.use_vad
                        ).pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(row2, text="환경 감지", command=self._detect_env,
                   style="Small.TButton"
                   ).pack(side=tk.LEFT)

    def _detect_env(self):
        """현재 환경(GPU/CPU/엔진 설치 상태)을 진단하고 추천을 로그에 출력."""
        _detect_optimal_compute(self._log)

    # ── 탭 1: 단일 파일 ──
    def _build_tab_single(self, parent):
        # 파일 입력
        file_frame = ttk.LabelFrame(parent, text="📁 파일 설정",
                                    padding=10, style="Section.TLabelframe")
        file_frame.pack(fill=tk.X, pady=(0, 8))

        row1 = ttk.Frame(file_frame)
        row1.pack(fill=tk.X, pady=2)
        ttk.Label(row1, text="MP4 파일:", width=12, anchor="e").pack(side=tk.LEFT)
        ttk.Entry(row1, textvariable=self.mp4_path).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 5))
        ttk.Button(row1, text="찾아보기", command=self._browse_mp4,
                   style="Small.TButton").pack(side=tk.LEFT)

        row2 = ttk.Frame(file_frame)
        row2.pack(fill=tk.X, pady=2)
        ttk.Label(row2, text="MP3 파일명:", width=12, anchor="e").pack(side=tk.LEFT)
        ttk.Entry(row2, textvariable=self.mp3_name).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 5))
        ttk.Label(row2, text="(MP4와 같은 폴더에 저장)",
                  foreground="gray").pack(side=tk.LEFT)

        row3 = ttk.Frame(file_frame)
        row3.pack(fill=tk.X, pady=2)
        ttk.Label(row3, text="SRT 파일명:", width=12, anchor="e").pack(side=tk.LEFT)
        ttk.Entry(row3, textvariable=self.srt_name).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 5))
        ttk.Label(row3, text="(MP4와 같은 폴더에 저장)",
                  foreground="gray").pack(side=tk.LEFT)

        # 작업 버튼
        btn_frame = ttk.LabelFrame(parent, text="▶ 작업 실행",
                                   padding=10, style="Section.TLabelframe")
        btn_frame.pack(fill=tk.X)
        btn_row = ttk.Frame(btn_frame)
        btn_row.pack(fill=tk.X)

        self.btn_all = ttk.Button(
            btn_row, text="🔄 전체 작업\n(MP4 → MP3 → SRT)",
            command=self._run_single_all, style="Action.TButton")
        self.btn_all.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        self.btn_extract = ttk.Button(
            btn_row, text="🎵 음성 추출\n(MP4 → MP3)",
            command=self._run_single_extract, style="Action.TButton")
        self.btn_extract.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        self.btn_transcribe = ttk.Button(
            btn_row, text="📝 자막 생성\n(MP3 → SRT)",
            command=self._run_single_transcribe, style="Action.TButton")
        self.btn_transcribe.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

    # ── 탭 2: 폴더 일괄 ──
    def _build_tab_folder(self, parent):
        # 폴더 선택
        folder_frame = ttk.LabelFrame(parent, text="📁 대상 폴더",
                                      padding=10, style="Section.TLabelframe")
        folder_frame.pack(fill=tk.X, pady=(0, 8))

        row1 = ttk.Frame(folder_frame)
        row1.pack(fill=tk.X, pady=2)
        ttk.Label(row1, text="폴더:", width=12, anchor="e").pack(side=tk.LEFT)
        ttk.Entry(row1, textvariable=self.batch_folder).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 5))
        ttk.Button(row1, text="폴더 선택", command=self._browse_batch_folder,
                   style="Small.TButton").pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(row1, text="미리보기 / 스캔",
                   command=self._preview_batch,
                   style="Small.TButton").pack(side=tk.LEFT)

        # 옵션
        opt_frame = ttk.LabelFrame(parent, text="⚙️ 처리 규칙 & 옵션",
                                   padding=10, style="Section.TLabelframe")
        opt_frame.pack(fill=tk.X, pady=(0, 8))

        rules = (
            "▸ 동일 이름의 MP3가 있으면 음성 추출은 자동 생략됩니다.\n"
            "▸ MP4 없는 단독 MP3 파일도 자막 생성 대상에 포함됩니다.\n"
            "▸ 동일 이름의 SRT가 있으면 _v2, _v3 ... 으로 버전 추가하여 저장합니다."
        )
        ttk.Label(opt_frame, text=rules, foreground="#444",
                  justify="left").pack(anchor=tk.W, pady=(0, 6))

        ttk.Checkbutton(opt_frame,
                        text="원클릭 모드: 새로 만든 SRT 각각을 TXT로 자동 변환 "
                             "(MP4 → MP3 → SRT → TXT)",
                        variable=self.batch_make_txt
                        ).pack(anchor=tk.W)

        # 실행 버튼
        btn_frame = ttk.LabelFrame(parent, text="▶ 작업 실행",
                                   padding=10, style="Section.TLabelframe")
        btn_frame.pack(fill=tk.X)
        btn_row = ttk.Frame(btn_frame)
        btn_row.pack(fill=tk.X)

        self.btn_batch_run = ttk.Button(
            btn_row, text="🚀 폴더 일괄 처리 실행",
            command=self._run_batch_folder, style="Action.TButton")
        self.btn_batch_run.pack(side=tk.LEFT, fill=tk.X, expand=True)

    # ── 탭 3: SRT → TXT ──
    def _build_tab_srt2txt(self, parent):
        # 단일 파일 변환
        single_frame = ttk.LabelFrame(parent, text="📄 단일/다중 파일 변환",
                                      padding=10, style="Section.TLabelframe")
        single_frame.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(single_frame,
                  text="여러 SRT 파일을 한꺼번에 선택할 수 있습니다.",
                  foreground="#444").pack(anchor=tk.W, pady=(0, 6))
        ttk.Button(single_frame, text="📁 SRT 파일 선택 (다중 가능)",
                   command=self._run_srt2txt_files,
                   style="Action.TButton"
                   ).pack(anchor=tk.W)

        # 폴더 변환
        folder_frame = ttk.LabelFrame(parent, text="📂 폴더 일괄 변환",
                                      padding=10, style="Section.TLabelframe")
        folder_frame.pack(fill=tk.X, pady=(0, 8))

        row = ttk.Frame(folder_frame)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="폴더:", width=8, anchor="e").pack(side=tk.LEFT)
        ttk.Entry(row, textvariable=self.srt2txt_folder).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 5))
        ttk.Button(row, text="폴더 선택", command=self._browse_srt2txt_folder,
                   style="Small.TButton").pack(side=tk.LEFT)

        ttk.Label(folder_frame,
                  text="(폴더 및 하위 폴더의 모든 .srt 파일을 변환합니다.)",
                  foreground="gray").pack(anchor=tk.W, pady=(4, 6))

        ttk.Button(folder_frame, text="📂 폴더 SRT 일괄 변환",
                   command=self._run_srt2txt_folder,
                   style="Action.TButton").pack(anchor=tk.W)

        # 공통 옵션
        opt_frame = ttk.LabelFrame(parent, text="⚙️ 변환 옵션",
                                   padding=10, style="Section.TLabelframe")
        opt_frame.pack(fill=tk.X)
        ttk.Checkbutton(opt_frame, text="자막 사이의 빈 줄 유지",
                        variable=self.keep_blank_lines
                        ).pack(anchor=tk.W)
        ttk.Label(opt_frame,
                  text="※ 결과 TXT는 원본과 같은 폴더에 저장. "
                       "동일 이름이 있으면 _v2, _v3 ... 로 버전 추가.",
                  foreground="gray").pack(anchor=tk.W, pady=(4, 0))

    # ── 탭 4: AI 교정 ──
    def _build_tab_ai(self, parent):
        # 파일 선택
        file_frame = ttk.LabelFrame(parent, text="📁 교정할 SRT 파일",
                                    padding=10, style="Section.TLabelframe")
        file_frame.pack(fill=tk.X, pady=(0, 8))

        row = ttk.Frame(file_frame)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text="SRT:", width=8, anchor="e").pack(side=tk.LEFT)
        ttk.Entry(row, textvariable=self.ai_srt_path).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 5))
        ttk.Button(row, text="찾아보기", command=self._browse_ai_srt,
                   style="Small.TButton").pack(side=tk.LEFT)

        ttk.Label(file_frame,
                  text="※ 교정 결과는 같은 폴더에 \"_refined.srt\"로 저장됩니다.",
                  foreground="gray").pack(anchor=tk.W, pady=(4, 0))

        # 영상 정보 입력
        prompt_frame = ttk.LabelFrame(
            parent, text="📝 영상 정보 / 교정 지시사항",
            padding=10, style="Section.TLabelframe")
        prompt_frame.pack(fill=tk.BOTH, expand=False, pady=(0, 8))

        ttk.Label(prompt_frame,
                  text="발표자, 주제, 개요, 전문 용어 등을 입력하면 교정 정확도가 올라갑니다."
                  ).pack(anchor=tk.W, pady=(0, 4))

        self.prompt_text = scrolledtext.ScrolledText(
            prompt_frame, height=6, font=("맑은 고딕", 10), wrap=tk.WORD)
        self.prompt_text.pack(fill=tk.X)

        default_prompt = (
            "- 발표자: 업무의 잔머리 채널 운영자 잔마왕 \n"
            "- 주요 주제: \n"
            "- 개략적 개요: \n"
            "- 주요 전문 용어/고유명사: \n"
            "- 추가 교정 지시사항: "
        )
        self.prompt_text.insert("1.0", default_prompt)

        # 실행 버튼
        btn_frame = ttk.LabelFrame(parent, text="▶ 작업 실행",
                                   padding=10, style="Section.TLabelframe")
        btn_frame.pack(fill=tk.X)
        self.btn_ai = ttk.Button(
            btn_frame, text="🤖 AI 자막 교정 실행",
            command=self._run_ai_refine, style="Action.TButton")
        self.btn_ai.pack(anchor=tk.W)

    # ── 로그 영역 ──
    def _build_log_section(self, parent):
        self.log_text = scrolledtext.ScrolledText(
            parent, height=10, font=("Consolas", 9), bg="#1e1e1e", fg="#d4d4d4",
            insertbackground="white", wrap=tk.WORD, state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True)

        ttk.Button(parent, text="로그 지우기", command=self._clear_log,
                   style="Small.TButton").pack(anchor=tk.E, pady=(3, 0))

    # ═════════════════════════════════════════════
    # 이벤트 핸들러: 단일 파일 탭
    # ═════════════════════════════════════════════
    def _browse_mp4(self):
        path = filedialog.askopenfilename(
            title="MP4 파일 선택",
            filetypes=[("MP4 파일", "*.mp4"), ("모든 파일", "*.*")]
        )
        if path:
            self.mp4_path.set(path)
            stem = Path(path).stem
            folder = str(Path(path).parent)
            self.mp3_name.set(os.path.join(folder, f"{stem}.mp3"))
            self.srt_name.set(os.path.join(folder, f"{stem}.srt"))

    def _get_mp3_path(self) -> str:
        mp3 = self.mp3_name.get().strip()
        if not mp3:
            raise ValueError("MP3 파일명이 설정되지 않았습니다.")
        if not mp3.lower().endswith(".mp3"):
            mp3 += ".mp3"
        return mp3

    def _get_srt_path(self) -> str:
        srt = self.srt_name.get().strip()
        if not srt:
            raise ValueError("SRT 파일명이 설정되지 않았습니다.")
        if not srt.lower().endswith(".srt"):
            srt += ".srt"
        return srt

    def _run_single_extract(self):
        mp4 = self.mp4_path.get().strip()
        if not mp4:
            messagebox.showwarning("경고", "MP4 파일을 선택해주세요.")
            return
        try:
            mp3 = self._get_mp3_path()
        except ValueError as e:
            messagebox.showwarning("경고", str(e))
            return
        self._run_in_thread(extract_audio, mp4, mp3, self._log)

    def _get_engine_kwargs(self) -> dict:
        """현재 GUI 옵션을 generate_srt 키워드 인자로 변환."""
        return {
            "engine": self.engine.get(),
            "device": self.device.get(),
            "compute_type": self.compute_type.get(),
            "use_vad": self.use_vad.get(),
            "cpu_threads": int(self.cpu_threads.get()),
            "beam_size": int(self.beam_size.get()),
        }

    def _run_single_transcribe(self):
        try:
            mp3 = self._get_mp3_path()
            srt = self._get_srt_path()
        except ValueError as e:
            messagebox.showwarning("경고", str(e))
            return

        if not os.path.exists(mp3):
            messagebox.showwarning("경고", f"MP3 파일이 존재하지 않습니다:\n{mp3}")
            return

        lang = self.language.get()
        lang = None if lang == "auto" else lang
        model_name = self.whisper_model.get()
        opts = self._get_engine_kwargs()

        def task():
            generate_srt(mp3, srt,
                         whisper_model=model_name, language=lang,
                         log_callback=self._log, **opts)

        self._run_in_thread(task)

    def _run_single_all(self):
        mp4 = self.mp4_path.get().strip()
        if not mp4:
            messagebox.showwarning("경고", "MP4 파일을 선택해주세요.")
            return
        try:
            mp3 = self._get_mp3_path()
            srt = self._get_srt_path()
        except ValueError as e:
            messagebox.showwarning("경고", str(e))
            return

        lang = self.language.get()
        lang = None if lang == "auto" else lang
        model_name = self.whisper_model.get()
        opts = self._get_engine_kwargs()

        def full_pipeline():
            extract_audio(mp4, mp3, self._log)
            generate_srt(mp3, srt,
                         whisper_model=model_name, language=lang,
                         log_callback=self._log, **opts)
            self._log("=" * 50)
            self._log("[완료] 단일 파일 전체 작업이 완료되었습니다!")

        self._run_in_thread(full_pipeline)

    # ═════════════════════════════════════════════
    # 이벤트 핸들러: 폴더 일괄 탭
    # ═════════════════════════════════════════════
    def _browse_batch_folder(self):
        folder = filedialog.askdirectory(title="MP4/MP3 파일이 있는 폴더 선택")
        if folder:
            self.batch_folder.set(folder)

    def _preview_batch(self):
        folder = self.batch_folder.get().strip()
        if not folder:
            messagebox.showwarning("경고", "폴더를 먼저 선택해주세요.")
            return
        if not os.path.isdir(folder):
            messagebox.showwarning("경고", f"폴더가 존재하지 않습니다:\n{folder}")
            return

        plan = scan_folder_for_pipeline(Path(folder))
        self._log("=" * 50)
        self._log(f"[미리보기] 폴더: {folder}")
        self._log(f"[미리보기] MP3 추출이 필요한 MP4: {len(plan['mp4_to_extract'])}개")
        for p in plan["mp4_to_extract"]:
            self._log(f"  • {p.name}")
        self._log(f"[미리보기] MP3 이미 있어 스킵될 MP4: {len(plan['mp4_skipped'])}개")
        for p in plan["mp4_skipped"]:
            self._log(f"  • {p.name}  (이미 {p.stem}.mp3 존재)")
        self._log(f"[미리보기] 자막 생성 대상 MP3 (예정): {len(plan['mp3_to_transcribe'])}개")
        for p in plan["mp3_to_transcribe"]:
            srt_target = p.with_suffix(".srt")
            if srt_target.exists():
                ver_path = get_versioned_path(srt_target)
                self._log(f"  • {p.name}  → {ver_path.name} (기존 SRT 충돌, 버전 추가)")
            else:
                self._log(f"  • {p.name}  → {srt_target.name}")
        self._log("=" * 50)

    def _run_batch_folder(self):
        folder = self.batch_folder.get().strip()
        if not folder:
            messagebox.showwarning("경고", "폴더를 먼저 선택해주세요.")
            return
        if not os.path.isdir(folder):
            messagebox.showwarning("경고", f"폴더가 존재하지 않습니다:\n{folder}")
            return

        lang = self.language.get()
        lang = None if lang == "auto" else lang
        model_name = self.whisper_model.get()
        make_txt = self.batch_make_txt.get()
        keep_blank = self.keep_blank_lines.get()
        opts = self._get_engine_kwargs()

        def task():
            result = folder_pipeline(
                Path(folder),
                whisper_model=model_name,
                language=lang,
                generate_txt=make_txt,
                log_callback=self._log,
                keep_blank_lines=keep_blank,
                **opts,
            )
            msg = (
                f"폴더 일괄 처리 완료!\n\n"
                f"MP3 추출: {result['extracted']}개\n"
                f"SRT 생성: {result['transcribed']}개\n"
            )
            if make_txt:
                msg += f"TXT 변환: {result['txt_converted']}개"
            self.root.after(0, lambda: messagebox.showinfo("완료", msg))

        self._run_in_thread(task)

    # ═════════════════════════════════════════════
    # 이벤트 핸들러: SRT → TXT 탭
    # ═════════════════════════════════════════════
    def _browse_srt2txt_folder(self):
        folder = filedialog.askdirectory(title="SRT 파일이 있는 폴더 선택")
        if folder:
            self.srt2txt_folder.set(folder)

    def _run_srt2txt_files(self):
        paths = filedialog.askopenfilenames(
            title="SRT 파일 선택 (다중 가능)",
            filetypes=[("SRT subtitle", "*.srt"), ("모든 파일", "*.*")],
        )
        if not paths:
            return
        keep_blank = self.keep_blank_lines.get()

        def task():
            success, fail = 0, 0
            for p in paths:
                try:
                    convert_srt_file_to_txt(Path(p),
                                            keep_blank_lines=keep_blank,
                                            log_callback=self._log)
                    success += 1
                except Exception as e:
                    fail += 1
                    self._log(f"[SRT→TXT] ❌ 실패 ({p}): {e}")
            self.root.after(0, lambda: messagebox.showinfo(
                "완료", f"성공: {success}개\n실패: {fail}개"))

        self._run_in_thread(task)

    def _run_srt2txt_folder(self):
        folder = self.srt2txt_folder.get().strip()
        if not folder:
            messagebox.showwarning("경고", "폴더를 먼저 선택해주세요.")
            return
        if not os.path.isdir(folder):
            messagebox.showwarning("경고", f"폴더가 존재하지 않습니다:\n{folder}")
            return
        keep_blank = self.keep_blank_lines.get()

        def task():
            converted = folder_srt_to_txt(Path(folder),
                                          keep_blank_lines=keep_blank,
                                          log_callback=self._log)
            self.root.after(0, lambda: messagebox.showinfo(
                "완료", f"{len(converted)}개 파일 변환 완료"))

        self._run_in_thread(task)

    # ═════════════════════════════════════════════
    # 이벤트 핸들러: AI 교정 탭
    # ═════════════════════════════════════════════
    def _browse_ai_srt(self):
        path = filedialog.askopenfilename(
            title="교정할 SRT 파일 선택",
            filetypes=[("SRT 파일", "*.srt"), ("모든 파일", "*.*")]
        )
        if path:
            self.ai_srt_path.set(path)

    def _run_ai_refine(self):
        srt_path = self.ai_srt_path.get().strip()
        if not srt_path:
            messagebox.showwarning("경고", "SRT 파일을 선택해주세요.")
            return
        if not os.path.exists(srt_path):
            messagebox.showwarning("경고", f"SRT 파일이 존재하지 않습니다:\n{srt_path}")
            return

        prompt = self.prompt_text.get("1.0", tk.END).strip()
        if not prompt:
            messagebox.showwarning("경고", "영상 정보를 입력해주세요.")
            return

        api_key = self.api_key.get().strip()
        if not api_key:
            messagebox.showwarning("경고", "Anthropic API Key를 입력해주세요.")
            return

        def ai_pipeline():
            with open(srt_path, "r", encoding="utf-8") as f:
                srt_content = f.read()

            self._log(f"[AI 교정] SRT 파일 로드: {srt_path}")
            self._log(f"[AI 교정] 자막 길이: {len(srt_content)} 문자")

            if len(srt_content) > CHUNK_MAX_CHARS:
                est_chunks = (len(srt_content) // CHUNK_MAX_CHARS) + 1
                self._log(f"[AI 교정] 📦 긴 자막 → 약 {est_chunks}개 청크로 자동 분할 처리합니다.")

            refined = refine_srt_with_ai(srt_content, prompt, api_key, self._log)

            base, ext = os.path.splitext(srt_path)
            refined_target = Path(f"{base}_refined{ext}")
            refined_path = get_versioned_path(refined_target)

            with open(refined_path, "w", encoding="utf-8") as f:
                f.write(refined)

            self._log(f"[AI 교정] 교정 결과 저장: {refined_path}")
            self._log("=" * 50)
            self._log("[완료] AI 자막 교정이 완료되었습니다!")

            self.root.after(0, lambda: messagebox.showinfo(
                "완료", f"AI 교정이 완료되었습니다!\n저장 위치: {refined_path}"))

        self._run_in_thread(ai_pipeline)

    # ═════════════════════════════════════════════
    # 공용 헬퍼: API 키 / 로그 / 스레드
    # ═════════════════════════════════════════════
    def _load_api_key(self):
        if os.path.exists(API_KEY_FILE):
            try:
                with open(API_KEY_FILE, "r") as f:
                    self.api_key.set(f.read().strip())
            except Exception:
                pass

    def _save_api_key(self):
        try:
            with open(API_KEY_FILE, "w") as f:
                f.write(self.api_key.get().strip())
            self._log("[설정] API Key 저장 완료")
        except Exception as e:
            self._log(f"[오류] API Key 저장 실패: {e}")

    def _log(self, message: str):
        """스레드 안전 로그 출력"""
        timestamp = datetime.now().strftime("%H:%M:%S")

        def _append():
            self.log_text.configure(state=tk.NORMAL)
            self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
            self.log_text.see(tk.END)
            self.log_text.configure(state=tk.DISABLED)

        self.root.after(0, _append)

    def _clear_log(self):
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.configure(state=tk.DISABLED)

    def _set_buttons_state(self, enabled: bool):
        """모든 작업 버튼 일괄 활성/비활성"""
        state = "normal" if enabled else "disabled"
        for btn_name in ("btn_all", "btn_extract", "btn_transcribe",
                         "btn_batch_run", "btn_ai"):
            btn = getattr(self, btn_name, None)
            if btn is not None:
                btn.configure(state=state)
        self.is_running = not enabled

    def _run_in_thread(self, target, *args):
        if self.is_running:
            messagebox.showwarning("경고", "이미 작업이 진행 중입니다.")
            return

        def wrapper():
            self.root.after(0, lambda: self._set_buttons_state(False))
            try:
                target(*args)
            except Exception as e:
                err_msg = str(e)
                self._log(f"[오류] {err_msg}")
                self.root.after(0, lambda msg=err_msg: messagebox.showerror("오류", msg))
            finally:
                self.root.after(0, lambda: self._set_buttons_state(True))

        thread = threading.Thread(target=wrapper, daemon=True)
        thread.start()


# ═════════════════════════════════════════════
# 메인 실행
# ═════════════════════════════════════════════
def main():
    root = tk.Tk()
    try:
        root.iconbitmap(default="")
    except Exception:
        pass
    SubtitleToolApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()