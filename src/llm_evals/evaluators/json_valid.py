"""La respuesta parsea como JSON válido."""

from __future__ import annotations
import json

from .base import EvaluationResult, Evaluator


class JSONValidEvaluator(Evaluator):
    name = "json_valid"

    def __init__(
        self,
        required_keys: list[str] | None = None,
        allow_wrapping: bool = True,
    ):
        self.required_keys = required_keys or []
        self.allow_wrapping = allow_wrapping

    def _extract_json(self, response: str) -> str:
        text = response.strip()
        if not self.allow_wrapping:
            return text
        for fence in ("```json", "```JSON"):
            if fence in text:
                start = text.index(fence) + len(fence)
                end = text.find("```", start)
                if end != -1:
                    return text[start:end].strip()
        if text.startswith("```") and text.endswith("```"):
            inner = text[3:-3].strip()
            if inner.startswith(("json\n", "JSON\n")):
                inner = inner.split("\n", 1)[1]
            return inner
        return text

    def evaluate(
        self,
        response: str,
        expected: str | None = None,
    ) -> EvaluationResult:
        candidate = self._extract_json(response)
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError as e:
            return EvaluationResult(
                success=False,
                reason=f"No es JSON válido: {e.msg} (en línea {e.lineno}, col {e.colno}).",
            )

        if self.required_keys:
            if not isinstance(parsed, dict):
                return EvaluationResult(
                    success=False,
                    reason="JSON válido pero no es un objeto — required_keys solo aplica a objetos.",
                )
            missing = [k for k in self.required_keys if k not in parsed]
            if missing:
                return EvaluationResult(
                    success=False,
                    reason=f"Faltan claves obligatorias: {missing}.",
                )

        return EvaluationResult(success=True, details={"parsed_type": type(parsed).__name__})
