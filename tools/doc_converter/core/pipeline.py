"""공통 처리 파이프라인 (SRS 3.1절, FR-4~FR-11, FR-48~FR-50).

파일 목록 확정 이후의 공통 흐름을 담당한다: 사전 검사(미지원 → 출력 충돌) →
변환 실행(원자적 저장) → 결과 상태 판정 → 배치 요약. 방향별 실제 변환 로직은
engine 콜백으로 주입받아 이 모듈은 어떤 방향에도 의존하지 않는다.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, List, Optional, Tuple

from .file_discovery import resolve_output_path
from .models import BatchSummary, ConversionResult, EngineOutcome, ResultStatus
from .storage import atomic_write

# 사전 검사에서 미지원 판정을 내리는 함수. 미지원이면 (상태, 사유)를 반환하고,
# 변환을 시도해도 되면 None을 반환한다.
PrecheckFunc = Callable[[Path], Optional[Tuple[ResultStatus, str]]]

# 실제 변환을 수행하는 함수. 입력 경로와 "쓸 임시 파일 경로"를 받아 그 경로에 결과를
# 쓰고 EngineOutcome(성공 또는 경고)을 반환한다. 실패는 예외를 던진다.
EngineFunc = Callable[[Path, Path], EngineOutcome]

# 출력 경로 충돌 시 덮어쓸지 여부를 묻는 함수. True면 덮어쓰기 진행, False면 건너뜀.
ConfirmOverwriteFunc = Callable[[Path], bool]


def convert_single_file(
    input_path: Path,
    output_dir: Optional[Path],
    output_ext: str,
    engine: EngineFunc,
    precheck: Optional[PrecheckFunc],
    confirm_overwrite: ConfirmOverwriteFunc,
) -> ConversionResult:
    output_path = resolve_output_path(input_path, output_dir, output_ext)

    if precheck is not None:
        precheck_result = precheck(input_path)
        if precheck_result is not None:
            status, reason = precheck_result
            return ConversionResult(input_path, output_path, status, reason)

    if output_path.exists():
        if not confirm_overwrite(output_path):
            return ConversionResult(
                input_path,
                output_path,
                ResultStatus.SKIPPED,
                "출력 경로에 동일한 이름의 파일이 이미 존재함",
            )

    outcome_holder: List[EngineOutcome] = []

    def writer(tmp_path: Path) -> None:
        outcome_holder.append(engine(input_path, tmp_path))

    try:
        atomic_write(output_path, writer)
    except UnicodeDecodeError:
        # FR-12: .md 입력 디코딩 실패는 사유를 "인코딩 오류"로 고정한다.
        return ConversionResult(input_path, output_path, ResultStatus.FAILURE, "인코딩 오류")
    except Exception as exc:  # noqa: BLE001 - 파일 단위 예외 격리(FR-9)
        return ConversionResult(input_path, output_path, ResultStatus.FAILURE, f"{type(exc).__name__}: {exc}")

    outcome = outcome_holder[0]
    return ConversionResult(input_path, output_path, outcome.status, outcome.reason)


def convert_batch(
    input_paths: List[Path],
    output_dir: Optional[Path],
    output_ext: str,
    engine: EngineFunc,
    precheck: Optional[PrecheckFunc] = None,
    confirm_overwrite: Optional[ConfirmOverwriteFunc] = None,
    is_folder_mode: bool = False,
) -> Tuple[List[ConversionResult], BatchSummary]:
    if confirm_overwrite is None:
        # 폴더 모드 기본 정책: 사용자 확인 없이 건너뜀(FR-50).
        confirm_overwrite = lambda _path: False  # noqa: E731

    results = [
        convert_single_file(path, output_dir, output_ext, engine, precheck, confirm_overwrite)
        for path in input_paths
    ]
    summary = BatchSummary.from_results(results)
    return results, summary
