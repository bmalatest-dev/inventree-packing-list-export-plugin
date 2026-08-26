"""Helpers for selecting the Assembly Risk Build Order demand scope."""

SCOPE_CURRENT = "current"
SCOPE_SELECTED = "selected"
SCOPE_ALL = "all"


def normalize_selected_ids(values):
    """Return sorted unique positive Build IDs from exporter option values."""
    if values in (None, ""):
        return ()

    if isinstance(values, (str, bytes)):
        values = [values]

    ids = set()

    for value in values:
        # DRF fields may provide model-like objects or primitive values.
        value = getattr(value, "pk", value)

        try:
            value = int(value)
        except (TypeError, ValueError):
            continue

        if value > 0:
            ids.add(value)

    return tuple(sorted(ids))


def included_build_ids_for_scope(current_build_id, scope, selected_ids=()):
    """Translate Packing List export options into the Assembly Risk API scope.

    Returns:
        None:
            All Production Build Orders (legacy global behavior).
        tuple[int, ...]:
            Explicit Build Order set.

    The current Build Order is always included for explicit scopes.
    """
    try:
        current_build_id = int(current_build_id)
    except (TypeError, ValueError):
        current_build_id = 0

    scope = str(scope or SCOPE_CURRENT).strip().lower()

    if scope == SCOPE_ALL:
        return None

    ids = set()

    if scope == SCOPE_SELECTED:
        ids.update(normalize_selected_ids(selected_ids))

    if current_build_id > 0:
        ids.add(current_build_id)

    return tuple(sorted(ids))


def scope_label(scope):
    """Return the human-readable exporter scope label."""
    scope = str(scope or SCOPE_CURRENT).strip().lower()

    if scope == SCOPE_ALL:
        return "All Production Builds"

    if scope == SCOPE_SELECTED:
        return "Selected Production Builds"

    return "Current Build Only"
