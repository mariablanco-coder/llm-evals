"""Interfaz base de evaluadores."""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class EvaluationResult:
    success: bool
    reason: str = ""
    details: dict[str, Any] = field(default_factory=dict)


class Evaluator(ABC):
    name: str

    @abstractmethod
    def evaluate(
        self,
        response: str,
        expected: str | None = None,
    ) -> EvaluationResult:
        ...
