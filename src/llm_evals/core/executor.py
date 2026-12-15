"""Executor: corre una suite contra un modelo."""

from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone

from ..evaluators import get_evaluator
from ..evaluators.base import EvaluationResult
from ..models.base import ModelClient
from .case import TestCase, TestSuite
from .run import CaseResult, Execution, RunResult


@dataclass(frozen=True, slots=True)
class DryRunEstimate:
    model: str
    total_calls: int
    estimated_input_tokens: int
    estimated_output_tokens: int
    estimated_cost_usd: float


class Executor:
    def __init__(self, client: ModelClient, repetitions: int = 1):
        if repetitions < 1:
            raise ValueError(f"repetitions debe ser >= 1, recibido {repetitions}")
        self.client = client
        self.repetitions = repetitions

    def dry_run(self, suite: TestSuite, expected_output_tokens: int = 200) -> DryRunEstimate:
        total_calls = len(suite.cases) * self.repetitions
        est_input = 0
        for case in suite.cases:
            system = suite.resolve_system(case) or ""
            case_tokens = max(1, (len(case.prompt) + len(system)) // 4)
            est_input += case_tokens * self.repetitions
        est_output = expected_output_tokens * total_calls
        est_cost = self.client.estimate_cost(est_input, est_output)

        return DryRunEstimate(
            model=self.client.model,
            total_calls=total_calls,
            estimated_input_tokens=est_input,
            estimated_output_tokens=est_output,
            estimated_cost_usd=est_cost,
        )

    def run(self, suite: TestSuite) -> RunResult:
        started = datetime.now(timezone.utc)
        case_results: list[CaseResult] = []

        for case in suite.cases:
            executions: list[Execution] = []
            for _ in range(self.repetitions):
                execution = self._execute_one(case, suite)
                executions.append(execution)
            case_results.append(
                CaseResult(case_id=case.id, model=self.client.model, executions=executions)
            )

        return RunResult(
            suite_name=suite.name,
            model=self.client.model,
            repetitions=self.repetitions,
            case_results=case_results,
            started_at=started,
            finished_at=datetime.now(timezone.utc),
        )

    def _execute_one(self, case: TestCase, suite: TestSuite) -> Execution:
        system = suite.resolve_system(case)

        try:
            response = self.client.complete(
                prompt=case.prompt,
                system=system,
                max_tokens=1024,
                temperature=0.0,
            )
        except Exception as e:
            return Execution(
                case_id=case.id,
                model=self.client.model,
                prompt=case.prompt,
                system=system,
                response="",
                success=False,
                latency_ms=0.0,
                input_tokens=0,
                output_tokens=0,
                cost_usd=0.0,
                error=f"{type(e).__name__}: {e}",
            )

        evaluator_details: dict[str, EvaluationResult] = {}
        all_ok = True
        for spec in case.evaluators:
            evaluator = get_evaluator(spec.type, **spec.params)
            result = evaluator.evaluate(response.text, expected=case.expected)
            # Unique key per evaluator: two evaluators of the same type in one
            # case (e.g. two "contains") must not overwrite each other's details.
            key = spec.type
            n = 2
            while key in evaluator_details:
                key = f"{spec.type}#{n}"
                n += 1
            evaluator_details[key] = result
            if not result.success:
                all_ok = False

        return Execution(
            case_id=case.id,
            model=self.client.model,
            prompt=case.prompt,
            system=system,
            response=response.text,
            success=all_ok,
            latency_ms=response.latency_ms,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            cost_usd=response.cost_usd,
            evaluator_details={
                name: {"success": r.success, "reason": r.reason}
                for name, r in evaluator_details.items()
            },
        )
