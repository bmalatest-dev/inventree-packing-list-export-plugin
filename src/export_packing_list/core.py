import json
import re

from plugin import InvenTreePlugin
from plugin.mixins import DataExportMixin
from plugin.registry import registry
from rest_framework import serializers

from . import PLUGIN_VERSION
from .scope import (
    SCOPE_ALL,
    SCOPE_CURRENT,
    SCOPE_PARENT,
    determine_scope,
    scope_label,
)


class BuildOrderExporterOptionsSerializer(serializers.Serializer):
    """Custom export options for the Build exporter plugin.

    Boolean fields are used because this field type is confirmed to render
    correctly in the current InvenTree export dialog.
    """

    export_extra_headers = serializers.BooleanField(
        default=False,
        label="Extra Data",
        help_text="Include all data from standard allocation export in addition to packing list",
    )

    export_same_parent_builds = serializers.BooleanField(
        default=False,
        label="Assembly Risk - Same Parent Build",
        help_text=(
            "Calculate Assembly Risk using the current Build Order plus all other "
            "Production Build Orders which share the same Parent Build. "
            "If the current Build Order has no Parent Build, only the current "
            "Build Order is used."
        ),
    )

    export_all_production_builds = serializers.BooleanField(
        default=False,
        label="Assembly Risk - All Production Builds",
        help_text=(
            "Calculate Assembly Risk against every Production Build Order. "
            "This overrides the Same Parent Build option."
        ),
    )


