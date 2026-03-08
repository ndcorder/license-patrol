"""Go ecosystem plugin."""

from __future__ import annotations

import re
from pathlib import Path

from license_patrol.models import Dependency, Ecosystem


class GoPlugin:
    """Discovers Go dependencies from go.mod and go.sum."""

    def detect(self, project_dir: str) -> bool:
        p = Path(project_dir)
        return (p / "go.mod").exists()

    def discover_dependencies(self, project_dir: str) -> list[Dependency]:
        p = Path(project_dir)
        deps: list[Dependency] = []

        if (p / "go.sum").exists():
            deps = self._parse_go_sum(p / "go.sum")
        elif (p / "go.mod").exists():
            deps = self._parse_go_mod(p / "go.mod")

        # Deduplicate by name
        seen: dict[str, Dependency] = {}
        for dep in deps:
            if dep.name not in seen:
                seen[dep.name] = dep
        return list(seen.values())

    def _parse_go_mod(self, path: Path) -> list[Dependency]:
        """Parse go.mod for dependencies."""
        deps = []
        in_require = False
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("require ("):
                in_require = True
                continue
            if line == ")":
                in_require = False
                continue
            if in_require or line.startswith("require "):
                line = line.removeprefix("require ")
                match = re.match(r"^(\S+)\s+(v?\S+)", line)
                if match:
                    module = match.group(1)
                    version = match.group(2)
                    deps.append(
                        Dependency(
                            name=module,
                            version=version,
                            ecosystem=Ecosystem.GO,
                            source_file=str(path),
                        )
                    )
        return deps

    def _parse_go_sum(self, path: Path) -> list[Dependency]:
        """Parse go.sum for dependency versions."""
        deps = []
        seen = set()
        for line in path.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split()
            if len(parts) >= 2:
                module = parts[0]
                version = parts[1].split("/")[0]  # Remove /go.mod suffix
                key = (module, version)
                if key not in seen:
                    seen.add(key)
                    deps.append(
                        Dependency(
                            name=module,
                            version=version,
                            ecosystem=Ecosystem.GO,
                            source_file=str(path),
                        )
                    )
        return deps
