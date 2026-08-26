# Update / local test

Replace in GitHub:

- src/export_packing_list/core.py
- src/export_packing_list/__init__.py
- src/export_packing_list/scope.py
- pyproject.toml

Then commit and reinstall locally using:

Package Name:
inventree-export-packing-list

Source URL:
git+https://github.com/bmalatest-dev/inventree-packing-list-export-plugin

Version:
leave blank

After reinstall / container restart verify:

docker exec inventree-test sh -lc \
'python -m pip show inventree-export-packing-list'

Expected:
Version: 0.2.2

Then open a Build Order -> Allocated Stock -> Export Packing List.

Expected controls:
- Extra Data
- Assembly Risk - Same Project Code Builds
- Assembly Risk - All Production Builds

Test:
1. Both OFF -> Current Build Only.
2. Set the current BO and a second Production BO to the same Project Code.
3. Enable Same Project Code Builds -> both BO references should appear in
   Assembly Risk Included Builds.
4. Enable All Production Builds -> all eligible Production BOs contribute demand.
