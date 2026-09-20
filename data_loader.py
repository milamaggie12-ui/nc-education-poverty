"""
Shared data loading, cleaning, and merging module.
All pages import from here — never duplicate this logic in page files.
"""

import json
import os
import urllib.request
import pandas as pd
import numpy as np
import statsmodels.api as sm
import streamlit as st

def ensure_data_files():
    """
    Auto-download myFutureNC data files on first boot if not present.
    Runs silently — no user-facing messages.
    Called at the start of load_merged() and load_trends().
    """
    files = {
        "data/myfuturenc_2026.xlsx": (
            "https://dashboard.myfuturenc.org/wp-content/uploads/"
            "2026/07/2026_MFNC_Attainment_Profile_Data_Summary.xlsx"
        ),
        "data/myfuturenc_trends.xlsx": (
            "https://dashboard.myfuturenc.org/wp-content/uploads/"
            "2026/07/2026_MFNC_Attainment_Trends_Workbook.xlsx"
        ),
    }
    os.makedirs("data", exist_ok=True)
    for local_path, url in files.items():
        if not os.path.exists(local_path):
            urllib.request.urlretrieve(url, local_path)


# ── File paths ─────────────────────────────────────────────────────────────
POVERTY_CACHE = "data/nc_poverty_trends.csv"
EDU_FILE      = "data/myfuturenc_2026.xlsx"
TRENDS_FILE   = "data/myfuturenc_trends.xlsx"
GEOJSON_FILE  = "data/counties.geojson"


@st.cache_data
def load_geojson():
    with open(GEOJSON_FILE) as f:
        return json.load(f)

# ── Color palette (matches nc-poverty-dashboard for visual consistency) ────
COLORS = {
    "navy":     "#1a2e4a",
    "red":      "#C0392B",
    "orange":   "#E67E22",
    "teal":     "#1A7A8A",
    "blue":     "#85B7EB",
    "white":    "#FFFFFF",
    "offwhite": "#F4F6F8",
    "gray":     "#555555",
}

CUMBERLAND_COLOR = "#E24B4A"
OTHER_COLOR      = "#85B7EB"
BEAT_COLOR       = "#2980b9"
UNDER_COLOR      = "#C0392B"

# ── Metric display config ──────────────────────────────────────────────────
METRIC_OPTIONS = {
    "Graduation Rate":           "grad_rate",
    "Math Proficiency":          "math_prof",
    "Reading Proficiency":       "read_prof",
    "Chronic Absenteeism":       "absenteeism",
    "FAFSA Completion":          "fafsa_rate",
    "Postsecondary Enrollment":  "postsec_enroll",
    "AP/IB/CIE Participation":   "ap_participation",
}

METRIC_LABELS = {v: k for k, v in METRIC_OPTIONS.items()}

# Metrics where lower = better (for color scale inversion)
LOWER_IS_BETTER = {"absenteeism"}

# Mapping from actual Excel column names → standard app column names
_RENAME_MAP = {
    "NAME":             "county",
    "hsgrad_rate":      "grad_rate",
    "math_rate":        "math_prof",
    "read_rate":        "read_prof",
    "absenteeism_rate": "absenteeism",
    "p_enroll_all":     "postsec_enroll",
    "fafsa_rate":       "fafsa_rate",
    "ap_plus_rate":     "ap_participation",
    "pzone":            "region",
}


