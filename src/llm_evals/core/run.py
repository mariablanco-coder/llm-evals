"""Execution, CaseResult, RunResult — resultados de ejecutar casos."""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .stats import MeanCI, WilsonInterval


@dataclass
class Execution:
    case_id: str
    model: str
    prompt: str
    system: str | None
    response: str
    success: bool
    latency_ms: float
    input_tokens: int
    output_tokens: int
    cost_usd: float
    evaluator_details: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class CaseResult:
    case_id: str
    model: str
    executions: list[Execution]

    @property
    def n(self) -> int:
        return len(self.executions)

    @property
    def successes(self) -> int:
        return sum(1 for e in self.executions if e.success)

    @property
    def success_rate(self) -> float:
        return self.successes / self.n if self.n > 0 else 0.0

    @property
    def latencies(self) -> list[float]:
        return [e.latency_ms for e in self.executions]

    @property
    def total_cost(self) -> float:
        return sum(e.cost_usd for e in self.executions)

    def success_ci(self, confidence: float = 0.95) -> WilsonInterval:
        return WilsonInterval.compute(self.successes, self.n, confidence)

    def latency_ci(self, confidence: float = 0.95) -> MeanCI:
        return MeanCI.compute(self.latencies, confidence)


@dataclass
class RunResult:
    suite_name: str
    model: str
    repetitions: int
    case_results: list[CaseResult]
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    finished_at: datetime | None = None

    @property
    def total_executions(self) -> int:
        return sum(cr.n for cr in self.case_results)

    @property
    def total_successes(self) -> int:
        return sum(cr.successes for cr in self.case_results)

    @property
    def overall_success_rate(self) -> float:
        n = self.total_executions
        return self.total_successes / n if n > 0 else 0.0

    @property
    def total_cost_usd(self) -> float:
        return sum(cr.total_cost for cr in self.case_results)

    def overall_success_ci(self, confidence: float = 0.95) -> WilsonInterval:
        return WilsonInterval.compute(
            self.total_successes, self.total_executions, confidence
        )

    def overall_latency_ci(self, confidence: float = 0.95) -> MeanCI:
        all_latencies: list[float] = []
        for cr in self.case_results:
            all_latencies.extend(cr.latencies)
        return MeanCI.compute(all_latencies, confidence)

    def summary(self) -> str:
        return (
            f"{self.model} on {self.suite_name}: "
            f"{self.overall_success_ci().summary()} "
            f"cost=${self.total_cost_usd:.4f}"
        )
