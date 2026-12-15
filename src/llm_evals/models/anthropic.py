"""Cliente para modelos Claude de Anthropic."""

from __future__ import annotations
import os
import time
from typing import Any

from .base import ModelClient, ModelResponse


ANTHROPIC_PRICING: dict[str, tuple[float, float]] = {
    "claude-haiku-4-5":    (1.00, 5.00),
    "claude-sonnet-4-5":   (3.00, 15.00),
    "claude-opus-4-5":    (15.00, 75.00),
    "claude-haiku":        (1.00, 5.00),
    "claude-sonnet":       (3.00, 15.00),
    "claude-opus":        (15.00, 75.00),
}


class AnthropicClient(ModelClient):
    def __init__(
        self,
        model: str,
        api_key: str | None = None,
        pricing: tuple[float, float] | None = None,
    ):
        self.model = model
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self._client: Any = None

        if pricing is not None:
            self._input_per_1m, self._output_per_1m = pricing
        else:
            env_in = os.getenv(f"ANTHROPIC_PRICING_{model.upper()}_INPUT")
            env_out = os.getenv(f"ANTHROPIC_PRICING_{model.upper()}_OUTPUT")
            if env_in and env_out:
                self._input_per_1m = float(env_in)
                self._output_per_1m = float(env_out)
            elif model in ANTHROPIC_PRICING:
                self._input_per_1m, self._output_per_1m = ANTHROPIC_PRICING[model]
            else:
                self._input_per_1m, self._output_per_1m = ANTHROPIC_PRICING["claude-sonnet"]

    def _ensure_client(self) -> Any:
        if self._client is None:
            try:
                from anthropic import Anthropic  # noqa: PLC0415
            except ImportError as e:
                raise ImportError(
                    "El extra [anthropic] no está instalado. "
                    "Instala con: pip install 'llm-evals[anthropic]'"
                ) from e
            if not self.api_key:
                raise RuntimeError(
                    "Falta la API key de Anthropic. "
                    "Define ANTHROPIC_API_KEY o pasa api_key= al cliente."
                )
            self._client = Anthropic(api_key=self.api_key)
        return self._client

    def complete(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.0,
    ) -> ModelResponse:
        client = self._ensure_client()

        kwargs: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            kwargs["system"] = system

        # Intentar con temperature; si el SDK actual no la acepta, reintentar sin ella.
        try:
            start = time.perf_counter()
            response = client.messages.create(temperature=temperature, **kwargs)
            latency_ms = (time.perf_counter() - start) * 1000
        except TypeError as e:
            if "temperature" in str(e):
                start = time.perf_counter()
                response = client.messages.create(**kwargs)
                latency_ms = (time.perf_counter() - start) * 1000
            else:
                raise

        text_parts = []
        for block in response.content:
            if getattr(block, "type", None) == "text":
                text_parts.append(block.text)
        text = "".join(text_parts)

        input_tokens = int(response.usage.input_tokens)
        output_tokens = int(response.usage.output_tokens)
        cost = self.estimate_cost(input_tokens, output_tokens)

        return ModelResponse(
            text=text,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            cost_usd=cost,
            raw={"stop_reason": response.stop_reason, "id": response.id},
        )

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        return (
            input_tokens * self._input_per_1m / 1_000_000
            + output_tokens * self._output_per_1m / 1_000_000
        )
