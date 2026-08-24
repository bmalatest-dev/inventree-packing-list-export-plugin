# Packing List Assembly Risk Debug - v0.2.1

Temporary diagnostic update.

Adds one export column:
- `Assembly Risk Debug`

The value is JSON supplied by Assembly Risk v0.5.1 and contains the stock-location,
allocation, Production-demand and virtual-allocation details used to calculate risk.

After installing both debug versions:
1. Export the same Tate RTM8 RX packing list.
2. Send the resulting CSV back for analysis.
3. The most useful first row is `ADM7150ACPZ-5.0-R7`.
