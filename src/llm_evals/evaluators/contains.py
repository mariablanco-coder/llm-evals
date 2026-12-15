"""La respuesta contiene un substring dado."""

from __future__ import annotations

from .base import EvaluationResult, Evaluator


class ContainsEvaluator(Evaluator):
    name = "contains"

    def __init__(self, substring: str, case_insensitive: bool = False):
        if not substring:
            raise ValueError("substring no puede estar vacío")
        self.substring = substring
        self.case_insensitive = case_insensitive

    def evaluate(
        self,
        response: str,
        expected: str | None = None,
    ) -> EvaluationResult:
        haystack = response.lower() if self.case_insensitive else response
        needle = self.substring.lower() if self.case_insensitive else self.substring
        success = needle in haystack
        return EvaluationResult(
            success=success,
            reason="" if success else f"No contiene '{self.substring}'.",
        )
