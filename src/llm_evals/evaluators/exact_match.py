"""Coincidencia exacta con `expected`."""

from __future__ import annotations

from .base import EvaluationResult, Evaluator


class ExactMatchEvaluator(Evaluator):
    name = "exact_match"

    def __init__(
        self,
        expected: str | None = None,
        strip: bool = True,
        case_insensitive: bool = False,
    ):
        self.expected = expected
        self.strip = strip
        self.case_insensitive = case_insensitive

    def evaluate(
        self,
        response: str,
        expected: str | None = None,
    ) -> EvaluationResult:
        target = self.expected if self.expected is not None else expected
        if target is None:
            return EvaluationResult(
                success=False,
                reason="No hay valor esperado configurado.",
            )

        a, b = response, target
        if self.strip:
            a, b = a.strip(), b.strip()
        if self.case_insensitive:
            a, b = a.lower(), b.lower()

        success = a == b
        return EvaluationResult(
            success=success,
            reason="" if success else f"Esperado '{target}', recibido '{response}'.",
        )