class ExportPackingList(InvenTreePlugin, DataExportMixin):
    """ExportPackingList - custom InvenTree plugin."""

    TITLE = "Export Packing List"
    NAME = "ExportPackingList"
    SLUG = "export-packing-list"
    DESCRIPTION = "Plugin designed to add additional exported data for InvenTree BOs"
    VERSION = PLUGIN_VERSION
    MIN_VERSION = "0.15.0"

    AUTHOR = "Per Vices Corporation"
    LICENSE = "MIT"

    ExportOptionsSerializer = BuildOrderExporterOptionsSerializer

    def supports_export(self, model_class: type, user, *args, **kwargs) -> bool:
        from build.models import BuildItem

        return issubclass(model_class, BuildItem)

    def generate_filename(self, model_class, export_format: str) -> str:
        build_name = model_class.__name__
        return f"{build_name}-packinglist.{export_format}"

    def get_export_formats(self):
        return ["csv", "xlsx"]

    def update_headers(self, headers, context, **kwargs):
        """Update headers for the packing list export."""
        export_extra_headers = context.get("export_extra_headers", True)

        if not export_extra_headers:
            headers.clear()

        headers["required_quantity"] = "Required Qty"
        headers["package_part_name"] = "Package Part Name"
        headers["part_name"] = "BOM MPN"
        headers["parameter_value"] = "Value"
        headers["PF"] = "Press Fit"
        headers["stock_location"] = "Location"
        headers["part_category"] = "Category"
        headers["stock_item_quantity"] = "Available Qty"
        headers["unit_price"] = "Unit Price"
        headers["batch_code"] = "PV IPN"
        headers["box"] = "Box"
        headers["stock_item_packaging"] = "Condition/Packaging"
        headers["assembly_risk"] = "Assembly Risk"
        headers["assembly_risk_notes"] = "Assembly Risk Notes"
        headers["assembly_risk_scope"] = "Assembly Risk Scope"
        headers["assembly_risk_builds"] = "Assembly Risk Included Builds"
        headers["assembly_risk_debug"] = "Assembly Risk Debug"
        headers["notes"] = "Notes"
        headers["part_description"] = "Part Description"

        return headers

    def prefetch_queryset(self, queryset):
        queryset = queryset.prefetch_related(
            "build_line__build",
            "build_line__build__parent",
            "build_line__bom_item",
            "stock_item",
            "stock_item__part",
            "stock_item__part__category",
            "stock_item__part__category__parent",
            "stock_item__supplier_part",
            "stock_item__location",
        )

        return queryset

    def export_data(
        self, queryset, serializer_class, headers, context, output, **kwargs
    ):
        self.serializer_class = serializer_class

        self.assembly_risk_scope = determine_scope(
            all_production=context.get("export_all_production_builds", False),
            same_parent=context.get("export_same_parent_builds", False),
        )

        queryset = self.prefetch_queryset(queryset)

        self.build_data = []

        for build_item in queryset:
            self.process_build_row(build_item, **kwargs)

        self.build_data.sort(key=self._get_sort_key)

        return self.build_data

    def get_parameter_value(self, build_item, category):
        part = build_item.stock_item.part

        if not part:
            return "", ""

        part_data = part.report_context()
        parameters = part_data["parameters"]

        value_str = ""
        is_pf = ""

        if category == "Capacitors" and "Capacitance" in parameters:
            value_str = parameters["Capacitance"]
        elif category == "Resistors" and "Resistance" in parameters:
            value_str = parameters["Resistance"]
        elif category == "Inductors" and "Inductance" in parameters:
            value_str = parameters["Inductance"]

        if "Press Fit" in parameters:
            is_pf = parameters["Press Fit"]

        return value_str, is_pf

    def _parse_numeric_value(self, val_str: str) -> float:
        if not val_str:
            return 0.0

        multipliers = {
            "p": 1e-12,
            "n": 1e-9,
            "u": 1e-6,
            "µ": 1e-6,
            "m": 1e-3,
            "k": 1e3,
            "M": 1e6,
            "G": 1e9,
        }

        match = re.search(r"([0-9.]+)\s*([pnumµkMG])?", str(val_str))

        if match:
            number = float(match.group(1))
            unit = match.group(2)
            return float(number * multipliers.get(unit, 1.0))

        return 0.0

    def _get_sort_key(self, row: dict) -> tuple:
        loc = (row.get("stock_location") or "").lower()
        pf = (row.get("PF") or "").lower()
        parent_cat = (row.get("parent_category") or "").lower()
        cat = (row.get("part_category") or "").lower()
        pkg = (row.get("stock_item_packaging") or "").lower()
        part_name = (row.get("part_name") or "").lower()
        parameter_val = row.get("parameter_value") or 0.0

        if pf in ("true", "True"):
            pf = 0
        else:
            pf = 1

        is_passive_component = parent_cat == "passives"

        if is_passive_component:
            parsed_val = self._parse_numeric_value(parameter_val)
            return (loc, pf, 0, cat, pkg, parsed_val, "")

        return (loc, pf, 1, "", "", 0.0, part_name)

    def _production_status_value(self):
        """Return the current InvenTree Production Build status value."""
        try:
            from build.status_codes import BuildStatus

            value = getattr(BuildStatus.PRODUCTION, "value", BuildStatus.PRODUCTION)

            if isinstance(value, (tuple, list)):
                value = value[0]

            return int(value)

        except Exception:
            # Compatibility fallback used by the other local custom plugins.
            return 20

    def _included_build_ids(self, current_build):
        """Return Build IDs for the selected Assembly Risk scope.

        None means all Production BOs.

        For Same Parent Build:
        - current BO is always included;
        - all sibling BOs with the same parent are included if they are Production;
        - the parent BO itself is also included if it is Production.

        Including a Production parent is useful when the parent is a real assembly
        build with its own BOM demand. If the parent is only an organizational
        umbrella and has no component demand, it contributes nothing.

        Existing stock allocations to BOs outside this scope remain unavailable,
        because Assembly Risk handles physical allocations globally.
        """
        scope = getattr(self, "assembly_risk_scope", SCOPE_CURRENT)

        if scope == SCOPE_ALL:
            return None

        current_id = getattr(current_build, "pk", None)

        if not current_id:
            return ()

        current_id = int(current_id)

        if scope != SCOPE_PARENT:
            return (current_id,)

        parent_id = getattr(current_build, "parent_id", None)

        if not parent_id:
            return (current_id,)

        try:
            from build.models import Build

            production_status = self._production_status_value()

            ids = set(
                int(value)
                for value in Build.objects.filter(
                    status=production_status,
                    parent_id=parent_id,
                ).values_list("pk", flat=True)
            )

            # Always include the BO being exported even if its status changes
            # between opening the export dialog and running the export.
            ids.add(current_id)

            # Include the common parent itself only if it is also Production.
            if Build.objects.filter(
                pk=parent_id,
                status=production_status,
            ).exists():
                ids.add(int(parent_id))

            return tuple(sorted(ids))

        except Exception:
            return (current_id,)

    @staticmethod
    def _format_assembly_risk(result):
        """Convert Assembly Risk service output into packing-list columns."""
        if not result:
            return "", "", "", ""

        label = str(result.get("risk") or "").strip()
        message = str(result.get("message") or "").strip()
        severity = str(result.get("severity") or "").strip().upper()

        if label and severity and severity not in ("OK", "NORMAL"):
            label = f"{severity}: {label}"

        scope = result.get("scope") or {}
        included_refs = scope.get("included_build_refs") or []

        debug = result.get("debug") or {}
        debug_text = json.dumps(
            debug,
            default=str,
            sort_keys=True,
            separators=(",", ":"),
        )

        return (
            label,
            message,
            ", ".join(str(ref) for ref in included_refs),
            debug_text,
        )

    def get_assembly_risk(self, build_item):
        """Return Assembly Risk for this BO / StockItem pair."""
        selected_scope = getattr(self, "assembly_risk_scope", SCOPE_CURRENT)

        try:
            risk_plugin = registry.get_plugin("assembly-risk")

            if risk_plugin is None:
                return "", "", scope_label(selected_scope), "", ""

            risk_function = getattr(
                risk_plugin,
                "assembly_risk_for_stock_item",
                None,
            )

            if not callable(risk_function):
                return "", "", scope_label(selected_scope), "", ""

            build_line = getattr(build_item, "build_line", None)
            build = getattr(build_line, "build", None)
            build_id = getattr(build_line, "build_id", None)
            stock_item_id = getattr(build_item, "stock_item_id", None)

            if not build_id or not stock_item_id:
                return "", "", scope_label(selected_scope), "", ""

            included_build_ids = self._included_build_ids(build)

            try:
                result = risk_function(
                    build_id,
                    stock_item_id,
                    included_build_ids=included_build_ids,
                )

            except TypeError as exc:
                if "included_build_ids" in str(exc):
                    return (
                        "ERROR: Assembly Risk API too old",
                        "Parent-scoped packing lists require Assembly Risk v0.5.5 or newer.",
                        scope_label(selected_scope),
                        "",
                        "",
                    )
                raise

            label, message, included_refs, debug_text = self._format_assembly_risk(
                result
            )

            display_scope = scope_label(selected_scope)

            if (
                selected_scope == SCOPE_PARENT
                and build is not None
                and not getattr(build, "parent_id", None)
            ):
                display_scope += " (No Parent Build - Current Build Only)"

            return (
                label,
                message,
                display_scope,
                included_refs,
                debug_text,
            )

        except Exception as exc:
            return (
                "ERROR: Assembly Risk unavailable",
                str(exc),
                scope_label(selected_scope),
                "",
                "",
            )

    def process_build_row(self, build_item, **kwargs) -> list:
        row = self.serializer_class(build_item, exporting=True).data

        row["assembly_risk"] = ""
        row["assembly_risk_notes"] = ""
        row["assembly_risk_scope"] = ""
        row["assembly_risk_builds"] = ""
        row["assembly_risk_debug"] = ""

        try:
            stock_item = build_item.stock_item
            price = stock_item.purchase_price
            category = stock_item.part.category if stock_item and stock_item.part else None
            category_name = category.name if category else ""
            parent_category_name = (
                category.parent.name if category and category.parent else ""
            )

            parameter_value, press_fit_status = self.get_parameter_value(
                build_item,
                category_name,
            )

            bom_part_name = build_item.bom_item.sub_part.name.removesuffix("-PV")

            req_quantity = build_item.build.quantity * build_item.bom_item.quantity

            row["required_quantity"] = req_quantity

            if build_item.stock_item.supplier_part:
                row["package_part_name"] = build_item.stock_item.supplier_part.SKU
            else:
                row["package_part_name"] = bom_part_name

            row["part_name"] = bom_part_name
            row["parameter_value"] = parameter_value
            row["PF"] = press_fit_status
            row["stock_location"] = (
                stock_item.location.name if stock_item and stock_item.location else ""
            )
            row["part_category"] = category_name
            row["parent_category"] = parent_category_name
            row["stock_item_quantity"] = stock_item.quantity
            row["unit_price"] = price
            row["batch_code"] = stock_item.batch
            row["box"] = ""
            row["stock_item_packaging"] = stock_item.packaging or ""

            (
                assembly_risk,
                assembly_risk_notes,
                assembly_risk_scope,
                assembly_risk_builds,
                assembly_risk_debug,
            ) = self.get_assembly_risk(build_item)

            row["assembly_risk"] = assembly_risk
            row["assembly_risk_notes"] = assembly_risk_notes
            row["assembly_risk_scope"] = assembly_risk_scope
            row["assembly_risk_builds"] = assembly_risk_builds
            row["assembly_risk_debug"] = assembly_risk_debug

            if price and hasattr(price, "amount"):
                unit_price = price.amount

                if unit_price > 10:
                    row["notes"] = "EXPENSIVE PART"
                elif (
                    unit_price > 1
                    and category
                    and category.parent
                    and category.parent.name == "Passives"
                ):
                    row["notes"] = "PASSIVE EXPENSIVE PART"
                else:
                    row["notes"] = ""
            else:
                row["notes"] = ""

            row["part_description"] = (
                build_item.build_line.bom_item.sub_part.description
            )

        except (AttributeError, TypeError, ValueError) as exc:
            row["part_name"] = "ERROR - could not pull data"
            row["parameter_value"] = str(exc)
            row["parent_category"] = ""

        self.build_data.append(row)
