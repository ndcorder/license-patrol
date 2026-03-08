"""Ecosystem plugins for dependency discovery."""

from __future__ import annotations

from typing import Protocol

from license_patrol.models import Dependency


class EcosystemPlugin(Protocol):
    """Protocol for ecosystem plugins."""

    def detect(self, project_dir: str) -> bool:
        """Check if this ecosystem is present in the project directory."""
        ...

    def discover_dependencies(self, project_dir: str) -> list[Dependency]:
        """Discover dependencies from lockfiles/manifests."""
        ...
