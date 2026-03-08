"""Tests for configuration loading."""

from __future__ import annotations

from pathlib import Path

from license_patrol.config import (
    BUILTIN_POLICIES,
    DEFAULT_CONFIG_TEMPLATE,
    load_config,
    load_policy,
)


def test_load_config_no_file(tmp_path: Path):
    config = load_config(tmp_path)
    assert config == {}


def test_load_config_with_file(tmp_path: Path):
    config_file = tmp_path / ".license-patrol.toml"
    config_file.write_text('[policy]\nallow = ["MIT"]\n')
    config = load_config(tmp_path)
    assert config["policy"]["allow"] == ["MIT"]


def test_load_policy_no_config(tmp_path: Path):
    policy = load_policy(tmp_path)
    assert policy.allow == []
    assert policy.deny == []


def test_load_policy_from_config(tmp_path: Path):
    config_file = tmp_path / ".license-patrol.toml"
    config_file.write_text('[policy]\nallow = ["MIT", "Apache-2.0"]\ndeny = ["GPL-3.0-only"]\n')
    policy = load_policy(tmp_path)
    assert "MIT" in policy.allow
    assert "GPL-3.0-only" in policy.deny


def test_load_policy_builtin_strict(tmp_path: Path):
    policy = load_policy(tmp_path, "strict")
    assert "MIT" in policy.allow
    assert "GPL-*" in policy.deny


def test_load_policy_builtin_permissive(tmp_path: Path):
    policy = load_policy(tmp_path, "permissive")
    assert "GPL-3.0-only" in policy.allow
    assert "AGPL-*" in policy.deny


def test_load_policy_with_overrides(tmp_path: Path):
    config_file = tmp_path / ".license-patrol.toml"
    config_file.write_text('[policy]\nallow = ["MIT"]\n\n[overrides]\n"my-pkg" = "MIT"\n')
    policy = load_policy(tmp_path)
    assert policy.overrides["my-pkg"] == "MIT"


def test_builtin_policies_exist():
    assert "strict" in BUILTIN_POLICIES
    assert "permissive" in BUILTIN_POLICIES


def test_default_config_template_is_valid_toml():
    import sys

    if sys.version_info >= (3, 11):
        import tomllib
    else:
        import tomli as tomllib
    data = tomllib.loads(DEFAULT_CONFIG_TEMPLATE)
    assert "policy" in data
    assert "allow" in data["policy"]
