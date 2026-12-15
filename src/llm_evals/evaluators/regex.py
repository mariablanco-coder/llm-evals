"""La respuesta matchea un patrón regex."""

from __future__ import annotations
import re

from .base import EvaluationResult, Evaluator


_FLAG_MAP = {
    "IGNORECASE": re.IGNORECASE,
    "MULTILINE": re.MULTILINE,
    "DOTALL": re.DOTALL,
    "VERBOSE": re.VERBOSE,
    "ASCII": re.ASCII,
}


class RegexEvaluator(Evaluator):
    name = "regex"

    def __init__(
        self,
        pattern: str,
        flags: list[str] | None = None,
        mode: str = "search",
        strip_markdown_fences: bool = True,
    ):
        if mode not in {"search", "fullmatch"}:
            raise ValueError(f"mode debe ser 'search' o 'fullmatch', recibido {mode}")

        compiled_flags = 0
        for f in flags or []:
            if f not in _FLAG_MAP:
                raise ValueError(
                    f"Flag regex desconocido: {f}. Disponibles: {list(_FLAG_MAP)}"
                )
            compiled_flags |= _FLAG_MAP[f]

        try:
            self.regex = re.compile(pattern, compiled_flags)
        except re.error as e:
            raise ValueError(f"Patrón regex inválido: {e}") from e

        self.pattern = pattern
        self.mode = mode
        self.strip_markdown_fences = strip_markdown_fences

    def _preprocess(self, response: str) -> str:
        if not self.strip_markdown_fences:
            return response
        text = response.strip()
        # Quitar ```lang ... ``` o ``` ... ``` alrededor del contenido
        fence_match = re.match(
            r"^```[a-zA-Z0-9_+-]*\s*\n(.*?)\n?```\s*$",
            text,
            re.DOTALL,
        )
        if fence_match:
            return fence_match.group(1).strip()
        return text

    def evaluate(
        self,
        response: str,
        expected: str | None = None,
    ) -> EvaluationResult:
        cleaned = self._preprocess(response)
        match = (
            self.regex.fullmatch(cleaned)
            if self.mode == "fullmatch"
            else self.regex.search(cleaned)
        )
        success = match is not None
        return EvaluationResult(
            success=success,
            reason="" if success else f"No matchea /{self.pattern}/ ({self.mode}).",
        )
