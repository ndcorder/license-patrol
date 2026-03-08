"""Tests for ecosystem plugins."""

from __future__ import annotations

import json
from pathlib import Path

from license_patrol.ecosystems.golang import GoPlugin
from license_patrol.ecosystems.javascript import JavaScriptPlugin
from license_patrol.ecosystems.nuget import NuGetPlugin
from license_patrol.ecosystems.php import PHPPlugin
from license_patrol.ecosystems.python import PythonPlugin
from license_patrol.ecosystems.rust import RustPlugin
from license_patrol.models import Ecosystem

# --- Python Plugin ---


class TestPythonPlugin:
    def test_detect_requirements(self, python_project: Path):
        plugin = PythonPlugin()
        assert plugin.detect(str(python_project)) is True

    def test_detect_no_files(self, tmp_path: Path):
        plugin = PythonPlugin()
        assert plugin.detect(str(tmp_path)) is False

    def test_discover_requirements(self, python_project: Path):
        plugin = PythonPlugin()
        deps = plugin.discover_dependencies(str(python_project))
        assert len(deps) == 3
        names = {d.name for d in deps}
        assert "requests" in names
        assert "flask" in names
        assert "click" in names
        assert all(d.ecosystem == Ecosystem.PYTHON for d in deps)

    def test_discover_requirements_with_comments(self, tmp_path: Path):
        req = tmp_path / "requirements.txt"
        req.write_text("# comment\nrequests==2.31.0\n-r other.txt\n")
        plugin = PythonPlugin()
        deps = plugin.discover_dependencies(str(tmp_path))
        assert len(deps) == 1
        assert deps[0].name == "requests"

    def test_discover_pipfile_lock(self, tmp_path: Path):
        lock = tmp_path / "Pipfile.lock"
        lock.write_text(
            json.dumps(
                {
                    "default": {
                        "requests": {"version": "==2.31.0"},
                        "flask": {"version": "==3.0.0"},
                    },
                    "develop": {},
                }
            )
        )
        plugin = PythonPlugin()
        deps = plugin.discover_dependencies(str(tmp_path))
        assert len(deps) == 2

    def test_discover_poetry_lock(self, tmp_path: Path):
        lock = tmp_path / "poetry.lock"
        lock.write_text(
            '[[package]]\nname = "requests"\nversion = "2.31.0"\n\n'
            '[[package]]\nname = "flask"\nversion = "3.0.0"\n'
        )
        plugin = PythonPlugin()
        deps = plugin.discover_dependencies(str(tmp_path))
        assert len(deps) == 2


# --- JavaScript Plugin ---


class TestJavaScriptPlugin:
    def test_detect(self, npm_project: Path):
        plugin = JavaScriptPlugin()
        assert plugin.detect(str(npm_project)) is True

    def test_detect_no_files(self, tmp_path: Path):
        plugin = JavaScriptPlugin()
        assert plugin.detect(str(tmp_path)) is False

    def test_discover_package_json(self, npm_project: Path):
        plugin = JavaScriptPlugin()
        deps = plugin.discover_dependencies(str(npm_project))
        assert len(deps) == 3
        names = {d.name for d in deps}
        assert "express" in names
        assert "lodash" in names
        assert "jest" in names

    def test_discover_package_lock_v2(self, tmp_path: Path):
        lock = tmp_path / "package-lock.json"
        lock.write_text(
            json.dumps(
                {
                    "lockfileVersion": 2,
                    "packages": {
                        "": {},
                        "node_modules/express": {"version": "4.18.2", "license": "MIT"},
                        "node_modules/lodash": {"version": "4.17.21", "license": "MIT"},
                    },
                }
            )
        )
        plugin = JavaScriptPlugin()
        deps = plugin.discover_dependencies(str(tmp_path))
        assert len(deps) == 2
        assert all(d.license_id == "MIT" for d in deps)


# --- Go Plugin ---


