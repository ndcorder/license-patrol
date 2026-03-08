"""Python ecosystem plugin (pip, poetry, uv)."""

from __future__ import annotations

import re
from pathlib import Path

from license_patrol.models import Dependency, Ecosystem


class PythonPlugin:
    """Discovers Python dependencies from requirements files, pyproject.toml, and lockfiles."""

    def detect(self, project_dir: str) -> bool:
        p = Path(project_dir)
        markers = [
            "requirements.txt",
            "requirements.lock",
            "pyproject.toml",
            "Pipfile.lock",
            "poetry.lock",
            "uv.lock",
        ]
        return any((p / m).exists() for m in markers)

    def discover_dependencies(self, project_dir: str) -> list[Dependency]:
        p = Path(project_dir)
        deps: list[Dependency] = []

        # Try lockfiles first (most accurate), then fall back to requirements.txt
        if (p / "requirements.lock").exists():
            deps = self._parse_requirements(p / "requirements.lock")
        elif (p / "requirements.txt").exists():
            deps = self._parse_requirements(p / "requirements.txt")

        if (p / "Pipfile.lock").exists():
            deps.extend(self._parse_pipfile_lock(p / "Pipfile.lock"))

        if (p / "poetry.lock").exists():
            deps.extend(self._parse_poetry_lock(p / "poetry.lock"))

        # Deduplicate by name
        seen: dict[str, Dependency] = {}
        for dep in deps:
            if dep.name not in seen:
                seen[dep.name] = dep
        return list(seen.values())

    def _parse_requirements(self, path: Path) -> list[Dependency]:
        """Parse requirements.txt or requirements.lock format."""
        deps = []
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("-"):
                continue
            # Handle lines like: package==1.0.0 or package>=1.0.0
            match = re.match(r"^([a-zA-Z0-9_][a-zA-Z0-9._-]*)\s*[=!<>~]=?\s*([^\s,;#]+)?", line)
            if match:
                name = match.group(1).lower().replace("_", "-")
                version = match.group(2) or "0.0.0"
                # Clean up version (remove ==, >=, etc.)
                version = re.sub(r"^[=<>!~]+", "", version)
                deps.append(
                    Dependency(
                        name=name,
                        version=version,
                        ecosystem=Ecosystem.PYTHON,
                        source_file=str(path),
                    )
                )
        return deps

    def _parse_pipfile_lock(self, path: Path) -> list[Dependency]:
        """Parse Pipfile.lock (JSON format)."""
        import json

        deps = []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            for section in ("default", "develop"):
                packages = data.get(section, {})
                for name, info in packages.items():
                    version = info.get("version", "0.0.0").lstrip("=")
                    deps.append(
                        Dependency(
                            name=name.lower().replace("_", "-"),
                            version=version,
                            ecosystem=Ecosystem.PYTHON,
                            source_file=str(path),
                        )
                    )
        except (json.JSONDecodeError, KeyError):
            pass
        return deps

    def _parse_poetry_lock(self, path: Path) -> list[Dependency]:
        """Parse poetry.lock (TOML format)."""
        import sys

        if sys.version_info >= (3, 11):
            import tomllib
        else:
            import tomli as tomllib

        deps = []
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
            for pkg in data.get("package", []):
                name = pkg.get("name", "")
                version = pkg.get("version", "0.0.0")
                deps.append(
                    Dependency(
                        name=name.lower().replace("_", "-"),
                        version=version,
                        ecosystem=Ecosystem.PYTHON,
                        source_file=str(path),
                    )
                )
        except Exception:
            pass
        return deps
