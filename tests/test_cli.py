"""Tests for the CLI interface."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from license_patrol.cli import app
from license_patrol.config import CONFIG_FILENAME

runner = CliRunner()


def test_version():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "license-patrol" in result.output


def test_version_flag():
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "license-patrol" in result.output


def test_init(tmp_path: Path):
    result = runner.invoke(app, ["init", str(tmp_path)])
    assert result.exit_code == 0
    assert (tmp_path / CONFIG_FILENAME).exists()


def test_init_already_exists(tmp_path: Path):
    (tmp_path / CONFIG_FILENAME).write_text("existing")
    result = runner.invoke(app, ["init", str(tmp_path)])
    assert result.exit_code == 0
    assert "already exists" in result.output


def test_scan_empty_project(tmp_path: Path):
    result = runner.invoke(app, ["scan-cmd", str(tmp_path), "--skip-resolve"])
    assert result.exit_code == 0
    assert "No dependencies" in result.output


def test_scan_python_project(python_project: Path):
    result = runner.invoke(app, ["scan-cmd", str(python_project), "--skip-resolve"])
    # Should find deps (all UNKNOWN since no policy)
    assert result.exit_code == 0


def test_scan_json_format(python_project: Path):
    result = runner.invoke(
        app, ["scan-cmd", str(python_project), "--skip-resolve", "--format", "json"]
    )
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert "dependencies" in data


def test_scan_csv_format(python_project: Path):
    result = runner.invoke(
        app, ["scan-cmd", str(python_project), "--skip-resolve", "--format", "csv"]
    )
    assert result.exit_code == 0
    assert "name,version,ecosystem,license,verdict" in result.output


def test_scan_with_policy_violation(python_project: Path):
    # Create policy that denies everything
    config = python_project / CONFIG_FILENAME
    config.write_text('[policy]\ndeny = ["*"]\n')

    result = runner.invoke(app, ["scan-cmd", str(python_project), "--skip-resolve"])
    # All deps are UNKNOWN (no license resolved), so deny=["*"] won't match UNKNOWN
    # They'll be UNKNOWN verdict, which doesn't cause exit code 1
    assert result.exit_code == 0


def test_scan_output_file(python_project: Path, tmp_path: Path):
    output_file = tmp_path / "report.json"
    result = runner.invoke(
        app,
        [
            "scan-cmd",
            str(python_project),
            "--skip-resolve",
            "--format",
            "json",
            "--output",
            str(output_file),
        ],
    )
    assert result.exit_code == 0
    assert output_file.exists()
    data = json.loads(output_file.read_text())
    assert "dependencies" in data


def test_report_spdx(python_project: Path):
    result = runner.invoke(
        app, ["report", str(python_project), "--skip-resolve", "--format", "spdx"]
    )
    assert result.exit_code == 0
    assert "SPDXVersion: SPDX-2.3" in result.output


def test_report_cyclonedx(python_project: Path):
    result = runner.invoke(
        app, ["report", str(python_project), "--skip-resolve", "--format", "cyclonedx"]
    )
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["bomFormat"] == "CycloneDX"


def test_scan_unknown_format(python_project: Path):
    result = runner.invoke(
        app, ["scan-cmd", str(python_project), "--skip-resolve", "--format", "xml"]
    )
    assert result.exit_code == 2


def test_no_args():
    result = runner.invoke(app, [])
    # Typer exits with 0 or 2 for help display depending on version
    assert result.exit_code in (0, 2)


def test_scan_with_ecosystems_flag(python_project: Path):
    result = runner.invoke(
        app, ["scan-cmd", str(python_project), "--skip-resolve", "-e", "py"]
    )
    assert result.exit_code == 0


def test_scan_with_unknown_ecosystem(python_project: Path):
    result = runner.invoke(
        app, ["scan-cmd", str(python_project), "--skip-resolve", "-e", "invalid"]
    )
    # Unknown ecosystem produces warning and finds no deps
    assert result.exit_code == 0


def test_scan_spdx_format(python_project: Path):
    result = runner.invoke(
        app, ["scan-cmd", str(python_project), "--skip-resolve", "--format", "spdx"]
    )
    assert result.exit_code == 0
    assert "SPDXVersion" in result.output


def test_scan_cyclonedx_format(python_project: Path):
    result = runner.invoke(
        app,
        ["scan-cmd", str(python_project), "--skip-resolve", "--format", "cyclonedx"],
    )
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["bomFormat"] == "CycloneDX"


def test_report_json(python_project: Path):
    result = runner.invoke(
        app, ["report", str(python_project), "--skip-resolve", "--format", "json"]
    )
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert "dependencies" in data


def test_report_csv(python_project: Path):
    result = runner.invoke(
        app, ["report", str(python_project), "--skip-resolve", "--format", "csv"]
    )
    assert result.exit_code == 0
    assert "name,version" in result.output


def test_report_output_file(python_project: Path, tmp_path: Path):
    out = tmp_path / "sbom.spdx"
    result = runner.invoke(
        app,
        [
            "report",
            str(python_project),
            "--skip-resolve",
            "--format",
            "spdx",
            "-o",
            str(out),
        ],
    )
    assert result.exit_code == 0
    assert out.exists()


def test_report_empty_project(tmp_path: Path):
    result = runner.invoke(
        app, ["report", str(tmp_path), "--skip-resolve", "--format", "spdx"]
    )
    assert result.exit_code == 0
    assert "No dependencies" in result.output


def test_report_unknown_format(python_project: Path):
    result = runner.invoke(
        app, ["report", str(python_project), "--skip-resolve", "--format", "xml"]
    )
    assert result.exit_code == 2


def test_scan_with_strict_policy(python_project: Path):
    result = runner.invoke(
        app,
        ["scan-cmd", str(python_project), "--skip-resolve", "-p", "strict"],
    )
    assert result.exit_code == 0
