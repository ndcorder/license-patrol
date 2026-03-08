"""License resolution from package registries."""

from __future__ import annotations

import logging

import httpx

from license_patrol.models import Dependency, Ecosystem

logger = logging.getLogger(__name__)

# Well-known license mappings for common non-SPDX identifiers
LICENSE_NORMALIZATIONS: dict[str, str] = {
    "apache 2.0": "Apache-2.0",
    "apache license 2.0": "Apache-2.0",
    "apache-2": "Apache-2.0",
    "apache software license": "Apache-2.0",
    "bsd": "BSD-3-Clause",
    "bsd license": "BSD-3-Clause",
    "bsd-2": "BSD-2-Clause",
    "bsd-3": "BSD-3-Clause",
    "gpl": "GPL-3.0-only",
    "gpl-2": "GPL-2.0-only",
    "gpl-3": "GPL-3.0-only",
    "gplv2": "GPL-2.0-only",
    "gplv3": "GPL-3.0-only",
    "isc license": "ISC",
    "lgpl": "LGPL-3.0-only",
    "mit": "MIT",
    "mit license": "MIT",
    "mpl-2": "MPL-2.0",
    "mpl 2.0": "MPL-2.0",
    "public domain": "Unlicense",
    "python software foundation license": "PSF-2.0",
    "psf": "PSF-2.0",
    "unlicense": "Unlicense",
    "zlib": "Zlib",
}


def normalize_license(raw: str | None) -> str | None:
    """Normalize a raw license string to an SPDX identifier."""
    if not raw:
        return None
    stripped = raw.strip()
    if not stripped:
        return None
    # Check direct normalization
    lower = stripped.lower()
    if lower in LICENSE_NORMALIZATIONS:
        return LICENSE_NORMALIZATIONS[lower]
    # Return as-is if it looks like a valid SPDX identifier
    return stripped


async def resolve_pypi_license(dep: Dependency, client: httpx.AsyncClient) -> None:
    """Resolve license for a PyPI package."""
    try:
        resp = await client.get(f"https://pypi.org/pypi/{dep.name}/{dep.version}/json")
        if resp.status_code != 200:
            resp = await client.get(f"https://pypi.org/pypi/{dep.name}/json")
        if resp.status_code == 200:
            data = resp.json()
            info = data.get("info", {})
            license_str = info.get("license", "")
            classifiers = info.get("classifiers", [])
            dep.license_id = _extract_license_from_pypi(license_str, classifiers)
    except Exception as e:
        logger.debug("Failed to resolve PyPI license for %s: %s", dep.name, e)


def _extract_license_from_pypi(license_str: str | None, classifiers: list[str]) -> str | None:
    """Extract SPDX license from PyPI metadata."""
    # Try classifiers first (more reliable)
    for classifier in classifiers:
        if classifier.startswith("License :: OSI Approved :: "):
            name = classifier.split(" :: ")[-1]
            normalized = normalize_license(name)
            if normalized:
                return normalized

    # Fall back to license field
    if license_str:
        normalized = normalize_license(license_str)
        if normalized:
            return normalized

    return None


async def resolve_npm_license(dep: Dependency, client: httpx.AsyncClient) -> None:
    """Resolve license for an npm package."""
    try:
        resp = await client.get(f"https://registry.npmjs.org/{dep.name}/{dep.version}")
        if resp.status_code != 200:
            resp = await client.get(f"https://registry.npmjs.org/{dep.name}/latest")
        if resp.status_code == 200:
            data = resp.json()
            license_val = data.get("license")
            if isinstance(license_val, str):
                dep.license_id = normalize_license(license_val)
            elif isinstance(license_val, dict):
                dep.license_id = normalize_license(license_val.get("type"))
    except Exception as e:
        logger.debug("Failed to resolve npm license for %s: %s", dep.name, e)


async def resolve_crates_license(dep: Dependency, client: httpx.AsyncClient) -> None:
    """Resolve license for a crates.io package."""
    try:
        resp = await client.get(f"https://crates.io/api/v1/crates/{dep.name}/{dep.version}")
        if resp.status_code == 200:
            data = resp.json()
            version_data = data.get("version", {})
            license_str = version_data.get("license")
            if license_str:
                dep.license_id = normalize_license(license_str)
    except Exception as e:
        logger.debug("Failed to resolve crates.io license for %s: %s", dep.name, e)


async def resolve_go_license(dep: Dependency, client: httpx.AsyncClient) -> None:
    """Resolve license for a Go module via pkg.go.dev."""
    try:
        module_path = dep.name
        resp = await client.get(
            f"https://api.deps.dev/v3alpha/systems/go/packages/{module_path}/versions/{dep.version}"
        )
        if resp.status_code == 200:
            data = resp.json()
            licenses = data.get("licenses", [])
            if licenses:
                dep.license_id = licenses[0]
    except Exception as e:
        logger.debug("Failed to resolve Go license for %s: %s", dep.name, e)


async def resolve_packagist_license(dep: Dependency, client: httpx.AsyncClient) -> None:
    """Resolve license for a Packagist (PHP) package."""
    try:
        resp = await client.get(f"https://repo.packagist.org/p2/{dep.name}.json")
        if resp.status_code == 200:
            data = resp.json()
            packages = data.get("packages", {}).get(dep.name, [])
            for pkg in packages:
                if (
                    pkg.get("version") == dep.version
                    or pkg.get("version_normalized") == dep.version
                ):
                    licenses = pkg.get("license", [])
                    if licenses:
                        dep.license_id = normalize_license(licenses[0])
                    break
            # Fall back to first entry if version not found
            if not dep.license_id and packages:
                licenses = packages[0].get("license", [])
                if licenses:
                    dep.license_id = normalize_license(licenses[0])
    except Exception as e:
        logger.debug("Failed to resolve Packagist license for %s: %s", dep.name, e)


async def resolve_nuget_license(dep: Dependency, client: httpx.AsyncClient) -> None:
    """Resolve license for a NuGet package."""
    try:
        lower_name = dep.name.lower()
        resp = await client.get(
            f"https://api.nuget.org/v3/registration5-semver1/{lower_name}/{dep.version}.json"
        )
        if resp.status_code == 200:
            data = resp.json()
            catalog_entry = data.get("catalogEntry", {})
            license_expr = catalog_entry.get("licenseExpression")
            if license_expr:
                dep.license_id = normalize_license(license_expr)
    except Exception as e:
        logger.debug("Failed to resolve NuGet license for %s: %s", dep.name, e)


RESOLVERS = {
    Ecosystem.PYTHON: resolve_pypi_license,
    Ecosystem.NPM: resolve_npm_license,
    Ecosystem.RUST: resolve_crates_license,
    Ecosystem.GO: resolve_go_license,
    Ecosystem.PHP: resolve_packagist_license,
    Ecosystem.NUGET: resolve_nuget_license,
}


async def resolve_licenses(dependencies: list[Dependency]) -> list[Dependency]:
    """Resolve licenses for all dependencies that don't already have one."""
    import asyncio

    to_resolve = [d for d in dependencies if not d.license_id]
    if not to_resolve:
        return dependencies

    async with httpx.AsyncClient(timeout=15.0) as client:
        tasks = []
        for dep in to_resolve:
            resolver = RESOLVERS.get(dep.ecosystem)
            if resolver:
                tasks.append(resolver(dep, client))
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    return dependencies
