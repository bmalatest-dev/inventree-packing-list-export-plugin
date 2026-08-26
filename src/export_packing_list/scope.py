"""Assembly Risk scope helpers for Packing List exports."""

SCOPE_CURRENT = "current"
SCOPE_PROJECT = "project"
SCOPE_ALL = "all"


def determine_scope(*, all_production=False, same_project=False):
    """Resolve Boolean exporter options into one effective scope.

    Priority is intentionally:
      1. All Production Builds
      2. Same Project Code Builds
      3. Current Build Only
    """
    if all_production:
        return SCOPE_ALL

    if same_project:
        return SCOPE_PROJECT

    return SCOPE_CURRENT


def scope_label(scope):
    if scope == SCOPE_ALL:
        return "All Production Builds"

    if scope == SCOPE_PROJECT:
        return "Same Project Code Builds"

    return "Current Build Only"
