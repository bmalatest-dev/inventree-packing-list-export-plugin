# Export Packing List v0.2.0 — selectable Assembly Risk scope

The packing-list exporter now controls which Production BOs are considered by
Assembly Risk.

## Export options

### Assembly Risk Scope

- **Current Build Only** (default)
  - safest project-specific behavior
  - only the BO being exported contributes future demand

- **Selected Production Builds**
  - user selects the related BOs in the export dialog
  - current BO is added automatically

- **All Production Builds**
  - preserves the old company-wide behavior

### Related Production Builds

A dynamic multi-select populated from Production Build Orders. It is only used
when the scope is **Selected Production Builds**.

## Output audit columns

Two columns are added:

- `Assembly Risk Scope`
- `Assembly Risk Included Builds`

This makes the exported risk result auditable later.

## Dependency

Requires Assembly Risk v0.5.5 or newer for scoped calculations.

If an older Assembly Risk version is installed, the exporter catches the
unexpected keyword error and leaves Assembly Risk fields blank rather than
breaking the packing-list export.

## Files

- ADD `src/export_packing_list/scope.py`
- REPLACE `src/export_packing_list/__init__.py`
- APPLY `core_v0.2.0.patch`
- ADD `tests/test_scope.py`
