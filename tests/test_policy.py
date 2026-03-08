"""Tests for the policy evaluation engine."""

from __future__ import annotations

from license_patrol.models import Dependency, Ecosystem, Policy, PolicyVerdict
from license_patrol.policy import evaluate_policy


def _dep(name: str, license_id: str | None = None) -> Dependency:
    return Dependency(name=name, version="1.0", ecosystem=Ecosystem.PYTHON, license_id=license_id)


def test_evaluate_allow():
    policy = Policy(allow=["MIT", "Apache-2.0"])
    deps = [_dep("a", "MIT"), _dep("b", "Apache-2.0")]
    result = evaluate_policy(deps, policy)
    assert all(d.verdict == PolicyVerdict.ALLOW for d in result)


def test_evaluate_deny():
    policy = Policy(deny=["GPL-3.0-only"])
    deps = [_dep("a", "GPL-3.0-only")]
    result = evaluate_policy(deps, policy)
    assert result[0].verdict == PolicyVerdict.DENY


def test_evaluate_review():
    policy = Policy(review=["LGPL-*"])
    deps = [_dep("a", "LGPL-2.1-only")]
    result = evaluate_policy(deps, policy)
    assert result[0].verdict == PolicyVerdict.REVIEW


def test_evaluate_unknown_license():
    policy = Policy(allow=["MIT"])
    deps = [_dep("a", None)]
    result = evaluate_policy(deps, policy)
    assert result[0].verdict == PolicyVerdict.UNKNOWN


def test_evaluate_no_match():
    policy = Policy(allow=["MIT"])
    deps = [_dep("a", "Apache-2.0")]
    result = evaluate_policy(deps, policy)
    assert result[0].verdict == PolicyVerdict.UNKNOWN


def test_deny_takes_priority_over_allow():
    policy = Policy(allow=["GPL-*"], deny=["GPL-3.0-only"])
    deps = [_dep("a", "GPL-3.0-only")]
    result = evaluate_policy(deps, policy)
    assert result[0].verdict == PolicyVerdict.DENY


def test_deny_takes_priority_over_review():
    policy = Policy(deny=["GPL-3.0-only"], review=["GPL-*"])
    deps = [_dep("a", "GPL-3.0-only")]
    result = evaluate_policy(deps, policy)
    assert result[0].verdict == PolicyVerdict.DENY


def test_review_takes_priority_over_allow():
    policy = Policy(allow=["MPL-*"], review=["MPL-2.0"])
    deps = [_dep("a", "MPL-2.0")]
    result = evaluate_policy(deps, policy)
    assert result[0].verdict == PolicyVerdict.REVIEW


def test_wildcard_matching():
    policy = Policy(allow=["BSD-*"])
    deps = [_dep("a", "BSD-2-Clause"), _dep("b", "BSD-3-Clause")]
    result = evaluate_policy(deps, policy)
    assert all(d.verdict == PolicyVerdict.ALLOW for d in result)


def test_overrides_applied():
    policy = Policy(allow=["MIT"], overrides={"mylib": "MIT"})
    deps = [_dep("mylib", None)]
    result = evaluate_policy(deps, policy)
    assert result[0].license_id == "MIT"
    assert result[0].verdict == PolicyVerdict.ALLOW


def test_case_insensitive_matching():
    policy = Policy(allow=["MIT"])
    deps = [_dep("a", "mit")]
    result = evaluate_policy(deps, policy)
    assert result[0].verdict == PolicyVerdict.ALLOW
