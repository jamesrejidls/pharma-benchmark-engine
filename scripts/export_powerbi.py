"""Write the Power BI file.  Run:  python scripts/export_powerbi.py"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from benchmark.data import load_companies  # noqa: E402
from benchmark.export_powerbi import to_long_format  # noqa: E402

OUTPUT = ROOT / "powerbi" / "kpi_long_SIMULATED.csv"

if __name__ == "__main__":
    OUTPUT.parent.mkdir(exist_ok=True)
    frame = to_long_format(load_companies())
    frame.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    print(f"Wrote {len(frame)} rows of SIMULATED data to {OUTPUT}")
