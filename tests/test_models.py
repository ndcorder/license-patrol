"""Tests for core data models."""

from __future__ import annotations

from license_patrol.models import Dependency, Ecosystem, Policy, PolicyVerdict, ScanResult


def test_dependency_display_license_with_id():
    dep = Dependency(name="foo", version="1.0", ecosystem=Ecosystem.PYTHON, license_id="MIT")
    assert dep.display_license == "MIT"


def test_dependency_display_license_with_name():
    dep = Dependency(
        name="foo", version="1.0", ecosystem=Ecosystem.PYTHON, license_name="MIT License"
    )
    assert dep.display_license == "MIT License"


def test_dependency_display_license_unknown():
    dep = Dependency(name="foo", version="1.0", ecosystem=Ecosystem.PYTHON)
    assert dep.display_license == "UNKNOWN"


def test_ecosystem_values():
    assert Ecosystem.PYTHON.value == "py"
    assert Ecosystem.NPM.value == "npm"
    assert Ecosystem.GO.value == "go"
    assert Ecosystem.RUST.value == "rust"
    assert Ecosystem.PHP.value == "php"
    assert Ecosystem.NUGET.value == "nuget"


def test_policy_defaults():
    p = Policy()
    assert p.allow == []
    assert p.deny == []
    assert p.review == []
    assert p.overrides == {}


def test_scan_result_has_violations():
    dep = Dependency(
        name="foo", version="1.0", ecosystem=Ecosystem.PYTHON, verdict=PolicyVerdict.DENY
    )
    result = ScanResult(dependencies=[dep])
    assert result.has_violations is True


def test_scan_result_no_violations():
    dep = Dependency(
        name="foo", version="1.0", ecosystem=Ecosystem.PYTHON, verdict=PolicyVerdict.ALLOW
    )
    result = ScanResult(dependencies=[dep])
    assert result.has_violations is False


def test_scan_result_category_properties():
    deps = [
        Dependency(name="a", version="1", ecosystem=Ecosystem.PYTHON, verdict=PolicyVerdict.ALLOW),
        Dependency(name="b", version="1", ecosystem=Ecosystem.PYTHON, verdict=PolicyVerdict.DENY),
        Dependency(name="c", version="1", ecosystem=Ecosystem.PYTHON, verdict=PolicyVerdict.REVIEW),
        Dependency(
            name="d", version="1", ecosystem=Ecosystem.PYTHON, verdict=PolicyVerdict.UNKNOWN
        ),
    ]
    result = ScanResult(dependencies=deps)
    assert len(result.allowed) == 1
    assert len(result.denied) == 1
    assert len(result.review_needed) == 1
    assert len(result.unknown) == 1
