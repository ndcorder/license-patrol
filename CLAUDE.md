# license-patrol — Project Conventions

## Code Style
- Python 3.10+ (use `from __future__ import annotations` in all modules)
- Type hints on all public functions
- Ruff for linting and formatting (line-length 100)
- No docstrings on private helpers unless complex

## Commit Format
- `feat:` new features
- `fix:` bug fixes
- `test:` test additions/changes
- `docs:` documentation
- `refactor:` code changes that don't fix bugs or add features
- `chore:` maintenance tasks

## Testing
- pytest with pytest-cov
- Tests in `tests/` mirroring `src/license_patrol/` structure
- Test functions: `test_<what>_<condition>_<expected>`
- Use fixtures for shared setup
- Target >80% coverage on core modules

## Architecture
- Plugin-based ecosystem support via Protocol classes
- Each ecosystem in its own module under `ecosystems/`
- Policy engine separate from scanning logic
- CLI is a thin layer over core library functions
