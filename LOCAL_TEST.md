# Local install / test

Replace these files in GitHub:

- src/export_packing_list/core.py
- src/export_packing_list/__init__.py
- src/export_packing_list/scope.py
- pyproject.toml

Install with:

Package Name:
inventree-export-packing-list

Source URL:
git+https://github.com/bmalatest-dev/inventree-packing-list-export-plugin

Version:
leave blank

Expected package version:
0.2.3

Test setup:

1. Create / use one Parent Build.
2. Assign two child BOs to that same Parent Build.
3. Set both child BOs to Production.
4. Leave a third child Pending if desired.

Export one Production child with:

Assembly Risk - Same Parent Build = ON

Expected:
`Assembly Risk Included Builds` contains the exported BO and the other
Production sibling. The Pending sibling is excluded.

If the parent itself is Production, it is also included.
