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
    SCOPE_SELECTED,
    included_build_ids_for_scope,
    scope_label,
)


class BuildOrderExporterOptionsSerializer(serializers.Serializer):
    """Custom export options for the Build exporter plugin."""

    export_extra_headers = serializers.BooleanField(
        default=False,
        label="Extra Data",
        help_text="Include all data from standard allocation export in addition to packing list",
    )

    assembly_risk_scope = serializers.ChoiceField(
        default=SCOPE_CURRENT,
        label="Assembly Risk Scope",
        help_text=(
            "Choose which Production Build Orders contribute future demand to "
            "Assembly Risk. The Build Order being exported is always included."
        ),
        choices=(
            (SCOPE_CURRENT, "Current Build Only"),
            (SCOPE_SELECTED, "Selected Production Builds"),
            (SCOPE_ALL, "All Production Builds"),
        ),
    )

    assembly_risk_builds = serializers.MultipleChoiceField(
        required=False,
        allow_empty=True,
        choices=(),
        label="Related Production Builds",
        help_text=(
            "Used when Assembly Risk Scope is 'Selected Production Builds'. "
            "Choose any other Production BOs which should share component demand "
            "with this packing list. The current BO is added automatically."
        ),
    )

    def __init__(self, *args, **kwargs):
        """Populate the related-build selector whenever InvenTree creates the form.

        Putting this logic in the serializer itself avoids relying on an optional
        plugin callback to populate the export form.
        """
        super().__init__(*args, **kwargs)

        choices = []

        try:
            from build.models import Build
            from build.status_codes import BuildStatus

            production_status = getattr(
                BuildStatus.PRODUCTION, "value", BuildStatus.PRODUCTION
            )

            if isinstance(production_status, (tuple, list)):
                production_status = production_status[0]

            builds = (
                Build.objects.filter(status=int(production_status))
                .select_related("part")
                .order_by("reference")
            )

            for build in builds:
                part = getattr(build, "part", None)

                part_name = (
                    getattr(part, "IPN", None)
                    or getattr(part, "name", None)
                    or ""
                )

                label = str(build.reference)

                if part_name:
                    label = f"{label} — {part_name}"

                choices.append((str(build.pk), label))

        except Exception:
            # The export form must remain usable if the Build query cannot be
            # populated for any reason. The selector will simply be empty.
            choices = []

        self.fields["assembly_risk_builds"].choices = choices


