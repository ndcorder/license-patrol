"""CLI interface for license-patrol."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from license_patrol import __version__
from license_patrol.config import CONFIG_FILENAME, DEFAULT_CONFIG_TEMPLATE
from license_patrol.models import Ecosystem, ScanResult
from license_patrol.report import (
    render_csv,
    render_cyclonedx,
    render_json,
    render_spdx,
    render_table,
)
from license_patrol.scanner import scan

app = typer.Typer(
    name="license-patrol",
    help="Scan dependencies across any language for license compliance.",
    no_args_is_help=True,
)
console = Console()

ECOSYSTEM_MAP: dict[str, Ecosystem] = {
    "py": Ecosystem.PYTHON,
    "python": Ecosystem.PYTHON,
    "npm": Ecosystem.NPM,
    "js": Ecosystem.NPM,
    "javascript": Ecosystem.NPM,
    "go": Ecosystem.GO,
    "golang": Ecosystem.GO,
    "rust": Ecosystem.RUST,
    "cargo": Ecosystem.RUST,
    "php": Ecosystem.PHP,
    "composer": Ecosystem.PHP,
    "nuget": Ecosystem.NUGET,
    "csharp": Ecosystem.NUGET,
    "dotnet": Ecosystem.NUGET,
}


def _parse_ecosystems(value: str | None) -> list[Ecosystem] | None:
    """Parse comma-separated ecosystem names into Ecosystem enums."""
    if not value:
        return None
    ecosystems = []
    for name in value.split(","):
        name = name.strip().lower()
        if name in ECOSYSTEM_MAP:
            ecosystems.append(ECOSYSTEM_MAP[name])
        else:
            console.print(f"[yellow]Warning: Unknown ecosystem '{name}', skipping[/yellow]")
    return ecosystems or None


@app.command(name="scan")
def scan_cmd(
    path: str = typer.Argument(".", help="Project directory to scan"),
    ecosystems: str | None = typer.Option(
        None, "--ecosystems", "-e", help="Comma-separated ecosystems: py,npm,go,rust,php,nuget"
    ),
    policy: str | None = typer.Option(
        None, "--policy", "-p", help="Built-in policy name: strict, permissive"
    ),
    format: str = typer.Option(
        "table", "--format", "-f", help="Output format: table, json, csv, spdx, cyclonedx"
    ),
    output: str | None = typer.Option(None, "--output", "-o", help="Output file path"),
    skip_resolve: bool = typer.Option(
        False, "--skip-resolve", help="Skip online license resolution"
    ),
) -> None:
    """Scan dependencies for license compliance."""
    project_dir = str(Path(path).resolve())
    eco_list = _parse_ecosystems(ecosystems)

    with console.status("[bold blue]Scanning dependencies..."):
        result = scan(
            project_dir=project_dir,
            ecosystems=eco_list,
            policy_name=policy,
            skip_resolve=skip_resolve,
        )

    if not result.dependencies:
        console.print("[yellow]No dependencies found.[/yellow]")
        raise typer.Exit(0)

    # Render output
    project_name = Path(project_dir).name
    if format == "table":
        if output:
            rendered = render_json(result)
            Path(output).write_text(rendered, encoding="utf-8")
            console.print(f"[green]Report written to {output} (as JSON)[/green]")
        render_table(result, console)
    elif format in ("json", "csv", "spdx", "cyclonedx"):
        rendered = _render_format(result, format, project_name)
        if output:
            Path(output).write_text(rendered, encoding="utf-8")
            console.print(f"[green]Report written to {output}[/green]")
        else:
            console.print(rendered)
    else:
        console.print(f"[red]Unknown format: {format}[/red]")
        raise typer.Exit(2)

    # Exit code
    if result.has_violations:
        raise typer.Exit(1)


def _render_format(result: ScanResult, format: str, project_name: str) -> str:
    """Render the scan result in the requested format."""
    if format == "json":
        return render_json(result)
    elif format == "csv":
        return render_csv(result)
    elif format == "spdx":
        return render_spdx(result, project_name)
    else:
        return render_cyclonedx(result, project_name)


@app.command()
def report(
    path: str = typer.Argument(".", help="Project directory to scan"),
    format: str = typer.Option(
        "spdx", "--format", "-f", help="Report format: spdx, cyclonedx, json, csv"
    ),
    output: str | None = typer.Option(None, "--output", "-o", help="Output file path"),
    ecosystems: str | None = typer.Option(
        None, "--ecosystems", "-e", help="Comma-separated ecosystems"
    ),
    policy: str | None = typer.Option(None, "--policy", "-p", help="Built-in policy name"),
    skip_resolve: bool = typer.Option(
        False, "--skip-resolve", help="Skip online license resolution"
    ),
) -> None:
    """Generate a compliance report (SPDX, CycloneDX, JSON, CSV)."""
    project_dir = str(Path(path).resolve())
    eco_list = _parse_ecosystems(ecosystems)

    with console.status("[bold blue]Generating report..."):
        result = scan(
            project_dir=project_dir,
            ecosystems=eco_list,
            policy_name=policy,
            skip_resolve=skip_resolve,
        )

    if not result.dependencies:
        console.print("[yellow]No dependencies found.[/yellow]")
        raise typer.Exit(0)

    project_name = Path(project_dir).name
    if format == "spdx":
        rendered = render_spdx(result, project_name)
    elif format == "cyclonedx":
        rendered = render_cyclonedx(result, project_name)
    elif format == "json":
        rendered = render_json(result)
    elif format == "csv":
        rendered = render_csv(result)
    else:
        console.print(f"[red]Unknown format: {format}[/red]")
        raise typer.Exit(2)

    if output:
        Path(output).write_text(rendered, encoding="utf-8")
        console.print(f"[green]Report written to {output}[/green]")
    else:
        console.print(rendered)


@app.command()
def init(
    path: str = typer.Argument(".", help="Directory to create config in"),
) -> None:
    """Generate a .license-patrol.toml configuration template."""
    config_path = Path(path) / CONFIG_FILENAME
    if config_path.exists():
        console.print(f"[yellow]{CONFIG_FILENAME} already exists, skipping.[/yellow]")
        raise typer.Exit(0)
    config_path.write_text(DEFAULT_CONFIG_TEMPLATE, encoding="utf-8")
    console.print(f"[green]Created {CONFIG_FILENAME}[/green]")


@app.command()
def version() -> None:
    """Show the version."""
    console.print(f"license-patrol {__version__}")


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"license-patrol {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    _version: bool = typer.Option(
        False, "--version", "-V", callback=_version_callback, is_eager=True, help="Show version"
    ),
) -> None:
    """license-patrol: Scan dependencies for license compliance."""