class TestGoPlugin:
    def test_detect(self, go_project: Path):
        plugin = GoPlugin()
        assert plugin.detect(str(go_project)) is True

    def test_detect_no_files(self, tmp_path: Path):
        plugin = GoPlugin()
        assert plugin.detect(str(tmp_path)) is False

    def test_discover_go_mod(self, go_project: Path):
        plugin = GoPlugin()
        deps = plugin.discover_dependencies(str(go_project))
        assert len(deps) == 2
        names = {d.name for d in deps}
        assert "github.com/gin-gonic/gin" in names

    def test_discover_go_sum(self, tmp_path: Path):
        gomod = tmp_path / "go.mod"
        gomod.write_text("module test\n")
        gosum = tmp_path / "go.sum"
        gosum.write_text(
            "github.com/pkg/errors v0.9.1 h1:abc=\ngithub.com/pkg/errors v0.9.1/go.mod h1:def=\n"
        )
        plugin = GoPlugin()
        deps = plugin.discover_dependencies(str(tmp_path))
        assert len(deps) == 1
        assert deps[0].name == "github.com/pkg/errors"


# --- Rust Plugin ---


class TestRustPlugin:
    def test_detect(self, rust_project: Path):
        plugin = RustPlugin()
        assert plugin.detect(str(rust_project)) is True

    def test_detect_no_files(self, tmp_path: Path):
        plugin = RustPlugin()
        assert plugin.detect(str(tmp_path)) is False

    def test_discover_cargo_toml(self, rust_project: Path):
        plugin = RustPlugin()
        deps = plugin.discover_dependencies(str(rust_project))
        assert len(deps) == 2
        names = {d.name for d in deps}
        assert "serde" in names
        assert "tokio" in names

    def test_discover_cargo_lock(self, tmp_path: Path):
        lock = tmp_path / "Cargo.lock"
        lock.write_text(
            '[[package]]\nname = "serde"\nversion = "1.0.193"\n\n'
            '[[package]]\nname = "tokio"\nversion = "1.35.0"\n'
        )
        # Need Cargo.toml for detect
        (tmp_path / "Cargo.toml").write_text('[package]\nname = "test"\nversion = "0.1.0"\n')
        plugin = RustPlugin()
        deps = plugin.discover_dependencies(str(tmp_path))
        assert len(deps) == 2


# --- PHP Plugin ---


class TestPHPPlugin:
    def test_detect(self, php_project: Path):
        plugin = PHPPlugin()
        assert plugin.detect(str(php_project)) is True

    def test_detect_no_files(self, tmp_path: Path):
        plugin = PHPPlugin()
        assert plugin.detect(str(tmp_path)) is False

    def test_discover_composer_json(self, php_project: Path):
        plugin = PHPPlugin()
        deps = plugin.discover_dependencies(str(php_project))
        # Should skip "php" and "ext-*"
        assert len(deps) == 2
        names = {d.name for d in deps}
        assert "laravel/framework" in names
        assert "guzzlehttp/guzzle" in names

    def test_discover_composer_lock(self, tmp_path: Path):
        lock = tmp_path / "composer.lock"
        lock.write_text(
            json.dumps(
                {
                    "packages": [
                        {"name": "laravel/framework", "version": "v10.0.0", "license": ["MIT"]},
                    ],
                    "packages-dev": [],
                }
            )
        )
        (tmp_path / "composer.json").write_text("{}")
        plugin = PHPPlugin()
        deps = plugin.discover_dependencies(str(tmp_path))
        assert len(deps) == 1
        assert deps[0].license_id == "MIT"


# --- NuGet Plugin ---


class TestNuGetPlugin:
    def test_detect(self, nuget_project: Path):
        plugin = NuGetPlugin()
        assert plugin.detect(str(nuget_project)) is True

    def test_detect_no_files(self, tmp_path: Path):
        plugin = NuGetPlugin()
        assert plugin.detect(str(tmp_path)) is False

    def test_discover_csproj(self, nuget_project: Path):
        plugin = NuGetPlugin()
        deps = plugin.discover_dependencies(str(nuget_project))
        assert len(deps) == 2
        names = {d.name for d in deps}
        assert "Newtonsoft.Json" in names
        assert "Serilog" in names

    def test_discover_packages_lock(self, tmp_path: Path):
        lock = tmp_path / "packages.lock.json"
        lock.write_text(
            json.dumps(
                {
                    "dependencies": {
                        "net8.0": {
                            "Newtonsoft.Json": {"resolved": "13.0.3"},
                        },
                    },
                }
            )
        )
        plugin = NuGetPlugin()
        deps = plugin.discover_dependencies(str(tmp_path))
        assert len(deps) == 1
        assert deps[0].version == "13.0.3"
