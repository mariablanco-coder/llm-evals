"""Estadística inferencial para evaluación de LLMs."""

from __future__ import annotations
from dataclasses import dataclass
import math

from scipy import stats


@dataclass(frozen=True, slots=True)
class WilsonInterval:
    successes: int
    trials: int
    confidence: float
    point: float
    lower: float
    upper: float

    @classmethod
    def compute(cls, successes: int, trials: int, confidence: float = 0.95) -> "WilsonInterval":
        if trials <= 0:
            raise ValueError(f"trials debe ser > 0, recibido {trials}")
        if not 0 <= successes <= trials:
            raise ValueError(f"successes ({successes}) fuera de [0, {trials}]")
        if not 0 < confidence < 1:
            raise ValueError(f"confidence debe estar en (0, 1), recibido {confidence}")

        n = trials
        p_hat = successes / n
        z = float(stats.norm.ppf(1 - (1 - confidence) / 2))
        denom = 1 + z * z / n
        centre = (p_hat + z * z / (2 * n)) / denom
        half = z * math.sqrt(p_hat * (1 - p_hat) / n + z * z / (4 * n * n)) / denom

        # Redondear a 12 decimales antes de acotar — evita que un
        # 0.9999999999999999 escape del clamp por precisión FP.
        lower = round(centre - half, 12)
        upper = round(centre + half, 12)

        return cls(
            successes=successes,
            trials=trials,
            confidence=confidence,
            point=p_hat,
            lower=max(0.0, lower),
            upper=min(1.0, upper),
        )

    def summary(self) -> str:
        return (
            f"{self.point:.1%} "
            f"[{self.lower:.1%}, {self.upper:.1%}] "
            f"(n={self.trials}, {self.confidence:.0%} CI)"
        )


@dataclass(frozen=True, slots=True)
class MeanCI:
    n: int
    mean: float
    std: float
    confidence: float
    lower: float
    upper: float

    @classmethod
    def compute(cls, values, confidence: float = 0.95) -> "MeanCI":
        if not values:
            raise ValueError("values no puede estar vacío.")
        if not 0 < confidence < 1:
            raise ValueError(f"confidence debe estar en (0, 1), recibido {confidence}")

        n = len(values)
        mean = sum(values) / n

        if n == 1:
            return cls(n=1, mean=mean, std=0.0, confidence=confidence,
                       lower=mean, upper=mean)

        var = sum((x - mean) ** 2 for x in values) / (n - 1)
        std = math.sqrt(var)
        sem = std / math.sqrt(n)

        t_crit = float(stats.t.ppf(1 - (1 - confidence) / 2, df=n - 1))
        half = t_crit * sem

        return cls(
            n=n,
            mean=mean,
            std=std,
            confidence=confidence,
            lower=mean - half,
            upper=mean + half,
        )

    def summary(self, unit: str = "") -> str:
        suffix = f" {unit}" if unit else ""
        return (
            f"{self.mean:.3f}{suffix} "
            f"[{self.lower:.3f}, {self.upper:.3f}] "
            f"(n={self.n}, {self.confidence:.0%} CI)"
        )
