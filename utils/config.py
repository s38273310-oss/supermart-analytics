"""Central configuration: paths, palette, currency options and reference constants."""
from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DATA_FILE = DATA_DIR / "Supermart Grocery Sales - Retail Analytics Dataset (2).csv"

# Override with:  SUPERMART_DATA_PATH=/path/to/file.csv streamlit run app.py
DATA_PATH_ENV = "SUPERMART_DATA_PATH"

EXPECTED_COLUMNS = [
    "Order ID", "Customer Name", "Category", "Sub Category", "City",
    "Order Date", "Region", "Sales", "Discount", "Profit", "State",
]
NUMERIC_COLUMNS = ["Sales", "Discount", "Profit"]

# The dataset does not state a currency, so nothing is assumed by default.
CURRENCY_OPTIONS = {
    "Not specified (no symbol)": "",
    "₹ (INR)": "₹",
    "$ (USD)": "$",
    "€ (EUR)": "€",
    "£ (GBP)": "£",
}
DEFAULT_CURRENCY_LABEL = "Not specified (no symbol)"

# Discount bands (right-inclusive upper edges; the 10% minimum is included in the first band).
DISCOUNT_BIN_EDGES = [0.0, 0.15, 0.20, 0.25, 0.30, 1.0]
DISCOUNT_BIN_LABELS = ["≤15%", "15–20%", "20–25%", "25–30%", ">30%"]

# --- Design tokens (SapphireIQ-inspired) ---
SAPPHIRE = "#0F52BA"
SAPPHIRE_DARK = "#0B3A85"
SAPPHIRE_LIGHT = "#5B8DEF"
PURPLE = "#6D28D9"
PURPLE_LIGHT = "#A78BFA"
INK = "#0F172A"
MUTED = "#64748B"
GRID = "#E2E8F0"
BG = "#F5F7FB"
POSITIVE = "#0E9F6E"
NEGATIVE = "#E11D48"
AMBER = "#F59E0B"

# Categorical palette for up to 8 series (blue→purple family + two contrast hues).
CATEGORY_COLORS = [
    "#0F52BA", "#6D28D9", "#38BDF8", "#A78BFA",
    "#0E9F6E", "#F59E0B", "#E11D48", "#64748B",
]
YEAR_COLORS = ["#94A3B8", "#5B8DEF", "#6D28D9", "#0F52BA"]

# Approximate city-centre coordinates for the 24 Tamil Nadu cities in the dataset.
# These are NOT in the supplied CSV; they are reference values used only to place
# bubbles on a map and are approximate (centre of the town/district HQ).
CITY_COORDINATES = {
    "Bodi": (10.0104, 77.3510), "Chennai": (13.0827, 80.2707),
    "Coimbatore": (11.0168, 76.9558), "Cumbum": (9.7354, 77.2859),
    "Dharmapuri": (12.1211, 78.1582), "Dindigul": (10.3673, 77.9803),
    "Kanyakumari": (8.0883, 77.5385), "Karur": (10.9601, 78.0766),
    "Krishnagiri": (12.5186, 78.2137), "Madurai": (9.9252, 78.1198),
    "Nagercoil": (8.1833, 77.4119), "Namakkal": (11.2189, 78.1677),
    "Ooty": (11.4102, 76.6950), "Perambalur": (11.2342, 78.8808),
    "Pudukottai": (10.3797, 78.8208), "Ramanadhapuram": (9.3639, 78.8395),
    "Salem": (11.6643, 78.1460), "Tenkasi": (8.9594, 77.3152),
    "Theni": (10.0104, 77.4768), "Tirunelveli": (8.7139, 77.7567),
    "Trichy": (10.7905, 78.7047), "Vellore": (12.9165, 79.1325),
    "Viluppuram": (11.9401, 79.4861), "Virudhunagar": (9.5680, 77.9624),
}

# A group is only called "comparatively low profit" if its margin trails the overall margin by more than this.
DEFAULT_MARGIN_TOLERANCE_PP = 0.5

# A region needs at least this many records before it is compared with others.
MIN_RECORDS_FOR_COMPARISON = 30


def resolve_data_path() -> Path:
    """Return the CSV path to load (env override > default > first CSV in data/)."""
    env = os.environ.get(DATA_PATH_ENV)
    if env:
        return Path(env).expanduser()
    if DEFAULT_DATA_FILE.exists():
        return DEFAULT_DATA_FILE
    candidates = sorted(DATA_DIR.glob("*.csv"))
    return candidates[0] if candidates else DEFAULT_DATA_FILE
