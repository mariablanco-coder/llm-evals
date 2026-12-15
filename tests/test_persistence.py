"""Tests de persistencia — save_run + list_runs + get_run."""

from __future__ import annotations

import pytest

from llm_evals.core.case import EvaluatorSpec, TestCase, TestSuite
from llm_evals.core.executor import Executor
from llm_evals.core.persistence import get_run, list_runs, save_run
from llm_evals.models.mock import MockClient


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "test.db"


@pytest.fixture
def simple_run_result():
    suite = TestSuite(
        name="test-suite",
        cases=[TestCase(id="c1", prompt="di hola", expected="hola",
                        evaluators=[EvaluatorSpec(type="exact_match")])],
    )
    client = MockClient(model="mock:test", simulated_latency_ms=0,
                        responses={"di hola": "hola"}, cost_per_call=0.0001)
    return Executor(client, repetitions=2).run(suite)


class TestSaveRun:
    def test_save_returns_id(self, simple_run_result, db_path):
        run_id = save_run(simple_run_result, db_path=db_path)
        assert isinstance(run_id, int)
        assert run_id > 0

    def test_save_persists_executions(self, simple_run_result, db_path):
        save_run(simple_run_result, db_path=db_path)
        runs = list_runs(db_path=db_path)
        assert len(runs) == 1
        assert len(runs[0].executions) == 2

    def test_save_records_all_fields(self, simple_run_result, db_path):
        run_id = save_run(simple_run_result, db_path=db_path)
        stored = get_run(run_id, db_path=db_path)
        assert stored is not None
        assert stored.suite_name == "test-suite"
        assert stored.model == "mock:test"
        assert stored.repetitions == 2
        for exe in stored.executions:
            assert exe.case_id == "c1"
            assert exe.success is True


class TestListRuns:
    def test_empty_db(self, db_path):
        assert list_runs(db_path=db_path) == []

    def test_respects_limit(self, simple_run_result, db_path):
        for _ in range(5):
            save_run(simple_run_result, db_path=db_path)
        assert len(list_runs(db_path=db_path, limit=3)) == 3
        assert len(list_runs(db_path=db_path, limit=10)) == 5


class TestGetRun:
    def test_returns_none_for_missing(self, db_path):
        assert get_run(99999, db_path=db_path) is None

    def test_returns_run_with_executions(self, simple_run_result, db_path):
        run_id = save_run(simple_run_result, db_path=db_path)
        stored = get_run(run_id, db_path=db_path)
        assert stored is not None
        assert len(stored.executions) == 2
