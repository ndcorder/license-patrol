"""Shared test fixtures."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from license_patrol.models import Dependency, Ecosystem, Policy, PolicyVerdict, ScanResult


@pytest.fixture
def tmp_project(tmp_path: Path) -> Path:
    """Create a temporary project directory."""
    return tmp_path


@pytest.fixture
def python_project(tmp_path: Path) -> Path:
    """Create a temporary Python project with requirements.txt."""
    req = tmp_path / "requirements.txt"
    req.write_text("requests==2.31.0\nflask==3.0.0\nclick==8.1.7\n")
    return tmp_path


@pytest.fixture
def npm_project(tmp_path: Path) -> Path:
    """Create a temporary npm project with package.json."""
    pkg = tmp_path / "package.json"
    pkg.write_text(
        json.dumps(
            {
                "name": "test-project",
                "dependencies": {
                    "express": "^4.18.0",
                    "lodash": "^4.17.21",
                },
                "devDependencies": {
                    "jest": "^29.0.0",
                },
            }
        )
    )
    return tmp_path


@pytest.fixture
def go_project(tmp_path: Path) -> Path:
    """Create a temporary Go project with go.mod."""
    gomod = tmp_path / "go.mod"
    gomod.write_text(
        "module example.com/myproject\n\ngo 1.21\n\n"
        "require (\n"
        "\tgithub.com/gin-gonic/gin v1.9.1\n"
        "\tgithub.com/stretchr/testify v1.8.4\n"
        ")\n"
    )
    return tmp_path


@pytest.fixture
def rust_project(tmp_path: Path) -> Path:
    """Create a temporary Rust project with Cargo.toml."""
    cargo = tmp_path / "Cargo.toml"
    cargo.write_text(
        '[package]\nname = "test"\nversion = "0.1.0"\n\n'
        '[dependencies]\nserde = "1.0"\ntokio = { version = "1.0", features = ["full"] }\n'
    )
    return tmp_path


@pytest.fixture
def php_project(tmp_path: Path) -> Path:
    """Create a temporary PHP project with composer.json."""
    composer = tmp_path / "composer.json"
    composer.write_text(
        json.dumps(
            {
                "require": {
                    "php": ">=8.1",
                    "laravel/framework": "^10.0",
                    "guzzlehttp/guzzle": "^7.0",
                },
            }
        )
    )
    return tmp_path


@pytest.fixture
def nuget_project(tmp_path: Path) -> Path:
    """Create a temporary NuGet project with a .csproj file."""
    csproj = tmp_path / "MyApp.csproj"
    csproj.write_text(
        '<Project Sdk="Microsoft.NET.Sdk">\n'
        "  <ItemGroup>\n"
        '    <PackageReference Include="Newtonsoft.Json" Version="13.0.3" />\n'
        '    <PackageReference Include="Serilog" Version="3.1.1" />\n'
        "  </ItemGroup>\n"
        "</Project>\n"
    )
    return tmp_path


@pytest.fixture
def sample_deps() -> list[Dependency]:
    """Sample dependencies for testing."""
    return [
        Dependency(
            name="requests", version="2.31.0", ecosystem=Ecosystem.PYTHON, license_id="Apache-2.0"
        ),
        Dependency(
            name="flask", version="3.0.0", ecosystem=Ecosystem.PYTHON, license_id="BSD-3-Clause"
        ),
        Dependency(
            name="gpl-lib", version="1.0.0", ecosystem=Ecosystem.PYTHON, license_id="GPL-3.0-only"
        ),
        Dependency(name="unknown-lib", version="0.1.0", ecosystem=Ecosystem.PYTHON),
    ]


@pytest.fixture
def default_policy() -> Policy:
    """Default policy for testing."""
    return Policy(
        allow=["MIT", "Apache-2.0", "BSD-*", "ISC"],
        deny=["GPL-3.0-only", "AGPL-*"],
        review=["LGPL-*", "MPL-2.0"],
    )


@pytest.fixture
def sample_result(sample_deps: list[Dependency]) -> ScanResult:
    """Sample scan result with pre-evaluated verdicts."""
    sample_deps[0].verdict = PolicyVerdict.ALLOW
    sample_deps[1].verdict = PolicyVerdict.ALLOW
    sample_deps[2].verdict = PolicyVerdict.DENY
    sample_deps[3].verdict = PolicyVerdict.UNKNOWN
    return ScanResult(dependencies=sample_deps)
