"""원자적 저장 (SRS FR-11).

최종 출력 경로에 직접 쓰지 않고 같은 디렉터리의 임시 파일에 먼저 쓴 뒤, 쓰기가
예외 없이 끝난 경우에만 os.replace()로 최종 경로에 원자적으로 교체한다. 예외가
발생하면 임시 파일을 삭제하고 최종 경로에 있던 기존 파일은 그대로 남긴다.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Callable


def atomic_write(dest: Path, writer: Callable[[Path], None]) -> None:
    fd, tmp_name = tempfile.mkstemp(dir=str(dest.parent), suffix=dest.suffix)
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        writer(tmp_path)
        os.replace(tmp_path, dest)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
