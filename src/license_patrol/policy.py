"""Policy evaluation engine."""

from __future__ import annotations

import fnmatch

from license_patrol.models import Dependency, Policy, PolicyVerdict


def evaluate_policy(dependencies: list[Dependency], policy: Policy) -> list[Dependency]:
    """Evaluate each dependency against the policy and set its verdict."""
    for dep in dependencies:
        # Check overrides first
        if dep.name in policy.overrides:
            dep.license_id = policy.overrides[dep.name]

        license_id = dep.display_license
        if license_id == "UNKNOWN":
            dep.verdict = PolicyVerdict.UNKNOWN
            continue

        dep.verdict = _match_license(license_id, policy)

    return dependencies


def _match_license(license_id: str, policy: Policy) -> PolicyVerdict:
    """Match a license identifier against policy rules.

    Priority: deny > review > allow > unknown
    """
    # Check deny first (highest priority)
    if _matches_any(license_id, policy.deny):
        return PolicyVerdict.DENY

    # Then check review
    if _matches_any(license_id, policy.review):
        return PolicyVerdict.REVIEW

    # Then check allow
    if _matches_any(license_id, policy.allow):
        return PolicyVerdict.ALLOW

    # No match — unknown
    return PolicyVerdict.UNKNOWN


def _matches_any(license_id: str, patterns: list[str]) -> bool:
    """Check if a license identifier matches any of the given patterns."""
    for pattern in patterns:
        if fnmatch.fnmatch(license_id, pattern):
            return True
        # Also check case-insensitively
        if fnmatch.fnmatch(license_id.lower(), pattern.lower()):
            return True
    return False
