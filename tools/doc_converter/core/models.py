"""공통 결과 상태·모델 정의 (SRS 2장 결과 상태, FR-6~FR-8)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional


class ResultStatus(str, Enum):
    """파일 1개의 최종 처리 결과 (SRS 5장, PRD 5장). 다섯 상태는 서로 배타적이다."""

    SUCCESS = "성공"
    WARNING = "경고"
    FAILURE = "실패"
    SKIPPED = "건너뜀"
    UNSUPPORTED = "미지원"


@dataclass
class EngineOutcome:
    """개별 변환 엔진(core.md_to_docx 등)이 반환하는 결과. 성공 또는 경고만 반환하며,
    실패는 예외를 던져 pipeline이 처리하도록 한다."""

    status: ResultStatus
    reason: Optional[str] = None


@dataclass
class ConversionResult:
    """파일 1개에 대한 최종 처리 결과 (FR-7 로그 항목)."""

    input_path: Path
    output_path: Path
    status: ResultStatus
    reason: Optional[str] = None


@dataclass
class BatchSummary:
    """상태별 파일 수 집계 (FR-8 배치 요약)."""

    counts: Dict[ResultStatus, int]

    @classmethod
    def from_results(cls, results: List[ConversionResult]) -> "BatchSummary":
        counts = {status: 0 for status in ResultStatus}
        for result in results:
            counts[result.status] += 1
        return cls(counts=counts)

    def format(self) -> str:
        return " / ".join(f"{status.value} {count}" for status, count in self.counts.items())
