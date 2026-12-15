"""Evaluadores: deciden si una respuesta del modelo es correcta."""

from .base import EvaluationResult, Evaluator
from .contains import ContainsEvaluator
from .exact_match import ExactMatchEvaluator
from .json_valid import JSONValidEvaluator
from .regex import RegexEvaluator

__all__ = [
    "ContainsEvaluator",
    "EvaluationResult",
    "Evaluator",
    "ExactMatchEvaluator",
    "JSONValidEvaluator",
    "RegexEvaluator",
    "get_evaluator",
]


def get_evaluator(type_: str, **params: object) -> Evaluator:
    registry: dict[str, type[Evaluator]] = {
        "exact_match": ExactMatchEvaluator,
        "contains": ContainsEvaluator,
        "regex": RegexEvaluator,
        "json_valid": JSONValidEvaluator,
    }
    if type_ not in registry:
        raise ValueError(
            f"Evaluador desconocido: '{type_}'. Disponibles: {list(registry)}"
        )
    return registry[type_](**params)  # type: ignore[arg-type]
