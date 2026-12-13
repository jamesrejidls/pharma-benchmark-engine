# Peer Benchmarking Engine

> **SIMULATED DATA.** Every company and number in this project is artificially
> generated for demonstration. It does not describe any real organisation.

Pick a pharma company and a peer group, and see where the company stands on 12
operational KPIs: quartiles, median, percentile rank and gap to the top quartile,
with charts, a plain-English summary, and PowerPoint and Excel scorecards.
A company can also submit its own figures, by form or CSV upload.

## Power BI dashboard

![Power BI dashboard on simulated data](powerbi/dashboard.png)

Details in [powerbi/README.md](powerbi/README.md).

## Setup (Windows, PowerShell)

Needs Python 3.10 or newer. Run from the project folder:

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python -m pip install -r requirements.txt
```

```powershell
.\.venv\Scripts\python -m streamlit run app.py
```

The app opens at http://localhost:8501. On macOS or Linux use
`.venv/bin/python` in place of `.\.venv\Scripts\python`.

Run the tests:

```powershell
.\.venv\Scripts\python -m pytest
```

Regenerate the dataset (fixed random seed, so the output is reproducible):

```powershell
.\.venv\Scripts\python scripts\generate_data.py
```

## Using the app

- **From dataset:** choose a simulated company and filter the peer group in the sidebar.
- **Submit my own:** fill in the form, or download the CSV template, replace the
  example row and upload it. Missing, non-numeric and out-of-range values are all
  reported together. Submissions stay in the browser session and are never saved.
- **Exports:** PowerPoint (4 slides) and Excel. The Excel file has a Summary sheet
  and a Scorecard driven by live formulas (`QUARTILE`, `MEDIAN`, `COUNTIF`); edit a
  yellow cell to see what would change. The written summary does not update.
- **Power BI:** see [powerbi/README.md](powerbi/README.md).

## Project layout

| Path | Contents |
|---|---|
| `app.py` | Streamlit user interface |
| `benchmark/config.py` | KPI definitions, attribute lists, constants |
| `benchmark/calculations.py` | Benchmark maths and the confidentiality rule |
| `benchmark/summary.py` | Rule-based plain-English summary |
| `benchmark/charts.py` | Distribution charts |
| `benchmark/export_pptx.py`, `export_excel.py` | Scorecard exports |
| `benchmark/submission.py` | Validation of submitted figures |
| `benchmark/export_powerbi.py`, `scripts/export_powerbi.py` | Power BI export |
| `powerbi/` | Power BI data file and column notes |
| `scripts/generate_data.py` | Simulated data generator |
| `data/companies_simulated.csv` | 90 simulated companies |
| `tests/` | pytest suite |

## How the numbers are calculated

- **Peer group:** filter by size band, therapy area and region. The company being
  benchmarked is never counted as its own peer.
- **Quartiles:** linear interpolation, the same as Excel's `QUARTILE.INC`.
- **Percentile:** share of peers the company beats, ties counting half. For "lower
  is better" KPIs a low value scores high.
- **Gap to top quartile:** the improvement needed to reach Q3 (or Q1 when lower is
  better); 0 if already there.
- **Context KPIs** (field force size, medical affairs headcount, marketing and R&D
  spend) have no better or worse direction, so they get no gap and are not listed
  as strengths or gaps.

## Confidentiality

- A peer group with fewer than 5 other companies is not shown at all. The rule is
  enforced in the calculation layer, so the app and exports cannot bypass it.
- Charts never plot individual peers, the minimum or the maximum. Groups under 10
  show only the quartiles, with no distribution curve.

- The Excel formulas need peer values inside the workbook. They have no names or
  IDs and each column is sorted separately.

**Limitations.** This is a portfolio project, not a production privacy control.
Comparing two peer groups that differ by one company can reveal information about
it, and with very small groups a quartile can equal one company's actual value.
The Excel workbook and the Power BI file contain company-level values, which is
acceptable only because the data is simulated. A real service would add rules
against all of these.

## About the simulated data

Two hidden factors, company scale (revenue) and digital maturity, drive realistic
correlations: larger companies have bigger field forces and medical teams;
digitally mature ones show more digital spend, higher AI adoption and faster
launches. The values are plausible in shape but are not estimates of the industry.

## KPI guide

### Field force size

*Unit: reps. Context only (no better or worse).*

**What it means:** Number of sales representatives who visit doctors and hospitals.

**Why companies benchmark it:** It is usually one of the largest commercial costs, so companies check whether their team is large or lean compared with similar companies.

### Calls per rep per day

*Unit: calls. Higher is better.*

**What it means:** Average number of doctor visits or remote calls a rep completes each working day.

**Why companies benchmark it:** It shows how much customer contact each rep delivers.

### Revenue per rep

*Unit: USD m. Higher is better.*

**What it means:** Annual product revenue divided by the number of sales reps.

**Why companies benchmark it:** A simple measure of sales productivity.

### Marketing spend (% of revenue)

*Unit: %. Context only (no better or worse).*

**What it means:** Marketing budget as a share of revenue.

**Why companies benchmark it:** Shows how heavily a company invests in promotion relative to its size.

### Digital share of marketing spend

*Unit: %. Higher is better.*

**What it means:** Part of the marketing budget spent on digital channels such as web, email and webinars.

**Why companies benchmark it:** Tracks the shift from face-to-face to digital promotion.

### HCP digital engagement rate

*Unit: %. Higher is better.*

**What it means:** Share of targeted healthcare professionals (HCPs) who interact with digital content.

**Why companies benchmark it:** Spending on digital only matters if doctors actually engage with it.

### Approval to launch

*Unit: months. Lower is better.*

**What it means:** Months between regulatory approval of a medicine and its first commercial sale.

**Why companies benchmark it:** Every month of delay loses revenue under patent protection and delays patient access.

### Launch uptake vs forecast

*Unit: %. Higher is better.*

**What it means:** First-year sales of new launches as a percentage of the forecast (100% = on plan).

**Why companies benchmark it:** Shows how good a company is at planning and executing launches.

### Medical affairs headcount

*Unit: FTE. Context only (no better or worse).*

**What it means:** Full-time staff in medical affairs, including medical science liaisons.

**Why companies benchmark it:** Medical affairs shares scientific evidence with doctors; companies compare whether it is resourced in line with peers.

### AI adoption score

*Unit: points. Higher is better.*

**What it means:** A 0-100 index of how widely AI is used across commercial, medical and operations work.

**Why companies benchmark it:** Companies want to know whether they are ahead of or behind peers in using AI.

### R&D spend (% of revenue)

*Unit: %. Context only (no better or worse).*

**What it means:** Research and development spending as a share of revenue.

**Why companies benchmark it:** Indicates how much is being reinvested in the future pipeline.

### Annual rep turnover

*Unit: %. Lower is better.*

**What it means:** Share of sales representatives who leave during a year.

**Why companies benchmark it:** Replacing reps is expensive and breaks relationships with customers.
