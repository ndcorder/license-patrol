# license-patrol — Implementation Plan

## Architecture Overview

Plugin-based CLI tool with these layers:
1. **Models** — Data classes for Dependency, Policy, ScanResult
2. **Ecosystem Plugins** — One module per ecosystem, implements detect + discover
3. **Resolver** — Async HTTP license resolution from package registries
4. **Policy Engine** — Evaluates dependencies against allow/deny/review rules with wildcard matching
5. **Reporter** — Output in table, JSON, CSV, SPDX 2.3, CycloneDX 1.5
6. **CLI** — Typer-based commands: scan, report, init, version

## Implementation Order

### Phase 1: Core (must build first)
1. `models.py` — Dependency, Policy, ScanResult, enums
2. `config.py` — TOML config loading, built-in policies, template
3. `policy.py` — Policy evaluation with fnmatch wildcards

### Phase 2: Ecosystems
4. `ecosystems/__init__.py` — EcosystemPlugin protocol
5. `ecosystems/python.py` — requirements.txt, Pipfile.lock, poetry.lock
6. `ecosystems/javascript.py` — package.json, package-lock.json
7. `ecosystems/golang.py` — go.mod, go.sum
8. `ecosystems/rust.py` — Cargo.toml, Cargo.lock
9. `ecosystems/php.py` — composer.json, composer.lock
10. `ecosystems/nuget.py` — .csproj, packages.lock.json

### Phase 3: Resolution & Scanning
11. `resolver.py` — Async license resolution from registries
12. `scanner.py` — Orchestrates detect → discover → resolve → evaluate

### Phase 4: Output
13. `report.py` — Table, JSON, CSV, SPDX, CycloneDX renderers

### Phase 5: CLI
14. `cli.py` — scan, report, init, version commands

### Phase 6: Testing & CI
15. Unit tests for all core modules
16. Integration tests for CLI commands
17. GitHub Actions CI workflow
18. README and release docs

## Key Decisions
- Use `fnmatch` for wildcard pattern matching (BSD-* etc.) — simple, stdlib
- Use `httpx.AsyncClient` for concurrent license resolution
- SPDX output as tag-value (not JSON) for widest compatibility
- CycloneDX as JSON format
- Policy priority: deny > review > allow > unknown
- Config file: `.license-patrol.toml` using tomli/tomllib
