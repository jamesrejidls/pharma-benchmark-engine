# Peer Benchmarking Engine

> **SIMULATED DATA.** Every company and number in this project is artificially
> generated for demonstration. It does not describe any real organisation.

Pick a pharma company and a peer group, and see where the company stands on 12
operational KPIs: quartiles, median, percentile rank and gap to the top quartile,
with charts, a plain-English summary, and PowerPoint and Excel scorecards.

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

## Project layout

| Path | Contents |
|---|---|
| `app.py` | Streamlit user interface |
| `benchmark/config.py` | KPI definitions, attribute lists, constants |
| `benchmark/calculations.py` | Benchmark maths and the confidentiality rule |
| `benchmark/summary.py` | Rule-based plain-English summary |
| `benchmark/charts.py` | Distribution charts |
| `benchmark/export_pptx.py`, `export_excel.py` | Scorecard exports |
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

**Limitations.** This is a portfolio project, not a production privacy control.
Comparing two peer groups that differ by one company can reveal information about
it, and with very small groups a quartile can equal one company's actual value.
A real service would add rules against both.

## About the simulated data

Two hidden factors, company scale (revenue) and digital maturity, drive realistic
correlations: larger companies have bigger field forces and medical teams;
digitally mature ones show more digital spend, higher AI adoption and faster
launches. The values are plausible in shape but are not estimates of the industry.
