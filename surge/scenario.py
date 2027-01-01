"""Loads a scenario file and checks that it makes sense."""

from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class ScenarioError(Exception):
    """The scenario file is missing or invalid. The message is safe to show to the user."""


class _Model(BaseModel):
    # Reject unknown fields, so a typo is an error instead of being ignored.
    model_config = ConfigDict(extra="forbid")


class Stage(_Model):
    duration: float = Field(gt=0)  # seconds
    rps: float | None = Field(default=None, gt=0)  # hold this rate
    ramp_to: float | None = Field(default=None, ge=0)  # climb or fall to this rate

    @model_validator(mode="after")
    def _exactly_one_rate(self) -> "Stage":
        if (self.rps is None) == (self.ramp_to is None):
            raise ValueError("needs exactly one of 'rps' or 'ramp_to'")
        return self


class Request(_Model):
    name: str
    method: Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
    path: str = Field(pattern="^/")
    weight: float = Field(default=1, gt=0)
    headers: dict[str, str] = {}
    # Called "json" in the file. Pydantic models already have a method with that name.
    json_body: Any = Field(default=None, alias="json")


class Scenario(_Model):
    name: str
    base_url: str
    stages: list[Stage] = Field(min_length=1)
    requests: list[Request] = Field(min_length=1)
    timeout: float = Field(default=5, gt=0)  # seconds
    max_in_flight: int = Field(default=200, gt=0)

    @field_validator("base_url")
    @classmethod
    def _valid_url(cls, url: str) -> str:
        parts = urlsplit(url)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            raise ValueError("must look like http://localhost:8080")
        return url.rstrip("/")

    @property
    def is_local(self) -> bool:
        return urlsplit(self.base_url).hostname in LOCAL_HOSTS

    @property
    def duration(self) -> float:
        return sum(stage.duration for stage in self.stages)


def load_scenario(path: Path) -> Scenario:
    try:
        data = yaml.safe_load(path.read_text())
    except (OSError, UnicodeDecodeError) as exc:
        raise ScenarioError(f"Cannot read {path}: {exc}") from exc
    except yaml.YAMLError as exc:
        raise ScenarioError(f"{path} is not valid YAML: {exc}") from exc

    if not isinstance(data, dict):
        raise ScenarioError(f"{path} must contain fields such as 'name' and 'base_url'")

    try:
        return Scenario.model_validate(data)
    except ValidationError as exc:
        raise ScenarioError(f"{path} has problems:\n{_describe(exc)}") from exc


def _describe(exc: ValidationError) -> str:
    """One line per problem, for example '  stages.0.duration: Field required'."""
    lines = []
    for error in exc.errors():
        where = ".".join(str(part) for part in error["loc"])
        lines.append(f"  {where}: {error['msg'].removeprefix('Value error, ')}")
    return "\n".join(lines)