@st.cache_data
def load_merged():
    """
    Load, clean, and merge myFutureNC education data with Census SAIPE
    poverty data. Returns (df, ols_model, latest_year).

    df has one row per NC county with education + poverty metrics, OLS
    residuals, and FIPS codes.
    """
    ensure_data_files()
    if not _check_file(EDU_FILE) or not _check_file(POVERTY_CACHE):
        return None, None, None

    # ── Step 1: Load myFutureNC County sheet ─────────────────────────────
    # Row 5 (0-indexed) is the machine-readable column code header.
    # Row 6 is the NC state-level summary row — we drop it.
    edu_raw = pd.read_excel(EDU_FILE, sheet_name="County", header=5)

    # Drop state-level summary row
    edu_raw = edu_raw[edu_raw["GEOTYPE"] != "State"].copy()

    # ── Step 2: Rename columns ────────────────────────────────────────────
    edu = edu_raw.rename(columns=_RENAME_MAP)

    # Keep only standard columns that survived renaming
    keep = [c for c in _RENAME_MAP.values() if c in edu.columns]
    missing = [v for v in _RENAME_MAP.values() if v not in edu.columns]
    if missing:
        print(f"WARNING: Missing expected columns after rename: {missing}")
        print("Available columns:", edu_raw.columns.tolist()[:40])

    edu = edu[keep].copy()

    # ── Step 3: Coerce numeric columns (Excel stores rates as 0–1 decimals) ──
    # All rate columns are stored as fractions (e.g. 0.878 = 87.8%) — multiply by 100.
    numeric_cols = [c for c in keep if c != "county" and c != "region"]
    for col in numeric_cols:
        edu[col] = pd.to_numeric(edu[col], errors="coerce") * 100

    # ── Step 4: Clean county name for merging ────────────────────────────
    edu["county_clean"] = (edu["county"]
                           .str.replace(" County", "", regex=False)
                           .str.strip())

    # ── Step 5: Load SAIPE poverty data (most recent year only) ──────────
    poverty = pd.read_csv(POVERTY_CACHE)
    latest_year = int(poverty["year"].max())
    latest = poverty[poverty["year"] == latest_year].copy()
    latest["county_clean"] = latest["county"].str.strip()

    # ── Step 6: Merge on county name ─────────────────────────────────────
    merged = edu.merge(
        latest[["county_clean", "county_fips", "state_fips",
                "poverty_all_pct", "child_poverty_pct", "median_income"]],
        on="county_clean",
        how="inner",
    )

    if len(merged) < 95:
        in_edu = set(edu["county_clean"])
        in_pov = set(latest["county_clean"])
        print(f"WARNING: Only {len(merged)} counties merged (expected ~100).")
        print("  Unmatched (education side):", sorted(in_edu - in_pov))
        print("  Unmatched (poverty side):",   sorted(in_pov - in_edu))

    # ── Step 7: Construct 5-digit FIPS ───────────────────────────────────
    merged["fips"] = (merged["state_fips"].astype(int).astype(str)
                      + merged["county_fips"].astype(int).astype(str).str.zfill(3))

    # ── Step 8: OLS regression — poverty predicts graduation rate ─────────
    analysis = merged.dropna(subset=["poverty_all_pct", "grad_rate"]).copy()
    X = sm.add_constant(analysis["poverty_all_pct"])
    Y = analysis["grad_rate"]
    model = sm.OLS(Y, X).fit()

    analysis["predicted_grad"] = model.predict(X)
    analysis["residual"]       = analysis["grad_rate"] - analysis["predicted_grad"]
    analysis["residual_std"]   = ((analysis["residual"] - analysis["residual"].mean())
                                  / analysis["residual"].std())
    analysis["beat_the_odds"]  = analysis["residual"] > 0

    # ── Step 9: Tag Cumberland ────────────────────────────────────────────
    analysis["is_cumberland"] = analysis["county_clean"] == "Cumberland"
    analysis["cumberland_label"] = analysis["county_clean"].apply(
        lambda x: "Cumberland (home county)" if x == "Cumberland"
        else "All other counties"
    )

    return analysis, model, latest_year


@st.cache_data
def load_trends():
    """
    Load myFutureNC historical attainment trends workbook.

    Each county has its own sheet. This function iterates all county sheets,
    extracts key metrics across years, and returns a long-format DataFrame
    with columns: county, year, metric, value.

    Known metrics (subject to actual sheet structure):
      grad_rate, math_prof, read_prof, absenteeism, fafsa_rate
    """
    ensure_data_files()
    if not _check_file(TRENDS_FILE):
        return None

    xl = pd.ExcelFile(TRENDS_FILE)
    # Skip non-county sheets
    skip_sheets = {"Overview", "List of Counties", "North Carolina",
                   "Charter Schools", "Data Sources"}
    county_sheets = [s for s in xl.sheet_names if s not in skip_sheets]

    frames = []
    for sheet in county_sheets:
        try:
            raw = xl.parse(sheet, header=None)
            county_name = sheet.strip()

            # Inspect first 15 rows to find data structure
            # Row 0 typically has metric labels; subsequent rows have year/value pairs
            # This is adapted dynamically based on what's found
            _parse_county_sheet(raw, county_name, frames)
        except Exception as e:
            print(f"WARNING: Could not parse sheet '{sheet}': {e}")

    if not frames:
        print("WARNING: No trend data could be parsed from", TRENDS_FILE)
        return None

    trends = pd.DataFrame(frames)
    trends["value"] = pd.to_numeric(trends["value"], errors="coerce")
    return trends


