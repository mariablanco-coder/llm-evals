"""llm-evals — Framework de evaluación estadística de LLMs."""

__version__ = "0.1.0"

from .core.case import TestCase, TestSuite
from .core.run import Execution, RunResult
from .core.stats import MeanCI, WilsonInterval

__all__ = [
    "Execution",
    "MeanCI",
    "RunResult",
    "TestCase",
    "TestSuite",
    "WilsonInterval",
    "__version__",
]
