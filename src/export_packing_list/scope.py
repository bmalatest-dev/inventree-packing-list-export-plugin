"""Packing-list Assembly Risk scope helpers."""
from __future__ import annotations

SCOPE_CURRENT = "current"
SCOPE_SELECTED = "selected"
SCOPE_ALL = "all"


def normalize_selected_ids(values):
    """Convert export-option values to a sorted unique tuple of positive IDs."""
    if values in (None, ""):
        return ()

    if isinstance(values, (str, bytes)):
        values = [values]

    result = set()

    for value in values:
        # PrimaryKeyRelatedField may pass model instances; MultipleChoiceField
        # passes strings / integers.
        value = getattr(value, "pk", value)

        try:
            value = int(value)
        except (TypeError, ValueError):
            continue

        if value > 0:
            result.add(value)

    return tuple(sorted(result))


def included_build_ids_for_scope(current_build_id, scope, selected_ids=()):
    """Translate exporter options into the Assembly Risk API argument.

    Returns:
        None: all Production BOs
        tuple[int, ...]: explicit BO set
    """
    try:
        current_build_id = int(current_build_id)
    except (TypeError, ValueError):
        current_build_id = 0

    scope = str(scope or SCOPE_CURRENT).strip().lower()

    if scope == SCOPE_ALL:
        return None

    if scope == SCOPE_SELECTED:
        ids = set(normalize_selected_ids(selected_ids))
        if current_build_id > 0:
            ids.add(current_build_id)
        return tuple(sorted(ids))

    # Safe default: current BO only.
    return (current_build_id,) if current_build_id > 0 else ()


def scope_label(scope):
    scope = str(scope or SCOPE_CURRENT).strip().lower()

    if scope == SCOPE_ALL:
        return "All Production Builds"
    if scope == SCOPE_SELECTED:
        return "Selected Production Builds"
    return "Current Build Only"
