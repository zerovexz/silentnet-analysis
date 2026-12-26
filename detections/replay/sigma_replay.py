"""Checks a Sigma rule's detection block against a log event.

This is not a general Sigma engine. It implements only the matching that
detections/sigma/*.yml actually use: a single `selection` block of fields,
each field either an exact match or a `|contains` match, where a list of
values means any of them (OR), and `condition: selection` meaning all
fields in that block must match (AND). Anything else raises NotImplementedError,
so a rule this cannot evaluate correctly is never silently reported as
"no match" instead of "cannot check".
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_rule(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _field_matches(raw_field: str, expected: Any, event: dict) -> bool:
    if "|" in raw_field:
        field, modifier = raw_field.split("|", 1)
    else:
        field, modifier = raw_field, None
    if field not in event:
        return False
    actual = event[field]
    values = expected if isinstance(expected, list) else [expected]
    if modifier is None:
        return any(actual == v for v in values)
    if modifier == "contains":
        return any(v in actual for v in values)
    raise NotImplementedError(f"unsupported modifier: {modifier}")


def matches(rule: dict, event: dict) -> bool:
    detection = rule["detection"]
    if detection.get("condition") != "selection":
        raise NotImplementedError(f"unsupported condition: {detection.get('condition')}")
    selection = detection["selection"]
    return all(_field_matches(field, expected, event) for field, expected in selection.items())