class ExportPackingList(InvenTreePlugin, DataExportMixin):
    """ExportPackingList - custom InvenTree plugin."""

    # Plugin metadata
    TITLE = "Export Packing List"
    NAME = "ExportPackingList"
    SLUG = "export-packing-list"
    DESCRIPTION = "Plugin designed to add additional exported data for InvenTree BOs"
    VERSION = PLUGIN_VERSION
    MIN_VERSION = "0.15.0"

    # Additional project information
    AUTHOR = "Per Vices Corporation"
    LICENSE = "MIT"

    ExportOptionsSerializer = BuildOrderExporterOptionsSerializer

    # Only display export option when downloading from 'allocated stock' tab
    def supports_export(self, model_class: type, user, *args, **kwargs) -> bool:
        from build.models import BuildItem

        return issubclass(model_class, BuildItem)

    # Override to generate a custom filename upon exporting
    def generate_filename(self, model_class, export_format: str) -> str:
        build_name = model_class.__name__
        return f"{build_name}-packinglist.{export_format}"

    def get_export_formats(self):
        return ["csv", "xlsx"]

    def update_headers(self, headers, context, **kwargs):
        """Update headers for the packing list export."""
        export_extra_headers = context.get("export_extra_headers", True)

        # Remove data from the headers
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
        """Perform pre-fetch on the provided queryset."""
        queryset = queryset.prefetch_related(
            "build_line__build",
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
        """Export build data from the queryset."""
        self.serializer_class = serializer_class

        # Store the selected Assembly Risk scope once for this export.
        self.assembly_risk_scope = context.get(
            "assembly_risk_scope",
            SCOPE_CURRENT,
        )
        self.assembly_risk_selected_build_ids = context.get(
            "assembly_risk_builds",
            [],
        ) or []

        # Pre-fetch related data to reduce database queries
        queryset = self.prefetch_queryset(queryset)

        self.build_data = []

        # Run through each item in the queryset
        for build_item in queryset:
            self.process_build_row(build_item, **kwargs)

        # Apply multi-condition sorting
        self.build_data.sort(key=self._get_sort_key)

        return self.build_data

    def get_parameter_value(self, build_item, category):
        part = build_item.stock_item.part

        if not part:
            return "", ""

        part_data = part.report_context()
        parameters = part_data["parameters"]

        # Initialize default values
        value_str = ""
        is_pf = ""

        # 1. Handle component values based on Category
        if category == "Capacitors" and "Capacitance" in parameters:
            value_str = parameters["Capacitance"]
        elif category == "Resistors" and "Resistance" in parameters:
            value_str = parameters["Resistance"]
        elif category == "Inductors" and "Inductance" in parameters:
            value_str = parameters["Inductance"]

        # 2. Handle Press Fit parameter
        if "Press Fit" in parameters:
            is_pf = parameters["Press Fit"]

        return value_str, is_pf

    def _parse_numeric_value(self, val_str: str) -> float:
        """Turn component SI strings (e.g. '10k', '100nF') into floats for sorting."""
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
        """Return a comparison tuple based on specified priority sorting rules."""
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

    @staticmethod
    def _format_assembly_risk(result):
        """Convert Assembly Risk service output into packing-list columns."""
        if not result:
            return "", "", "", "", ""

        label = str(result.get("risk") or "").strip()
        message = str(result.get("message") or "").strip()

        severity = str(result.get("severity") or "").strip().upper()

        if label and severity and severity not in ("OK", "NORMAL"):
            label = f"{severity}: {label}"

        scope = result.get("scope") or {}
        included_refs = scope.get("included_build_refs") or []

        if scope.get("mode") == "all_production":
            result_scope = "All Production Builds"
        else:
            result_scope = "Selected Production Builds"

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
            result_scope,
            ", ".join(str(ref) for ref in included_refs),
            debug_text,
        )

    def get_assembly_risk(self, build_item):
        """Return Assembly Risk for this Build Order / StockItem pair.

        Assembly Risk remains the single source of truth. This exporter supplies
        only the set of Build Orders which should contribute future Production
        demand.

        Assembly Risk v0.5.5 or newer is required for an explicit scope.
        """
        try:
            risk_plugin = registry.get_plugin("assembly-risk")

            if risk_plugin is None:
                return "", "", "", "", ""

            risk_function = getattr(
                risk_plugin,
                "assembly_risk_for_stock_item",
                None,
            )

            if not callable(risk_function):
                return "", "", "", "", ""

            build_line = getattr(build_item, "build_line", None)
            build_id = getattr(build_line, "build_id", None)
            stock_item_id = getattr(build_item, "stock_item_id", None)

            if not build_id or not stock_item_id:
                return "", "", "", "", ""

            selected_scope = getattr(
                self,
                "assembly_risk_scope",
                SCOPE_CURRENT,
            )

            included_build_ids = included_build_ids_for_scope(
                build_id,
                selected_scope,
                getattr(
                    self,
                    "assembly_risk_selected_build_ids",
                    (),
                ),
            )

            try:
                result = risk_function(
                    build_id,
                    stock_item_id,
                    included_build_ids=included_build_ids,
                )
            except TypeError as exc:
                # Make an API-version problem visible in the export rather than
                # silently making the risk fields disappear.
                if "included_build_ids" in str(exc):
                    return (
                        "ERROR: Assembly Risk API too old",
                        "Scoped packing-list calculations require Assembly Risk v0.5.5 or newer.",
                        scope_label(selected_scope),
                        "",
                        "",
                    )
                raise

            formatted = list(self._format_assembly_risk(result))

            # Assembly Risk represents both Current Only and Selected Builds as
            # an explicit selected-build scope. Display the actual user choice.
            formatted[2] = scope_label(selected_scope)

            return tuple(formatted)

        except Exception as exc:
            # Assembly Risk must never prevent a packing list from exporting,
            # but expose enough information to diagnose a local test failure.
            return (
                "ERROR: Assembly Risk unavailable",
                str(exc),
                scope_label(
                    getattr(
                        self,
                        "assembly_risk_scope",
                        SCOPE_CURRENT,
                    )
                ),
                "",
                "",
            )

    def process_build_row(self, build_item, **kwargs) -> list:
        """Process a single Build allocation row.

        Arguments:
            build_item: The BuildItem object to process
        """
        # serialize row data for export
        row = self.serializer_class(build_item, exporting=True).data

        # Always initialize plugin-added fields so every exported row is consistent.
        row["assembly_risk"] = ""
        row["assembly_risk_notes"] = ""
        row["assembly_risk_scope"] = ""
        row["assembly_risk_builds"] = ""
        row["assembly_risk_debug"] = ""

        try:
            # pre-processing steps to pull unit price, part category, part params,
            # BOM part name, and Assembly Risk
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

            # There are setup and overages that may be applied to builds, deviating
            # build required quantity from BOM quantity. To get true net required
            # quantity for production, multiply BOM quantity with build quantity.
            req_quantity = build_item.build.quantity * build_item.bom_item.quantity

            row["required_quantity"] = req_quantity

            # In instances where a stock item doesn't have an associated supplier
            # part (i.e. no SKU), fall back to the BOM part name.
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
            row["parent_category"] = parent_category_name  # Used for sorting only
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

            # Preserve the original packing-list "expensive part" note behavior.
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
