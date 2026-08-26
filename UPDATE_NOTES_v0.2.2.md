# Packing List v0.2.2 - Project Code Assembly Risk scope

This release removes the ChoiceField / MultipleChoiceField scope UI introduced
in v0.2.1 and replaces it with Boolean export controls, matching the field type
already proven to render correctly in this InvenTree installation.

## Export dialog

Three controls should now appear:

- Extra Data
- Assembly Risk - Same Project Code Builds
- Assembly Risk - All Production Builds

With both Assembly Risk toggles OFF, the default is Current Build Only.

Priority if both toggles are enabled:
1. All Production Builds
2. Same Project Code Builds
3. Current Build Only

## Grouping mechanism

The native InvenTree Build Order `Project Code` field is used as the Assembly
Risk group.

Example:

BO-0133 -> Project Code TATE-2026
BO-0134 -> Project Code TATE-2026
BO-0142 -> Project Code TATE-2026
BO-0200 -> Project Code VAUNT-2027

A packing list exported from BO-0133 with "Same Project Code Builds" enabled
will send BO-0133 / BO-0134 / BO-0142 to Assembly Risk, but not BO-0200.

Only BOs in Production status and with the same Project Code are included.

If the current BO has no Project Code, the plugin safely falls back to Current
Build Only and records that fact in the `Assembly Risk Scope` output column.

## Assembly Risk dependency

Requires Assembly Risk v0.5.5 or newer.

No Assembly Risk code change is required from v0.5.5. The Packing List plugin
uses the existing `included_build_ids=` API.

## Output audit columns

- Assembly Risk Scope
- Assembly Risk Included Builds
