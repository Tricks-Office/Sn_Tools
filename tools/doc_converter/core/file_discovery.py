"""폴더 모드 파일 목록 확정 및 출력 경로 규칙 (SRS FR-2, FR-3)."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional


def list_target_files(folder: Path, extension: str) -> List[Path]:
    """지정 폴더의 최상위 항목 중 해당 확장자(대소문자 무관)를 가지며 심볼릭 링크가
    아닌 파일만 반환한다(FR-2). 하위 폴더는 재귀 탐색하지 않는다."""
    ext = extension.lower()
    results = []
    for entry in sorted(folder.iterdir()):
        if entry.is_symlink():
            continue
        if not entry.is_file():
            continue
        if entry.suffix.lower() == ext:
            results.append(entry)
    return results


def resolve_output_path(input_path: Path, output_dir: Optional[Path], output_ext: str) -> Path:
    """출력 경로 미지정 시 입력 파일과 동일 폴더에, 지정 시 그 폴더 바로 아래(하위
    디렉터리 구조 없이)에 결과 파일 경로를 만든다(FR-3)."""
    target_dir = output_dir if output_dir is not None else input_path.parent
    return target_dir / (input_path.stem + output_ext)
