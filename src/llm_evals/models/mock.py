"""Cliente mock para tests y desarrollo sin gastar API."""

from __future__ import annotations
import time
from collections.abc import Callable
from typing import Any

from .base import ModelClient, ModelResponse


class MockClient(ModelClient):
    def __init__(
        self,
        model: str = "mock:default",
        responses: dict[str, str] | None = None,
        response_fn: Callable[[str, str | None], str] | None = None,
        default_response: str = "OK",
        simulated_latency_ms: float = 10.0,
        cost_per_call: float = 0.0,
    ):
        self.model = model
        self.responses = responses or {}
        self.response_fn = response_fn
        self.default_response = default_response
        self.simulated_latency_ms = simulated_latency_ms
        self.cost_per_call = cost_per_call
        self.call_count = 0
        self.call_log: list[dict[str, Any]] = []

    def complete(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.0,
    ) -> ModelResponse:
        self.call_count += 1
        self.call_log.append(
            {"prompt": prompt, "system": system, "temperature": temperature}
        )

        if self.response_fn is not None:
            text = self.response_fn(prompt, system)
        elif prompt in self.responses:
            text = self.responses[prompt]
        else:
            text = self.default_response

        if self.simulated_latency_ms > 0:
            time.sleep(self.simulated_latency_ms / 1000.0)

        input_tokens = max(1, (len(prompt) + (len(system) if system else 0)) // 4)
        output_tokens = max(1, len(text) // 4)

        return ModelResponse(
            text=text,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=self.simulated_latency_ms,
            cost_usd=self.cost_per_call,
        )

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        return self.cost_per_call
