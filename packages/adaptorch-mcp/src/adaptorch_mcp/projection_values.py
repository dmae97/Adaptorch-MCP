"""Primitive projection shared by bounded public response views."""

import math
from collections.abc import Mapping
from typing import Any


def finite_number(value: Any) -> float | None:
    """Return a finite float for non-bool real numbers, rejecting overflow."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    try:
        numeric = float(value)
    except OverflowError:
        return None
    return numeric if math.isfinite(numeric) else None


def project_scalars(value: Mapping[str, Any], keys: frozenset[str]) -> dict[str, Any] | None:
    projected: dict[str, Any] = {}
    for key in keys:
        if key not in value:
            continue
        item = value[key]
        if item is not None:
            if not isinstance(item, str | int | float | bool):
                return None
            if isinstance(item, float) and not math.isfinite(item):
                return None
        projected[key] = item
    return projected


def project_string_list(value: Any) -> list[str] | None:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        return None
    return list(value)
