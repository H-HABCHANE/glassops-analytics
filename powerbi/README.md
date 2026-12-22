# Power BI handoff

The ready-to-open reports are in `outputs`. These optional source templates have not been run in Power BI Desktop.

1. Copy the contents of GlassOps.pq into a blank Power Query query called GlassOps. Create a text parameter called CleanFolder pointing to the local data/clean directory with a trailing slash or backslash.
2. Create a query called ModelData with the expression `= GlassOps(CleanFolder)`. Disable load for this record. Reference it as three new table queries named Deals, Feedback and Exceptions with `= ModelData[Deals]`, `= ModelData[Feedback]` and `= ModelData[Exceptions]`.
3. Link Deals[opportunity_id] on the one side to Feedback[opportunity_id] on the many side, with single-direction filtering from Deals. Keep Exceptions independent. Create one measure at a time from Measures.dax.
4. Use slicers for Deals[region], Deals[product], Deals[market], Deals[customer_type] and Deals[month]. Use currency for the first two measures, percentages for Win Rate and Delivery Share, and one decimal point for NPS.
5. Check values against the Excel dashboard. Globally, booked sales should equal €92,286,000. For Iberia in July–November, 211 responses give NPS −14.7 and 77 of 92 detractor comments mention delivery. Filtering comments by theme must leave total sales unchanged.

The same files can be imported in Excel through Power Query. Refresh the cleaned CSV files first.
