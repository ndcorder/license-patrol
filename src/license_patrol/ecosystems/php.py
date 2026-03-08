"""PHP ecosystem plugin (Composer)."""

from __future__ import annotations

import json
from pathlib import Path

from license_patrol.models import Dependency, Ecosystem


class PHPPlugin:
    """Discovers PHP dependencies from composer.json and composer.lock."""

    def detect(self, project_dir: str) -> bool:
        p = Path(project_dir)
        return (p / "composer.json").exists()

    def discover_dependencies(self, project_dir: str) -> list[Dependency]:
        p = Path(project_dir)

        if (p / "composer.lock").exists():
            return self._parse_composer_lock(p / "composer.lock")
        if (p / "composer.json").exists():
            return self._parse_composer_json(p / "composer.json")
        return []

    def _parse_composer_lock(self, path: Path) -> list[Dependency]:
        """Parse composer.lock for exact dependency info."""
        deps = []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            for section in ("packages", "packages-dev"):
                for pkg in data.get(section, []):
                    name = pkg.get("name", "")
                    version = pkg.get("version", "0.0.0").lstrip("v")
                    license_list = pkg.get("license", [])
                    dep = Dependency(
                        name=name,
                        version=version,
                        ecosystem=Ecosystem.PHP,
                        source_file=str(path),
                    )
                    if license_list:
                        from license_patrol.resolver import normalize_license

                        dep.license_id = normalize_license(license_list[0])
                    deps.append(dep)
        except (json.JSONDecodeError, KeyError):
            pass
        return deps

    def _parse_composer_json(self, path: Path) -> list[Dependency]:
        """Parse composer.json for declared dependencies."""
        deps = []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            for section in ("require", "require-dev"):
                for name, version_spec in data.get(section, {}).items():
                    if name == "php" or name.startswith("ext-"):
                        continue
                    version = version_spec.lstrip("^~>=<")
                    deps.append(
                        Dependency(
                            name=name,
                            version=version,
                            ecosystem=Ecosystem.PHP,
                            source_file=str(path),
                        )
                    )
        except (json.JSONDecodeError, KeyError):
            pass
        return deps
