"""NuGet ecosystem plugin (C#/.NET)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from license_patrol.models import Dependency, Ecosystem


class NuGetPlugin:
    """Discovers NuGet dependencies from .csproj files and packages.lock.json."""

    def detect(self, project_dir: str) -> bool:
        p = Path(project_dir)
        if (p / "packages.lock.json").exists():
            return True
        return bool(list(p.glob("*.csproj")))

    def discover_dependencies(self, project_dir: str) -> list[Dependency]:
        p = Path(project_dir)

        if (p / "packages.lock.json").exists():
            return self._parse_packages_lock(p / "packages.lock.json")

        # Fall back to .csproj files
        deps = []
        for csproj in p.glob("**/*.csproj"):
            deps.extend(self._parse_csproj(csproj))
        return deps

    def _parse_packages_lock(self, path: Path) -> list[Dependency]:
        """Parse packages.lock.json."""
        deps = []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            for _framework, packages in data.get("dependencies", {}).items():
                for name, info in packages.items():
                    resolved = info.get("resolved", "0.0.0")
                    deps.append(
                        Dependency(
                            name=name,
                            version=resolved,
                            ecosystem=Ecosystem.NUGET,
                            source_file=str(path),
                        )
                    )
        except (json.JSONDecodeError, KeyError):
            pass

        # Deduplicate
        seen: dict[str, Dependency] = {}
        for dep in deps:
            if dep.name not in seen:
                seen[dep.name] = dep
        return list(seen.values())

    def _parse_csproj(self, path: Path) -> list[Dependency]:
        """Parse a .csproj file for PackageReference elements."""
        deps = []
        content = path.read_text(encoding="utf-8")
        # Simple regex parse — handles multiline attributes
        pattern = r'<PackageReference\s+Include="([^"]+)"\s+Version="([^"]+)"'
        for match in re.finditer(pattern, content, re.DOTALL):
            name = match.group(1)
            version = match.group(2)
            deps.append(
                Dependency(
                    name=name,
                    version=version,
                    ecosystem=Ecosystem.NUGET,
                    source_file=str(path),
                )
            )
        return deps