def _parse_county_sheet(raw, county_name, frames):
    """
    Parse a single county sheet from myfuturenc_trends.xlsx.

    Sheet structure (0-indexed rows):
      Row 9:  school year labels in cols 2–10, e.g. "2016-17", "2017-18", ...
      Row 10: empty
      Rows 11+: metric name in col 1, numeric values in cols 2–10

    Years are stored as school-year strings ("2016-17") — we convert to
    the start year integer for charting (2016, 2017, ...).
    """
    import re

    year_row_idx = None
    year_col_indices = []
    years = []

    # Scan first 20 rows for the year-label row
    for row_idx in range(min(20, len(raw))):
        row = raw.iloc[row_idx]
        matches = [(i, v) for i, v in enumerate(row)
                   if isinstance(v, str) and re.match(r"^\d{4}-\d{2}$", v.strip())]
        if len(matches) >= 3:
            year_row_idx = row_idx
            year_col_indices = [i for i, _ in matches]
            years = [int(v.strip()[:4]) for _, v in matches]
            break

    if year_row_idx is None:
        # Fallback: no year row found
        print(f"Could not detect year row in sheet '{county_name}'.")
        return

    # Rows after the year row: col 1 = metric name, year cols = values.
    # K-12 metrics are stored as real percentages (e.g. 82.1 = 82.1%).
    # ACS attainment metrics (Educational Attainment section) are stored as
    # 0–1 fractions (e.g. 0.0656 = 6.56%). Detect and scale these up.
    for data_row_idx in range(year_row_idx + 1, len(raw)):
        data_row = raw.iloc[data_row_idx]
        metric_name = data_row.iloc[1] if len(data_row) > 1 else None
        if not isinstance(metric_name, str) or not metric_name.strip():
            continue
        metric_name = metric_name.strip()

        raw_vals = []
        for col_i in year_col_indices:
            val = data_row.iloc[col_i] if col_i < len(data_row) else None
            if isinstance(val, str) and val.strip() in ("n/a", "-", ""):
                val = None
            raw_vals.append(val)

        # If all numeric values are between 0 and 1 exclusive, treat as fractions
        numeric_vals = [v for v in raw_vals if isinstance(v, (int, float)) and not pd.isna(v)]
        is_fraction_scale = (
            len(numeric_vals) >= 3
            and all(0 < abs(v) < 1 for v in numeric_vals)
        )
        scale = 100 if is_fraction_scale else 1

        for yr, val in zip(years, raw_vals):
            frames.append({
                "county": county_name,
                "year": yr,
                "metric": metric_name,
                "value": val * scale if isinstance(val, (int, float)) and not pd.isna(val) else val,
            })


@st.cache_data
def load_poverty_trends():
    """Load full SAIPE poverty trends for all years."""
    if not _check_file(POVERTY_CACHE):
        return None
    return pd.read_csv(POVERTY_CACHE)


def render_sidebar_footer():
    """Standard sidebar footer — call at the bottom of every page."""
    st.sidebar.markdown("---")
    st.sidebar.markdown("**Related Project**")
    st.sidebar.markdown(
        "🔗 [NC Poverty Dashboard]"
        "(https://nc-poverty-dashboard-magmil.streamlit.app)"
    )
    st.sidebar.markdown(
        "*Companion app exploring economic poverty "
        "across NC's 100 counties*"
    )
    st.sidebar.markdown("---")
    st.sidebar.markdown("**Data Sources**")
    st.sidebar.markdown("- myFutureNC 2026 Attainment Profiles")
    st.sidebar.markdown("- US Census Bureau SAIPE 2024")
    st.sidebar.markdown("- American Community Survey 2024")
    st.sidebar.markdown("---")
    st.sidebar.markdown("Built by **Magdalena Milanova** · Fall 2026")


def _check_file(path):
    """Check that a required data file exists; show an error and return False if not."""
    import os
    if not os.path.exists(path):
        st.error(
            f"**Missing data file:** `{path}`\n\n"
            "This file is not included in the repository. "
            "Download it and place it in the `data/` folder, then restart the app."
        )
        return False
    return True
