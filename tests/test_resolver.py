"""Tests for license resolution."""

from __future__ import annotations

from license_patrol.resolver import normalize_license


def test_normalize_mit():
    assert normalize_license("MIT") == "MIT"


def test_normalize_mit_license():
    assert normalize_license("MIT License") == "MIT"


def test_normalize_apache():
    assert normalize_license("Apache 2.0") == "Apache-2.0"
    assert normalize_license("Apache License 2.0") == "Apache-2.0"
    assert normalize_license("Apache Software License") == "Apache-2.0"


def test_normalize_bsd():
    assert normalize_license("BSD") == "BSD-3-Clause"
    assert normalize_license("BSD License") == "BSD-3-Clause"


def test_normalize_gpl():
    assert normalize_license("GPLv3") == "GPL-3.0-only"
    assert normalize_license("GPLv2") == "GPL-2.0-only"


def test_normalize_none():
    assert normalize_license(None) is None


def test_normalize_empty():
    assert normalize_license("") is None
    assert normalize_license("  ") is None


def test_normalize_unknown_passthrough():
    assert normalize_license("WTFPL") == "WTFPL"


def test_normalize_psf():
    assert normalize_license("PSF") == "PSF-2.0"
    assert normalize_license("Python Software Foundation License") == "PSF-2.0"


def test_normalize_case_insensitive():
    assert normalize_license("mit") == "MIT"
    assert normalize_license("apache 2.0") == "Apache-2.0"
