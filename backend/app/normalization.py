"""Small, named normalization helpers used at API and seed boundaries."""

from __future__ import annotations

import re

_NON_ALPHANUMERIC = re.compile(r"[^A-Z0-9]")


def normalize_registration(value: str) -> str:
    """Uppercase a registration and strip separators so lookups tolerate spaces."""

    return _NON_ALPHANUMERIC.sub("", value.upper())
