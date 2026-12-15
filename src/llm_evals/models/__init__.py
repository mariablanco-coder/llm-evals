"""Clientes de modelos de lenguaje. Cada uno implementa `ModelClient`."""

from .anthropic import ANTHROPIC_PRICING, AnthropicClient
from .base import ModelClient, ModelResponse
from .mock import MockClient

__all__ = [
    "ANTHROPIC_PRICING",
    "AnthropicClient",
    "MockClient",
    "ModelClient",
    "ModelResponse",
]


def get_client(model: str, **kwargs: object) -> ModelClient:
    """Factory que decide el cliente según el nombre del modelo."""
    if model.startswith("mock:"):
        return MockClient(model=model, **kwargs)  # type: ignore[arg-type]
    if model.startswith("claude-"):
        return AnthropicClient(model=model, **kwargs)  # type: ignore[arg-type]
    raise ValueError(
        f"Modelo desconocido: '{model}'. Prefijos soportados: claude-*, mock:*"
    )
