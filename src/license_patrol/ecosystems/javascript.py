"""JavaScript/Node.js ecosystem plugin (npm, yarn, pnpm)."""

from __future__ import annotations

import json
from pathlib import Path

from license_patrol.models import Dependency, Ecosystem


class JavaScriptPlugin:
    """Discovers JavaScript dependencies from package.json and lockfiles."""

    def detect(self, project_dir: str) -> bool:
        p = Path(project_dir)
        markers = ["package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml"]
        return any((p / m).exists() for m in markers)

    def discover_dependencies(self, project_dir: str) -> list[Dependency]:
        p = Path(project_dir)
        deps: list[Dependency] = []

        # Prefer lockfile for exact versions
        if (p / "package-lock.json").exists():
            deps = self._parse_package_lock(p / "package-lock.json")
        elif (p / "package.json").exists():
            deps = self._parse_package_json(p / "package.json")

        # Deduplicate
        seen: dict[str, Dependency] = {}
        for dep in deps:
            if dep.name not in seen:
                seen[dep.name] = dep
        return list(seen.values())

    def _parse_package_json(self, path: Path) -> list[Dependency]:
        """Parse package.json for dependencies."""
        deps = []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            for section in ("dependencies", "devDependencies"):
                for name, version_spec in data.get(section, {}).items():
                    version = version_spec.lstrip("^~>=<")
                    deps.append(
                        Dependency(
                            name=name,
                            version=version,
                            ecosystem=Ecosystem.NPM,
                            source_file=str(path),
                        )
                    )
        except (json.JSONDecodeError, KeyError):
            pass
        return deps

    def _parse_package_lock(self, path: Path) -> list[Dependency]:
        """Parse package-lock.json for exact dependency versions."""
        deps = []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            lock_version = data.get("lockfileVersion", 1)

            if lock_version >= 2:
                # v2/v3 format: packages field with node_modules paths
                packages = data.get("packages", {})
                for pkg_path, info in packages.items():
                    if not pkg_path:  # Skip root
                        continue
                    # Extract package name from path
                    name = pkg_path.split("node_modules/")[-1]
                    version = info.get("version", "0.0.0")
                    license_str = info.get("license")
                    dep = Dependency(
                        name=name,
                        version=version,
                        ecosystem=Ecosystem.NPM,
                        source_file=str(path),
                    )
                    if license_str:
                        from license_patrol.resolver import normalize_license

                        dep.license_id = normalize_license(license_str)
                    deps.append(dep)
            else:
                # v1 format: dependencies field
                dependencies = data.get("dependencies", {})
                for name, info in dependencies.items():
                    version = info.get("version", "0.0.0")
                    deps.append(
                        Dependency(
                            name=name,
                            version=version,
                            ecosystem=Ecosystem.NPM,
                            source_file=str(path),
                        )
                    )
        except (json.JSONDecodeError, KeyError):
            pass
        return deps
