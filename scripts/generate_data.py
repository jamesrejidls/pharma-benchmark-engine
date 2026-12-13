"""Generate the SIMULATED company dataset.

Two hidden factors drive the correlations between KPIs:
  * scale    - annual revenue (drives head counts and productivity)
  * maturity - digital/operational maturity (drives digital share, engagement,
               AI adoption and launch speed)

A fixed random seed makes the output reproducible.

Run from the project folder:  python scripts/generate_data.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from benchmark import config  # noqa: E402

SEED = 42
N_COMPANIES = 90

SIZE_PROBS = [0.34, 0.39, 0.27]  # Small, Mid, Large
REVENUE_MEDIAN_USD_M = {"Small": 400, "Mid": 2500, "Large": 18000}
THERAPY_PROBS = [0.24, 0.20, 0.17, 0.14, 0.13, 0.12]
REGION_PROBS = [0.38, 0.30, 0.22, 0.10]

# Therapy-area multipliers: (field force, medical affairs, R&D intensity)
THERAPY_EFFECT = {
    "Oncology": (0.80, 1.35, 1.20),
    "Cardiometabolic": (1.40, 0.90, 0.85),
    "Immunology": (1.00, 1.10, 1.05),
    "Neuroscience": (1.05, 1.00, 1.10),
    "Infectious disease": (0.90, 0.85, 0.90),
    "Rare disease": (0.45, 1.25, 1.30),
}


def generate(n: int = N_COMPANIES, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    size = rng.choice(config.SIZE_BANDS, n, p=SIZE_PROBS)
    therapy = rng.choice(config.THERAPY_AREAS, n, p=THERAPY_PROBS)
    region = rng.choice(config.REGIONS, n, p=REGION_PROBS)

    revenue = np.array([REVENUE_MEDIAN_USD_M[s] for s in size]) * rng.lognormal(0, 0.45, n)
    scale = np.log(revenue / 2500)  # about -2 (small) to +2 (large)
    maturity = rng.normal(0, 1, n) + 0.25 * scale + 0.3 * (region == "North America")
    maturity = (maturity - maturity.mean()) / maturity.std()

    ff_mult = np.array([THERAPY_EFFECT[t][0] for t in therapy])
    ma_mult = np.array([THERAPY_EFFECT[t][1] for t in therapy])
    rd_mult = np.array([THERAPY_EFFECT[t][2] for t in therapy])

    def noise(sd: float) -> np.ndarray:
        return rng.normal(0, sd, n)

    field_force = 0.9 * revenue**0.82 * ff_mult * rng.lognormal(0, 0.25, n)
    field_force = np.clip(field_force, 25, None)

    digital_share = np.clip(34 + 9 * maturity + noise(6), 8, 75)
    engagement = np.clip(24 + 0.35 * (digital_share - 34) + 3 * maturity + noise(4), 5, 65)
    ai_score = 100 / (1 + np.exp(-(-0.25 + 0.75 * maturity + 0.2 * scale + noise(0.45))))
    months = np.clip(
        np.exp(np.log(7.5) - 0.18 * maturity - 0.10 * scale + noise(0.25))
        + 1.2 * (region == "Latin America"),
        1.5, 30,
    )
    uptake = np.clip(98 - 2.2 * (months - 7.5) + 5 * maturity + noise(11), 45, 160)

    data = pd.DataFrame({
        "company_id": [f"SIM-{i:03d}" for i in range(1, n + 1)],
        "company_name": [f"Simulated Pharma {i:03d}" for i in range(1, n + 1)],
        "size_band": size,
        "therapy_area": therapy,
        "region": region,
        "field_force_size": field_force.round().astype(int),
        "calls_per_rep_per_day": np.clip(6.2 + 0.25 * maturity + noise(0.9), 3, 10).round(1),
        "revenue_per_rep_usd_m": np.clip(
            revenue / field_force * rng.lognormal(0, 0.12, n), 0.2, 12
        ).round(2),
        "marketing_spend_pct_revenue": np.clip(17 - 2.2 * scale + noise(2.5), 6, 35).round(1),
        "digital_share_marketing_pct": digital_share.round(1),
        "hcp_digital_engagement_rate_pct": engagement.round(1),
        "months_approval_to_launch": months.round(1),
        "launch_uptake_vs_forecast_pct": uptake.round().astype(int),
        "medical_affairs_headcount": np.clip(
            0.16 * revenue**0.80 * ma_mult * rng.lognormal(0, 0.22, n), 6, None
        ).round().astype(int),
        "ai_adoption_score": ai_score.round().astype(int),
        "rd_spend_pct_revenue": np.clip(
            (19 - 0.8 * scale) * rd_mult + noise(3), 6, 45
        ).round(1),
        "rep_turnover_pct": np.clip(14 - 1.6 * maturity - 0.5 * scale + noise(2.8), 4, 32).round(1),
        "data_label": config.DATA_LABEL,
    })
    return data[config.ALL_COLUMNS]


if __name__ == "__main__":
    config.DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    frame = generate()
    frame.to_csv(config.DATA_PATH, index=False)
    print(f"Wrote {len(frame)} SIMULATED companies to {config.DATA_PATH}")
