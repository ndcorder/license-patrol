"""Configuration loading and management."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from license_patrol.models import Policy

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

CONFIG_FILENAME = ".license-patrol.toml"

DEFAULT_CONFIG_TEMPLATE = """\
# license-patrol configuration
# See: https://github.com/nicolascorder/license-patrol

[policy]
# Allowed licenses (supports SPDX identifiers and wildcards like BSD-*)
allow = [
    "MIT",
    "Apache-2.0",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "ISC",
    "0BSD",
    "Unlicense",
    "CC0-1.0",
    "PSF-2.0",
]

# Denied licenses
deny = [
    "GPL-3.0-only",
    "GPL-3.0-or-later",
    "AGPL-3.0-only",
    "AGPL-3.0-or-later",
    "SSPL-1.0",
    "EUPL-1.2",
]

# Licenses that need manual review
review = [
    "GPL-2.0-only",
    "GPL-2.0-or-later",
    "LGPL-*",
    "MPL-2.0",
    "EPL-*",
    "CDDL-*",
]

# Manual overrides for packages with missing/incorrect metadata
# [overrides]
# "some-package" = "MIT"
"""

STRICT_POLICY = Policy(
    allow=["MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD"],
    deny=["GPL-*", "AGPL-*", "LGPL-*", "SSPL-*", "EUPL-*"],
    review=["MPL-2.0", "EPL-*", "CDDL-*", "Unlicense", "CC0-1.0"],
)

PERMISSIVE_POLICY = Policy(
    allow=[
        "MIT",
        "Apache-2.0",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "ISC",
        "0BSD",
        "Unlicense",
        "CC0-1.0",
        "PSF-2.0",
        "GPL-2.0-only",
        "GPL-2.0-or-later",
        "GPL-3.0-only",
        "GPL-3.0-or-later",
        "LGPL-*",
        "MPL-2.0",
    ],
    deny=["AGPL-*", "SSPL-*"],
    review=["EUPL-*", "EPL-*", "CDDL-*"],
)

BUILTIN_POLICIES: dict[str, Policy] = {
    "strict": STRICT_POLICY,
    "permissive": PERMISSIVE_POLICY,
}


def load_config(project_dir: Path) -> dict[str, Any]:
    """Load configuration from .license-patrol.toml in the project directory."""
    config_path = project_dir / CONFIG_FILENAME
    if not config_path.exists():
        return {}
    return tomllib.loads(config_path.read_text(encoding="utf-8"))


def load_policy(project_dir: Path, policy_name: str | None = None) -> Policy:
    """Load policy from config file or use a built-in policy."""
    if policy_name and policy_name in BUILTIN_POLICIES:
        policy = BUILTIN_POLICIES[policy_name]
        # Still load overrides from config if they exist
        config = load_config(project_dir)
        overrides = config.get("overrides", {})
        if overrides:
            policy = Policy(
                allow=policy.allow,
                deny=policy.deny,
                review=policy.review,
                overrides=overrides,
            )
        return policy

    config = load_config(project_dir)
    policy_config = config.get("policy", {})
    overrides = config.get("overrides", {})

    return Policy(
        allow=policy_config.get("allow", []),
        deny=policy_config.get("deny", []),
        review=policy_config.get("review", []),
        overrides=overrides,
    )
