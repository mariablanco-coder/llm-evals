"""Tests del Executor con MockClient."""

from __future__ import annotations

import pytest

from llm_evals.core.case import EvaluatorSpec, TestCase, TestSuite
from llm_evals.core.executor import Executor
from llm_evals.models.mock import MockClient


def make_suite(name: str = "s") -> TestSuite:
    return TestSuite(
        name=name,
        system="Responde en una palabra.",
        cases=[
            TestCase(id="capital_france", prompt="Capital de Francia?", expected="Paris",
                     evaluators=[EvaluatorSpec(type="exact_match")]),
            TestCase(id="capital_spain", prompt="Capital de Espana?", expected="Madrid",
                     evaluators=[EvaluatorSpec(type="exact_match")]),
        ],
    )


class TestDryRun:
    def test_dry_run_returns_estimate_without_calling_client(self):
        suite = make_suite()
        client = MockClient(model="mock:x", simulated_latency_ms=0)
        estimate = Executor(client, repetitions=3).dry_run(suite)
        assert estimate.total_calls == 6
        assert estimate.model == "mock:x"
        assert client.call_count == 0

    def test_dry_run_scales_with_repetitions(self):
        suite = make_suite()
        client = MockClient(model="mock:x", simulated_latency_ms=0)
        est1 = Executor(client, repetitions=1).dry_run(suite)
        est5 = Executor(client, repetitions=5).dry_run(suite)
        assert est5.total_calls == 5 * est1.total_calls


class TestRunBasic:
    def test_run_executes_all_cases_and_reps(self):
        suite = make_suite()
        client = MockClient(model="mock:x", simulated_latency_ms=0,
                            responses={"Capital de Francia?": "Paris", "Capital de Espana?": "Madrid"})
        result = Executor(client, repetitions=3).run(suite)
        assert result.total_executions == 6
        assert result.total_successes == 6
        assert client.call_count == 6

    def test_run_mixed_success_failure(self):
        suite = make_suite()
        client = MockClient(model="mock:x", simulated_latency_ms=0,
                            responses={"Capital de Francia?": "Paris", "Capital de Espana?": "Barcelona"})
        result = Executor(client, repetitions=4).run(suite)
        assert result.total_executions == 8
        assert result.total_successes == 4
        by_id = {cr.case_id: cr for cr in result.case_results}
        assert by_id["capital_france"].success_rate == 1.0
        assert by_id["capital_spain"].success_rate == 0.0

    def test_run_records_latency_and_cost(self):
        suite = make_suite()
        client = MockClient(model="mock:x", simulated_latency_ms=15, cost_per_call=0.001)
        result = Executor(client, repetitions=2).run(suite)
        assert result.total_cost_usd == pytest.approx(0.004)


class TestRunErrorHandling:
    def test_exception_in_client_is_recorded_not_raised(self):
        class BoomClient(MockClient):
            def complete(self, prompt, system=None, max_tokens=1024, temperature=0.0):
                if "Francia" in prompt:
                    raise RuntimeError("simulated network failure")
                return super().complete(prompt, system, max_tokens, temperature)

        suite = make_suite()
        client = BoomClient(model="mock:x", simulated_latency_ms=0,
                            responses={"Capital de Espana?": "Madrid"})
        result = Executor(client, repetitions=2).run(suite)
        assert result.total_executions == 4
        by_id = {cr.case_id: cr for cr in result.case_results}
        for exe in by_id["capital_france"].executions:
            assert not exe.success
            assert exe.error is not None
        for exe in by_id["capital_spain"].executions:
            assert exe.success


class TestExecutorConstructor:
    def test_repetitions_must_be_positive(self):
        with pytest.raises(ValueError):
            Executor(MockClient(), repetitions=0)


def test_two_evaluators_of_same_type_keep_both_details():
    """Two "contains" evaluators in one case must not overwrite each other."""
    from llm_evals.core.case import TestSuite
    from llm_evals.core.executor import Executor
    from llm_evals.models.mock import MockClient

    suite = TestSuite.model_validate({
        "name": "dup",
        "cases": [{
            "id": "join",
            "prompt": "x",
            "evaluators": [
                {"type": "contains", "substring": "JOIN"},
                {"type": "contains", "substring": "customers"},
            ],
        }],
    })
    result = Executor(MockClient(default_response="SELECT * FROM orders JOIN customers")).run(suite)
    details = result.case_results[0].executions[0].evaluator_details
    assert set(details) == {"contains", "contains#2"}
