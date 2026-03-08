"""Report generation in multiple formats."""

from __future__ import annotations

import csv
import io
import json
import uuid
from datetime import datetime, timezone

from rich.console import Console
from rich.table import Table

from license_patrol.models import PolicyVerdict, ScanResult

VERDICT_COLORS = {
    PolicyVerdict.ALLOW: "green",
    PolicyVerdict.DENY: "red",
    PolicyVerdict.REVIEW: "yellow",
    PolicyVerdict.UNKNOWN: "dim",
}


def render_table(result: ScanResult, console: Console | None = None) -> None:
    """Render scan results as a rich terminal table."""
    if console is None:
        console = Console()

    table = Table(title="License Patrol Scan Results", show_lines=False)
    table.add_column("Package", style="cyan", no_wrap=True)
    table.add_column("Version", style="dim")
    table.add_column("Ecosystem", style="blue")
    table.add_column("License", style="white")
    table.add_column("Verdict", justify="center")

    for dep in sorted(result.dependencies, key=lambda d: (d.verdict != PolicyVerdict.DENY, d.name)):
        color = VERDICT_COLORS.get(dep.verdict, "white")
        table.add_row(
            dep.name,
            dep.version,
            dep.ecosystem.value,
            dep.display_license,
            f"[{color}]{dep.verdict.value.upper()}[/{color}]",
        )

    console.print(table)

    # Summary
    total = len(result.dependencies)
    allowed = len(result.allowed)
    denied = len(result.denied)
    review = len(result.review_needed)
    unknown = len(result.unknown)

    console.print(
        f"\n[bold]Summary:[/bold] {total} dependencies — "
        f"[green]{allowed} allowed[/green], "
        f"[red]{denied} denied[/red], "
        f"[yellow]{review} review[/yellow], "
        f"[dim]{unknown} unknown[/dim]"
    )

    if denied:
        console.print(
            f"\n[bold red]FAIL:[/bold red] {denied} license violation(s) found.", style="red"
        )


def render_json(result: ScanResult) -> str:
    """Render scan results as JSON."""
    data = {
        "dependencies": [
            {
                "name": d.name,
                "version": d.version,
                "ecosystem": d.ecosystem.value,
                "license": d.display_license,
                "verdict": d.verdict.value,
            }
            for d in result.dependencies
        ],
        "summary": {
            "total": len(result.dependencies),
            "allowed": len(result.allowed),
            "denied": len(result.denied),
            "review": len(result.review_needed),
            "unknown": len(result.unknown),
        },
        "errors": result.errors,
    }
    return json.dumps(data, indent=2)


def render_csv(result: ScanResult) -> str:
    """Render scan results as CSV."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["name", "version", "ecosystem", "license", "verdict"])
    for dep in result.dependencies:
        writer.writerow(
            [dep.name, dep.version, dep.ecosystem.value, dep.display_license, dep.verdict.value]
        )
    return output.getvalue()


def render_spdx(result: ScanResult, project_name: str = "project") -> str:
    """Render scan results as SPDX 2.3 tag-value format."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    doc_namespace = f"https://spdx.org/spdxdocs/{project_name}-{uuid.uuid4()}"

    lines = [
        "SPDXVersion: SPDX-2.3",
        "DataLicense: CC0-1.0",
        "SPDXID: SPDXRef-DOCUMENT",
        f"DocumentName: {project_name}",
        f"DocumentNamespace: {doc_namespace}",
        "Creator: Tool: license-patrol",
        f"Created: {now}",
        "",
    ]

    # Document describes the project package
    lines.extend(
        [
            f"PackageName: {project_name}",
            f"SPDXID: SPDXRef-Package-{project_name}",
            "PackageDownloadLocation: NOASSERTION",
            "FilesAnalyzed: false",
            "PackageVerificationCode: d6a770ba38583ed4bb4525bd96e50461655d2758"
            " (excludes: ./exclude.awk)",
            "",
        ]
    )

    for i, dep in enumerate(result.dependencies):
        spdx_id = f"SPDXRef-Package-{i}"
        license_str = dep.license_id or "NOASSERTION"
        lines.extend(
            [
                f"PackageName: {dep.name}",
                f"SPDXID: {spdx_id}",
                f"PackageVersion: {dep.version}",
                "PackageDownloadLocation: NOASSERTION",
                "FilesAnalyzed: false",
                f"PackageLicenseConcluded: {license_str}",
                f"PackageLicenseDeclared: {license_str}",
                "PackageCopyrightText: NOASSERTION",
                "ExternalRef: PACKAGE-MANAGER purl"
                f" pkg:{dep.ecosystem.value}/{dep.name}@{dep.version}",
                "",
            ]
        )

    return "\n".join(lines)


def render_cyclonedx(result: ScanResult, project_name: str = "project") -> str:
    """Render scan results as CycloneDX 1.5 JSON BOM."""
    components = []
    for dep in result.dependencies:
        component: dict = {
            "type": "library",
            "name": dep.name,
            "version": dep.version,
            "purl": f"pkg:{dep.ecosystem.value}/{dep.name}@{dep.version}",
        }
        if dep.license_id:
            component["licenses"] = [{"license": {"id": dep.license_id}}]
        components.append(component)

    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tools": [{"vendor": "license-patrol", "name": "license-patrol", "version": "0.1.0"}],
            "component": {
                "type": "application",
                "name": project_name,
            },
        },
        "components": components,
    }
    return json.dumps(bom, indent=2)
