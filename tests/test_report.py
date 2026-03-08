"""Tests for report generation."""

from __future__ import annotations

import json

from license_patrol.models import ScanResult
from license_patrol.report import render_csv, render_cyclonedx, render_json, render_spdx


def test_render_json(sample_result: ScanResult):
    output = render_json(sample_result)
    data = json.loads(output)
    assert "dependencies" in data
    assert "summary" in data
    assert data["summary"]["total"] == 4
    assert data["summary"]["denied"] == 1


def test_render_csv(sample_result: ScanResult):
    output = render_csv(sample_result)
    lines = output.strip().split("\n")
    assert lines[0].strip() == "name,version,ecosystem,license,verdict"
    assert len(lines) == 5  # header + 4 deps


def test_render_spdx(sample_result: ScanResult):
    output = render_spdx(sample_result, "test-project")
    assert "SPDXVersion: SPDX-2.3" in output
    assert "DataLicense: CC0-1.0" in output
    assert "DocumentName: test-project" in output
    assert "PackageName: requests" in output
    assert "PackageLicenseConcluded: Apache-2.0" in output
    assert "Creator: Tool: license-patrol" in output


def test_render_cyclonedx(sample_result: ScanResult):
    output = render_cyclonedx(sample_result, "test-project")
    data = json.loads(output)
    assert data["bomFormat"] == "CycloneDX"
    assert data["specVersion"] == "1.5"
    assert len(data["components"]) == 4
    assert data["metadata"]["component"]["name"] == "test-project"


def test_render_spdx_unknown_license(sample_result: ScanResult):
    output = render_spdx(sample_result, "test")
    # Unknown license should use NOASSERTION
    assert "NOASSERTION" in output


def test_render_cyclonedx_no_license_field():
    result = ScanResult()
    output = render_cyclonedx(result, "empty")
    data = json.loads(output)
    assert data["components"] == []
