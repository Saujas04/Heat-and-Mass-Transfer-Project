"""Shared paths, data loading and plot style for the analysis scripts."""
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "run_2026-11-27.csv"
FIG = ROOT / "docs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "hmi"))      # hmt_model_rig.py (plant used for the comparison)
sys.path.insert(0, str(ROOT / "model"))    # rig2.py (design model)

# Key times in the 27 Nov run (seconds since logging started)
T_ON = 333.0          # pump + heaters switched on
T_FLOW073 = 765.0     # flow override 0.73 L/min entered (LOW FLOW alarm cleared, fans 100 % -> 35 %)
W0, W1 = 1009.0, 1854.0   # analysis window: after 1.26 L/min was entered, until the pump stopped
METER_FLOW = 0.2613   # L/min, mean meter reading 700-765 s, before any override

HOT, COLD, AMB, GREY, INK = "#C0392B", "#1F5FA8", "#B87500", "#8A9199", "#1A1A1A"


def load():
    return pd.read_csv(DATA)


def style(plt):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titleweight": "bold", "axes.titlesize": 11, "axes.titlelocation": "left"})
