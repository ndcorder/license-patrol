"""Core data models for license-patrol."""

from __future__ import annotations

import enum
from dataclasses import dataclass, field


class Ecosystem(str, enum.Enum):
    PYTHON = "py"
    NPM = "npm"
    GO = "go"
    RUST = "rust"
    PHP = "php"
    NUGET = "nuget"


class PolicyVerdict(str, enum.Enum):
    ALLOW = "allow"
    DENY = "deny"
    REVIEW = "review"
    UNKNOWN = "unknown"


@dataclass
class Dependency:
    name: str
    version: str
    ecosystem: Ecosystem
    license_id: str | None = None
    license_name: str | None = None
    verdict: PolicyVerdict = PolicyVerdict.UNKNOWN
    source_file: str | None = None

    @property
    def display_license(self) -> str:
        return self.license_id or self.license_name or "UNKNOWN"


@dataclass
class Policy:
    allow: list[str] = field(default_factory=list)
    deny: list[str] = field(default_factory=list)
    review: list[str] = field(default_factory=list)
    overrides: dict[str, str] = field(default_factory=dict)


@dataclass
class ScanResult:
    dependencies: list[Dependency] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def has_violations(self) -> bool:
        return any(d.verdict == PolicyVerdict.DENY for d in self.dependencies)

    @property
    def denied(self) -> list[Dependency]:
        return [d for d in self.dependencies if d.verdict == PolicyVerdict.DENY]

    @property
    def review_needed(self) -> list[Dependency]:
        return [d for d in self.dependencies if d.verdict == PolicyVerdict.REVIEW]

    @property
    def unknown(self) -> list[Dependency]:
        return [d for d in self.dependencies if d.verdict == PolicyVerdict.UNKNOWN]

    @property
    def allowed(self) -> list[Dependency]:
        return [d for d in self.dependencies if d.verdict == PolicyVerdict.ALLOW]
