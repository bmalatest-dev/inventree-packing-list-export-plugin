# Packing List Export v0.2.0 - Assembly Risk Integration

This update keeps the existing Packing List export behavior and adds a thin integration to the active Assembly Risk plugin.

## New packing-list columns

- `Assembly Risk`
- `Assembly Risk Notes`

For each exported `BuildItem`, the exporter asks the active `assembly-risk` plugin:

```python
assembly_risk_for_stock_item(build_id, stock_item_id)
```

The Packing List plugin does **not** reproduce Assembly Risk calculations. The Production Demand Snapshot remains owned by the Assembly Risk plugin.

## Failure behavior

If the Assembly Risk plugin is:
- not installed,
- disabled,
- older than the version exposing `assembly_risk_for_stock_item`, or
- temporarily throws an exception,

the packing list still exports normally. The two Assembly Risk columns are left blank.

## Required Assembly Risk version

Use the updated Assembly Risk plugin version which exposes:

```python
assembly_risk_for_stock_item(build_id, stock_item_id)
```

The Per Vices v0.5.0 Assembly Risk update provides this method.

## Files to replace on GitHub

- `src/export_packing_list/core.py`
- `src/export_packing_list/__init__.py`

No `pyproject.toml` dependency is required because the integration uses InvenTree's active plugin registry rather than importing the Assembly Risk Python package directly.
