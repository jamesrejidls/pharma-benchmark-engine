"""Shared constants: company attributes, KPI definitions and the data label."""

from dataclasses import dataclass
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "companies_simulated.csv"

DATA_LABEL = "SIMULATED"
DISCLAIMER = (
    "SIMULATED DATA: every company and number here is artificially generated "
    "for demonstration. It does not describe any real organisation."
)

SUBMITTED_DISCLAIMER = (
    "PEER DATA IS SIMULATED: all peer companies and numbers are artificially "
    "generated. Your company's figures are shown as you entered them."
)


def disclaimer_for(company) -> str:
    """The data label to print next to one company's results."""
    return SUBMITTED_DISCLAIMER if company["company_id"] == "SUBMITTED" else DISCLAIMER


# A peer group needs at least this many companies (not counting the company
# being benchmarked), otherwise nothing about it is shown.
MIN_PEERS = 5

SIZE_BANDS = ["Small", "Mid", "Large"]
THERAPY_AREAS = [
    "Oncology",
    "Cardiometabolic",
    "Immunology",
    "Neuroscience",
    "Infectious disease",
    "Rare disease",
]
REGIONS = ["North America", "Europe", "Asia-Pacific", "Latin America"]

# KPI direction:
#   "higher"  - a larger value is better
#   "lower"   - a smaller value is better
#   "context" - no better or worse; depends on strategy and company size
HIGHER, LOWER, CONTEXT = "higher", "lower", "context"


@dataclass(frozen=True)
class Kpi:
    key: str
    name: str
    unit: str
    direction: str
    minimum: float
    maximum: float
    decimals: int
    meaning: str
    why: str

    def format(self, value: float) -> str:
        """Human-readable value with its unit."""
        number = f"{value:,.{self.decimals}f}"
        if self.unit == "%":
            return f"{number}%"
        if self.unit == "USD m":
            return f"${number}m"
        return f"{number} {self.unit}"


KPIS = [
    Kpi("field_force_size", "Field force size", "reps", CONTEXT, 0, 30000, 0,
        "Number of sales representatives who visit doctors and hospitals.",
        "It is usually one of the largest commercial costs, so companies check "
        "whether their team is large or lean compared with similar companies."),
    Kpi("calls_per_rep_per_day", "Calls per rep per day", "calls", HIGHER, 0, 20, 1,
        "Average number of doctor visits or remote calls a rep completes each working day.",
        "It shows how much customer contact each rep delivers."),
    Kpi("revenue_per_rep_usd_m", "Revenue per rep", "USD m", HIGHER, 0, 50, 2,
        "Annual product revenue divided by the number of sales reps.",
        "A simple measure of sales productivity."),
    Kpi("marketing_spend_pct_revenue", "Marketing spend (% of revenue)", "%", CONTEXT, 0, 80, 1,
        "Marketing budget as a share of revenue.",
        "Shows how heavily a company invests in promotion relative to its size."),
    Kpi("digital_share_marketing_pct", "Digital share of marketing spend", "%", HIGHER, 0, 100, 1,
        "Part of the marketing budget spent on digital channels such as web, email and webinars.",
        "Tracks the shift from face-to-face to digital promotion."),
    Kpi("hcp_digital_engagement_rate_pct", "HCP digital engagement rate", "%", HIGHER, 0, 100, 1,
        "Share of targeted healthcare professionals (HCPs) who interact with digital content.",
        "Spending on digital only matters if doctors actually engage with it."),
    Kpi("months_approval_to_launch", "Approval to launch", "months", LOWER, 0, 60, 1,
        "Months between regulatory approval of a medicine and its first commercial sale.",
        "Every month of delay loses revenue under patent protection and delays patient access."),
    Kpi("launch_uptake_vs_forecast_pct", "Launch uptake vs forecast", "%", HIGHER, 0, 300, 0,
        "First-year sales of new launches as a percentage of the forecast (100% = on plan).",
        "Shows how good a company is at planning and executing launches."),
    Kpi("medical_affairs_headcount", "Medical affairs headcount", "FTE", CONTEXT, 0, 10000, 0,
        "Full-time staff in medical affairs, including medical science liaisons.",
        "Medical affairs shares scientific evidence with doctors; companies compare "
        "whether it is resourced in line with peers."),
    Kpi("ai_adoption_score", "AI adoption score", "points", HIGHER, 0, 100, 0,
        "A 0-100 index of how widely AI is used across commercial, medical and operations work.",
        "Companies want to know whether they are ahead of or behind peers in using AI."),
    Kpi("rd_spend_pct_revenue", "R&D spend (% of revenue)", "%", CONTEXT, 0, 100, 1,
        "Research and development spending as a share of revenue.",
        "Indicates how much is being reinvested in the future pipeline."),
    Kpi("rep_turnover_pct", "Annual rep turnover", "%", LOWER, 0, 100, 1,
        "Share of sales representatives who leave during a year.",
        "Replacing reps is expensive and breaks relationships with customers."),
]

KPI_KEYS = [k.key for k in KPIS]
KPI_BY_KEY = {k.key: k for k in KPIS}

ATTRIBUTE_COLUMNS = ["company_id", "company_name", "size_band", "therapy_area", "region"]
ALL_COLUMNS = ATTRIBUTE_COLUMNS + KPI_KEYS + ["data_label"]
