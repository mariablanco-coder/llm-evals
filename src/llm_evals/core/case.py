"""Modelo de datos: casos de test y suites."""

from __future__ import annotations
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field


class EvaluatorSpec(BaseModel):
    type: str = Field(..., description="Nombre del evaluador registrado.")
    params: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(extra="allow")

    def model_post_init(self, _context: Any) -> None:
        extras: dict[str, Any] = {}
        for key, value in self.__pydantic_extra__.items():  # type: ignore[union-attr]
            if key != "params":
                extras[key] = value
        if extras and not self.params:
            self.params = extras


class TestCase(BaseModel):
    id: str
    prompt: str
    system: str | None = None
    expected: str | None = None
    evaluators: list[EvaluatorSpec] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    weight: float = 1.0

    model_config = ConfigDict(extra="forbid")


class TestSuite(BaseModel):
    name: str
    description: str | None = None
    system: str | None = None
    cases: list[TestCase]

    model_config = ConfigDict(extra="forbid")

    @classmethod
    def from_yaml(cls, path: str | Path) -> "TestSuite":
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return cls.model_validate(data)

    def resolve_system(self, case: TestCase) -> str | None:
        return case.system or self.system
