from export_packing_list.scope import (
    included_build_ids_for_scope,
    normalize_selected_ids,
    scope_label,
)


def test_current_build_only_is_safe_default():
    assert included_build_ids_for_scope(133, "current", []) == (133,)


def test_selected_scope_always_contains_current_build():
    assert included_build_ids_for_scope(133, "selected", [134, 142]) == (
        133,
        134,
        142,
    )


def test_selected_ids_are_deduplicated():
    assert normalize_selected_ids(["142", 134, 142, "bad"]) == (134, 142)


def test_all_scope_uses_legacy_global_api():
    assert included_build_ids_for_scope(133, "all", [134]) is None


def test_scope_labels():
    assert scope_label("current") == "Current Build Only"
    assert scope_label("selected") == "Selected Production Builds"
    assert scope_label("all") == "All Production Builds"
