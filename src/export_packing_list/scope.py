"""Assembly Risk scope helpers for Packing List exports."""

SCOPE_CURRENT = "current"
SCOPE_PARENT = "parent"
SCOPE_ALL = "all"


def determine_scope(*, all_production=False, same_parent=False):
    """Resolve Boolean exporter options into one effective scope.

    Priority:
      1. All Production Builds
      2. Same Parent Build
      3. Current Build Only
    """
    if all_production:
        return SCOPE_ALL

    if same_parent:
        return SCOPE_PARENT

    return SCOPE_CURRENT


def scope_label(scope):
    if scope == SCOPE_ALL:
        return "All Production Builds"

    if scope == SCOPE_PARENT:
        return "Same Parent Build"

    return "Current Build Only"
