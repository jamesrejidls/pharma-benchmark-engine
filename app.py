"""Streamlit front end.  Run with:  streamlit run app.py"""

import pandas as pd
import streamlit as st

from benchmark import config
from benchmark.calculations import PeerFilter, PeerGroupTooSmall, run_benchmark
from benchmark.charts import distribution_chart
from benchmark.data import load_companies
from benchmark.export_excel import build_excel
from benchmark.export_powerbi import to_long_format
from benchmark.export_pptx import build_pptx
from benchmark.submission import (
    ATTRIBUTE_CHOICES, SubmissionError, csv_template, parse_csv, validate_submission,
)
from benchmark.summary import build_summary

PPTX_MIME = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

st.set_page_config(page_title="Peer benchmarking (simulated)", layout="wide")


@st.cache_data
def get_data() -> pd.DataFrame:
    return load_companies()


def choose_peer_filter() -> PeerFilter:
    st.sidebar.subheader("Peer group")
    st.sidebar.caption("Leave a box empty to include everything.")
    return PeerFilter(
        size_bands=tuple(st.sidebar.multiselect("Size band", config.SIZE_BANDS)),
        therapy_areas=tuple(st.sidebar.multiselect("Therapy area", config.THERAPY_AREAS)),
        regions=tuple(st.sidebar.multiselect("Region", config.REGIONS)),
    )


def accept_submission(check, source) -> None:
    """Validate a submission; keep it for this browser session only."""
    try:
        st.session_state.submission = check(source)
    except SubmissionError as error:
        st.session_state.submission = None
        st.error(
            "Please fix the following:\n" + "\n".join(
                f"- {line}" for line in error.errors
            ).replace("$", "\\$"),
            icon=":material/error:",
        )


def submission_panel() -> dict | None:
    """Form and CSV upload. Returns the accepted company, if any."""
    st.session_state.setdefault("submission", None)
    st.caption("Your figures are used for this session only and are not saved.")
    form_tab, upload_tab = st.tabs(["Fill in the form", "Upload a CSV"])

    with form_tab, st.form("submission_form"):
        raw = {"company_name": st.text_input("Company name")}
        for column, box in zip(ATTRIBUTE_CHOICES, st.columns(3)):
            raw[column] = box.selectbox(
                column.replace("_", " ").capitalize(), ATTRIBUTE_CHOICES[column],
                index=None, placeholder="Choose one",
            )
        boxes = st.columns(3)
        for i, kpi in enumerate(config.KPIS):
            raw[kpi.key] = boxes[i % 3].text_input(
                # Names such as "... (% of revenue)" already show the unit.
                kpi.name if "%" in kpi.name else f"{kpi.name} ({kpi.unit})",
                help=f"{kpi.meaning} Allowed: {kpi.minimum:,g} to {kpi.maximum:,g}.",
            )
        if st.form_submit_button("Benchmark my company", type="primary"):
            accept_submission(validate_submission, raw)

    with upload_tab:
        st.download_button(
            "Download CSV template", csv_template(), "submission_template.csv",
            "text/csv", icon=":material/download:", on_click="ignore",
        )
        st.caption(
            "Replace the example row with your own figures. Size band: "
            f"{', '.join(config.SIZE_BANDS)}. Therapy area: "
            f"{', '.join(config.THERAPY_AREAS)}. Region: {', '.join(config.REGIONS)}."
        )
        upload = st.file_uploader("Completed CSV file", type="csv")
        if st.button("Check and benchmark", disabled=upload is None):
            accept_submission(parse_csv, upload.getvalue())

    return st.session_state.submission


def scorecard_table(benchmark) -> pd.DataFrame:
    return pd.DataFrame([
        {
            "KPI": r.kpi.name,
            "Company": r.kpi.format(r.value),
            "Peer Q1": r.kpi.format(r.q1),
            "Median": r.kpi.format(r.median),
            "Peer Q3": r.kpi.format(r.q3),
            "Percentile": round(r.percentile),
            "Gap to top quartile": "n/a" if r.gap is None else f"{r.gap:,.{r.kpi.decimals}f}",
            "Position": r.position,
        }
        for r in benchmark.results
    ])


