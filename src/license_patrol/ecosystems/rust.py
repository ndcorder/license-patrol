"""Rust ecosystem plugin (Cargo)."""

from __future__ import annotations

import sys
from pathlib import Path

from license_patrol.models import Dependency, Ecosystem

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


class RustPlugin:
    """Discovers Rust dependencies from Cargo.toml and Cargo.lock."""

    def detect(self, project_dir: str) -> bool:
        p = Path(project_dir)
        return (p / "Cargo.toml").exists()

    def discover_dependencies(self, project_dir: str) -> list[Dependency]:
        p = Path(project_dir)

        if (p / "Cargo.lock").exists():
            return self._parse_cargo_lock(p / "Cargo.lock")
        if (p / "Cargo.toml").exists():
            return self._parse_cargo_toml(p / "Cargo.toml")
        return []

    def _parse_cargo_lock(self, path: Path) -> list[Dependency]:
        """Parse Cargo.lock for exact dependency versions."""
        deps = []
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
            for pkg in data.get("package", []):
                name = pkg.get("name", "")
                version = pkg.get("version", "0.0.0")
                deps.append(
                    Dependency(
                        name=name,
                        version=version,
                        ecosystem=Ecosystem.RUST,
                        source_file=str(path),
                    )
                )
        except Exception:
            pass
        return deps

    def _parse_cargo_toml(self, path: Path) -> list[Dependency]:
        """Parse Cargo.toml for declared dependencies (versions may be ranges)."""
        deps = []
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
            for section in ("dependencies", "dev-dependencies", "build-dependencies"):
                for name, value in data.get(section, {}).items():
                    if isinstance(value, str):
                        version = value
                    elif isinstance(value, dict):
                        version = value.get("version", "0.0.0")
                    else:
                        version = "0.0.0"
                    deps.append(
                        Dependency(
                            name=name,
                            version=version,
                            ecosystem=Ecosystem.RUST,
                            source_file=str(path),
                        )
                    )
        except Exception:
            pass
        return deps
