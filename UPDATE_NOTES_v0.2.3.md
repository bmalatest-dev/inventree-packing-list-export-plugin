# Packing List v0.2.3 - Parent Build Assembly Risk scope

## Change

Replaces the v0.2.2 Project Code grouping with native Build Order parent/child
grouping.

The export dialog now has:

- Extra Data
- Assembly Risk - Same Parent Build
- Assembly Risk - All Production Builds

With both Assembly Risk toggles off, the calculation is Current Build Only.

## Same Parent Build behavior

For a Build Order which has a Parent Build:

- include the current BO;
- include all sibling BOs under the same parent whose status is Production;
- include the common parent itself if the parent is also Production.

If the current Build Order has no parent, the plugin safely falls back to
Current Build Only.

Assembly Risk v0.5.5 does not require any changes. The Packing List continues
to pass the selected BO IDs through `included_build_ids=`.

## Example

BO-0003 (parent)
├── BO-0001 Production
├── BO-0002 Production
└── BO-0004 Pending

Exporting BO-0001 with Same Parent Build enabled includes:

- BO-0001
- BO-0002
- BO-0003 only if BO-0003 itself is Production

BO-0004 is excluded because it is not Production.
