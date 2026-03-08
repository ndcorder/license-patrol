"""Tests for the scanner module."""

from __future__ import annotations

from pathlib import Path

from license_patrol.models import Ecosystem
from license_patrol.scanner import detect_ecosystems, discover_dependencies, scan


def test_detect_ecosystems_python(python_project: Path):
    ecosystems = detect_ecosystems(str(python_project))
    assert Ecosystem.PYTHON in ecosystems


def test_detect_ecosystems_npm(npm_project: Path):
    ecosystems = detect_ecosystems(str(npm_project))
    assert Ecosystem.NPM in ecosystems


def test_detect_ecosystems_empty(tmp_path: Path):
    ecosystems = detect_ecosystems(str(tmp_path))
    assert ecosystems == []


def test_discover_dependencies_python(python_project: Path):
    deps = discover_dependencies(str(python_project), [Ecosystem.PYTHON])
    assert len(deps) == 3
    assert all(d.ecosystem == Ecosystem.PYTHON for d in deps)


def test_discover_dependencies_auto_detect(python_project: Path):
    deps = discover_dependencies(str(python_project))
    assert len(deps) == 3


def test_scan_with_policy(python_project: Path):
    # Create a policy file
    config = python_project / ".license-patrol.toml"
    config.write_text('[policy]\nallow = ["MIT"]\ndeny = ["GPL-*"]\n')

    result = scan(str(python_project), skip_resolve=True)
    assert len(result.dependencies) == 3


def test_scan_empty_project(tmp_path: Path):
    result = scan(str(tmp_path), skip_resolve=True)
    assert len(result.dependencies) == 0
    assert not result.has_violations


def test_scan_specific_ecosystems(python_project: Path):
    result = scan(str(python_project), ecosystems=[Ecosystem.NPM], skip_resolve=True)
    assert len(result.dependencies) == 0


def test_scan_builtin_strict_policy(python_project: Path):
    result = scan(str(python_project), policy_name="strict", skip_resolve=True)
    assert len(result.dependencies) == 3
