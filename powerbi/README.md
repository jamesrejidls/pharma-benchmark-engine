# Power BI data file

> **SIMULATED DATA.** Every company and number is artificially generated. Say so
> on any dashboard you build from it.

`kpi_long_SIMULATED.csv` has one row per company per KPI (90 companies x 12 KPIs
= 1,080 rows). Regenerate it with `python scripts/export_powerbi.py`.

## Dashboard

![Power BI dashboard on simulated data](dashboard.png)

`benchmark_dashboard.pbix` is a one-page dashboard built on this file: slicers for
KPI, size band, therapy area and region; cards for the company count, Q1, median
and Q3; and median charts by region and size band. Peer figures are blank when
fewer than 5 companies match. If Power BI cannot find the CSV on your machine,
change its path under **Transform data > Data source settings**.

## Columns

| Column | Type | Description |
|---|---|---|
| `company_id` | text | Unique ID, `SIM-001` to `SIM-090` |
| `company_name` | text | Placeholder name |
| `size_band` | text | Small, Mid or Large |
| `therapy_area` | text | Main therapy area focus |
| `region` | text | Headquarters region |
| `kpi_key` | text | Stable KPI identifier |
| `kpi_name` | text | KPI label for visuals |
| `kpi_unit` | text | Unit of `value`. Units differ between KPIs, so never add or average across KPIs |
| `kpi_direction` | text | `higher` (higher is better), `lower` (lower is better) or `context` (neither) |
| `value` | decimal | The company's value |
| `data_label` | text | Always `SIMULATED` |

## Getting started

1. Power BI Desktop: **Get data > Text/CSV**, choose the file, **Load**.
2. Add slicers for `size_band`, `therapy_area`, `region` and `kpi_name`
   (set the `kpi_name` slicer to single select).
3. Add these measures. They keep the 5-company confidentiality rule:

```dax
Companies = DISTINCTCOUNT ( kpi_long_SIMULATED[company_id] )

Show =
    HASONEVALUE ( kpi_long_SIMULATED[kpi_key] ) && [Companies] >= 5

Peer median =
    IF ( [Show], MEDIAN ( kpi_long_SIMULATED[value] ) )

Peer Q1 =
    IF ( [Show], PERCENTILE.INC ( kpi_long_SIMULATED[value], 0.25 ) )

Peer Q3 =
    IF ( [Show], PERCENTILE.INC ( kpi_long_SIMULATED[value], 0.75 ) )
```

These measures count every company in the filter. The app also removes the
company being benchmarked from its peers, so its figures can differ slightly.

The rule lives in the measures: a table visual that shows `value` next to
`company_name` still displays individual companies. That is fine for this
simulated file, but a real service would not share company-level rows.
