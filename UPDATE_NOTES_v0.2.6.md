# Packing List v0.2.6 - fix Build Order description labels

Fixes the `Assembly Risk Included Builds` presentation.

In this InvenTree version, the Build Order field shown in the UI as
"Description" is backed by the model field:

    Build.title

v0.2.5 attempted to read `Build.description`, so the lookup failed and the
export fell back to BO references only.

v0.2.6 now displays:

    <Build title / Description> (<Build reference>)

Example:

    Vaunt RTM15 (BO-0003)

If the Build title is blank, the plugin falls back to the BO reference.

All parent-build grouping and Assembly Risk calculation logic is unchanged.
