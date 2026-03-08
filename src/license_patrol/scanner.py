"""Main scanner that orchestrates ecosystem detection, dependency discovery, and license resolution."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from license_patrol.config import load_policy
from license_patrol.ecosystems import EcosystemPlugin
from license_patrol.ecosystems.golang import GoPlugin
from license_patrol.ecosystems.javascript import JavaScriptPlugin
from license_patrol.ecosystems.nuget import NuGetPlugin
from license_patrol.ecosystems.php import PHPPlugin
from license_patrol.ecosystems.python import PythonPlugin
from license_patrol.ecosystems.rust import RustPlugin
from license_patrol.models import Dependency, Ecosystem, ScanResult
from license_patrol.policy import evaluate_policy
from license_patrol.resolver import resolve_licenses

logger = logging.getLogger(__name__)

ALL_PLUGINS: dict[Ecosystem, EcosystemPlugin] = {
    Ecosystem.PYTHON: PythonPlugin(),
    Ecosystem.NPM: JavaScriptPlugin(),
    Ecosystem.GO: GoPlugin(),
    Ecosystem.RUST: RustPlugin(),
    Ecosystem.PHP: PHPPlugin(),
    Ecosystem.NUGET: NuGetPlugin(),
}


def detect_ecosystems(project_dir: str) -> list[Ecosystem]:
    """Auto-detect which ecosystems are present in the project."""
    detected = []
    for ecosystem, plugin in ALL_PLUGINS.items():
        if plugin.detect(project_dir):
            detected.append(ecosystem)
    return detected


def discover_dependencies(
    project_dir: str, ecosystems: list[Ecosystem] | None = None
) -> list[Dependency]:
    """Discover all dependencies in the project."""
    if ecosystems is None:
        ecosystems = detect_ecosystems(project_dir)

    all_deps: list[Dependency] = []
    for ecosystem in ecosystems:
        plugin = ALL_PLUGINS.get(ecosystem)
        if plugin:
            deps = plugin.discover_dependencies(project_dir)
            all_deps.extend(deps)

    return all_deps


def scan(
    project_dir: str,
    ecosystems: list[Ecosystem] | None = None,
    policy_name: str | None = None,
    skip_resolve: bool = False,
) -> ScanResult:
    """Run a full scan: discover deps, resolve licenses, evaluate policy."""
    result = ScanResult()

    # Discover
    deps = discover_dependencies(project_dir, ecosystems)
    if not deps:
        return result

    # Resolve licenses
    if not skip_resolve:
        try:
            deps = asyncio.run(resolve_licenses(deps))
        except Exception as e:
            result.errors.append(f"License resolution error: {e}")

    # Apply policy
    policy = load_policy(Path(project_dir), policy_name)
    deps = evaluate_policy(deps, policy)

    result.dependencies = deps
    return result
