# Packing List v0.2.1 replacement files

These files are full replacements based on the current `src/` package layout.

Replace / add:

- `src/export_packing_list/core.py`
- `src/export_packing_list/__init__.py`
- `src/export_packing_list/scope.py`
- `pyproject.toml`

Important changes:

- Version: 0.2.1
- Author: Per Vices Corporation
- Export form fields:
  - Assembly Risk Scope
  - Related Production Builds
- Scope choices:
  - Current Build Only
  - Selected Production Builds
  - All Production Builds
- Related builds are populated directly in the serializer `__init__`.
- The current BO is automatically included in explicit scopes.
- Two CSV audit columns are added:
  - Assembly Risk Scope
  - Assembly Risk Included Builds
- Requires Assembly Risk v0.5.5+ for scoped calls.

After committing to GitHub, uninstall / reinstall the plugin on the local
InvenTree instance and verify:

    docker exec inventree-test sh -lc \
      'python -m pip show inventree-export-packing-list'

Expected version: 0.2.1

Then verify installed source:

    docker exec inventree-test sh -lc \
      'grep -nE "AUTHOR|assembly_risk_scope|assembly_risk_builds" \
      /usr/local/lib/python3.14/site-packages/export_packing_list/core.py'

The Export Packing List dialog should show the new fields before you generate
the file.
