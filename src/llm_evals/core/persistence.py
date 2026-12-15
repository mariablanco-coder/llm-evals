"""Puente entre RunResult (dataclass) y las tablas SQLAlchemy."""

from __future__ import annotations
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from ..db import make_engine, session_factory
from ..db.models import Base, ExecutionRecord, Run
from .run import RunResult


def save_run(result: RunResult, db_path: str | Path = "llm_evals.db") -> int:
    engine = make_engine(db_path)
    Base.metadata.create_all(bind=engine)

    factory = session_factory(db_path)
    session = factory()
    try:
        run = Run(
            suite_name=result.suite_name,
            model=result.model,
            repetitions=result.repetitions,
            started_at=result.started_at,
            finished_at=result.finished_at,
            config_json="{}",
        )
        session.add(run)
        session.flush()

        for cr in result.case_results:
            for exe in cr.executions:
                record = ExecutionRecord(
                    run_id=run.id,
                    case_id=exe.case_id,
                    prompt=exe.prompt,
                    system=exe.system,
                    response=exe.response,
                    success=exe.success,
                    latency_ms=exe.latency_ms,
                    input_tokens=exe.input_tokens,
                    output_tokens=exe.output_tokens,
                    cost_usd=exe.cost_usd,
                    evaluator_details_json=json.dumps(exe.evaluator_details),
                    error=exe.error,
                    timestamp=exe.timestamp,
                )
                session.add(record)

        session.commit()
        return run.id
    finally:
        session.close()


def list_runs(db_path: str | Path = "llm_evals.db", limit: int = 20) -> list[Run]:
    engine = make_engine(db_path)
    Base.metadata.create_all(bind=engine)
    factory = session_factory(db_path)
    session = factory()
    try:
        stmt = (
            select(Run)
            .options(joinedload(Run.executions))
            .order_by(Run.started_at.desc())
            .limit(limit)
        )
        return list(session.execute(stmt).unique().scalars().all())
    finally:
        session.close()


def get_run(run_id: int, db_path: str | Path = "llm_evals.db") -> Run | None:
    engine = make_engine(db_path)
    Base.metadata.create_all(bind=engine)
    factory = session_factory(db_path)
    session = factory()
    try:
        stmt = (
            select(Run)
            .options(joinedload(Run.executions))
            .where(Run.id == run_id)
        )
        return session.execute(stmt).unique().scalar_one_or_none()
    finally:
        session.close()