def show_benchmark(benchmark) -> None:
    company = benchmark.company
    st.subheader(company["company_name"])
    st.caption(
        f"{company['size_band']} company · {company['therapy_area']} · {company['region']}  \n"
        f"Peer group: {benchmark.peer_filter.describe()} "
        f"({benchmark.n_peers} companies, excluding the company itself)"
    )

    summary = build_summary(benchmark)
    st.info(summary["headline"])
    left, right = st.columns(2)
    with left.container(border=True):
        st.markdown("**:green[Strengths] (top quartile)**")
        for line in summary["strengths"] or ["No performance KPI is in the top quartile."]:
            st.markdown(f"- {line.replace('$', chr(92) + '$')}")
    with right.container(border=True):
        st.markdown("**:red[Gaps] (bottom quartile)**")
        for line in summary["gaps"] or ["No performance KPI is in the bottom quartile."]:
            st.markdown(f"- {line.replace('$', chr(92) + '$')}")

    with st.container(horizontal=True):
        file_stem = f"benchmark_{company['company_id']}_SIMULATED"
        st.download_button(
            "PowerPoint scorecard", data=lambda: build_pptx(benchmark),
            file_name=f"{file_stem}.pptx", mime=PPTX_MIME,
            icon=":material/slideshow:", on_click="ignore",
        )
        st.download_button(
            "Excel scorecard", data=lambda: build_excel(benchmark),
            file_name=f"{file_stem}.xlsx", mime=XLSX_MIME,
            icon=":material/table_view:", on_click="ignore",
        )

    table_tab, chart_tab, guide_tab = st.tabs(["Scorecard", "Charts", "KPI guide"])
    with table_tab:
        st.dataframe(scorecard_table(benchmark), hide_index=True, height="content")
        st.caption(
            "Percentile is the share of peers the company beats (for 'lower is better' "
            "KPIs, a low value scores high). For context KPIs it is the share of peers "
            "with a smaller value."
        )
    with chart_tab:
        st.caption(
            "Orange line: the company. Dashed lines: peer Q1, median and Q3. "
            "Shaded area: smoothed peer distribution (the middle half only for groups "
            "under 10). Individual peers are never shown."
        )
        columns = st.columns(2)
        for i, r in enumerate(benchmark.results):
            with columns[i % 2].container(border=True):
                better = {"higher": "higher is better", "lower": "lower is better"}.get(
                    r.kpi.direction, "context only"
                )
                st.markdown(f"**{r.kpi.name}** · {better}")
                st.caption(
                    f"{r.kpi.format(r.value)} · {r.position} · percentile {r.percentile:.0f}"
                    .replace("$", "\\$")
                )
                st.altair_chart(distribution_chart(r, benchmark.peers[r.kpi.key]))
    with guide_tab:
        for kpi in config.KPIS:
            st.markdown(f"**{kpi.name}** ({kpi.unit})  \n{kpi.meaning} {kpi.why}")


st.title("Pharma peer benchmarking")
st.warning(config.DISCLAIMER, icon=":material/science:")

data = get_data()

source = st.sidebar.segmented_control(
    "Company to benchmark", ["From dataset", "Submit my own"],
    default="From dataset", required=True,
)
if source == "From dataset":
    names = dict(zip(data["company_id"], data["company_name"]))
    company_id = st.sidebar.selectbox("Company", list(names), format_func=names.get)
    company = data.loc[data["company_id"] == company_id].iloc[0].to_dict()

peer_filter = choose_peer_filter()

st.sidebar.download_button(
    "Power BI data (CSV)",
    data=lambda: to_long_format(data).to_csv(index=False).encode("utf-8-sig"),
    file_name="kpi_long_SIMULATED.csv", mime="text/csv",
    icon=":material/download:", on_click="ignore",
)

if source == "Submit my own":
    company = submission_panel()

if company is None:
    st.info("Submit your figures above to see how you compare.")
else:
    try:
        result = run_benchmark(data, company, peer_filter)
    except PeerGroupTooSmall as error:
        st.error(str(error), icon=":material/lock:")
    else:
        show_benchmark(result)
