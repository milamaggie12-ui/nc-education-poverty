import streamlit as st
import plotly.graph_objects as go
import pandas as pd

from data_loader import (
    load_trends, render_sidebar_footer,
    COLORS, CUMBERLAND_COLOR,
)

st.set_page_config(
    page_title="Trends Over Time — NC Education vs. Poverty",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

trends = load_trends()

# ── Sidebar ────────────────────────────────────────────────────────────────
st.sidebar.title("Trends Over Time")

DEFAULT_COUNTIES = ["Cumberland", "Scotland", "Robeson", "Wake", "Mecklenburg"]

def _is_display_metric(name):
    """Return True for top-level metric names; skip footnotes, section headers, demographic breakdowns."""
    skip_keywords = {
        "Female", "Male", "Asian", "American Indian", "Black",
        "Hispanic/Latinx", "White", "Economically Disadvantaged",
        "Not Economically Disadvantaged", "Note:", "Notes",
        "District", "Charter", "Home", "Private",
        "UNC Enrollments (first-time undergrad)",
        "Community College Enrollments (Fall)",
        "Basic Skills", "Continuing Education", "Curriculum",
    }
    if not name or not name.strip():
        return False
    stripped = name.strip()
    # Skip section headers (all caps with spaces)
    if stripped == stripped.upper() and len(stripped) > 3:
        return False
    # Skip footnotes (start with digit)
    if stripped[0].isdigit():
        return False
    # Skip known demographic/sub-rows
    if stripped in skip_keywords:
        return False
    return True


if trends is not None and len(trends) > 0:
    all_counties  = sorted(trends["county"].unique().tolist())
    raw_metrics   = trends["metric"].unique().tolist()
    all_metrics   = sorted([m for m in raw_metrics if _is_display_metric(m)])
    default_counties = [c for c in DEFAULT_COUNTIES if c in all_counties]

    selected_counties = st.sidebar.multiselect(
        "Counties",
        all_counties,
        default=default_counties,
    )
    default_metric_idx = (all_metrics.index("High School Graduation")
                          if "High School Graduation" in all_metrics else 0)
    selected_metric = st.sidebar.selectbox("Metric", all_metrics, index=default_metric_idx)
else:
    selected_counties = DEFAULT_COUNTIES
    selected_metric   = None

render_sidebar_footer()

# ── Page header ────────────────────────────────────────────────────────────
st.title("Trends Over Time")
st.markdown("Historical educational attainment trends by county (2016–2026)")
st.markdown("---")

# ── Handle missing or empty data ───────────────────────────────────────────
if trends is None:
    st.warning(
        "Trend data could not be loaded. "
        "Check that `data/myfuturenc_trends.xlsx` exists and is readable."
    )
    st.stop()

if len(trends) == 0:
    st.warning(
        "The trends workbook was loaded but no data rows were parsed. "
        "The sheet structure may have changed — inspect `data/myfuturenc_trends.xlsx` "
        "and update `_parse_county_sheet()` in `data_loader.py` accordingly."
    )
    with st.expander("Debug: Available sheets in the workbook"):
        import pandas as pd
        xl = pd.ExcelFile("data/myfuturenc_trends.xlsx")
        st.write(xl.sheet_names)
        st.write("First 10 rows of first county sheet:")
        st.dataframe(xl.parse(xl.sheet_names[3], header=None).head(10))
    st.stop()

if not selected_counties:
    st.info("Select at least one county from the sidebar.")
    st.stop()

# ── Line chart ─────────────────────────────────────────────────────────────
plot_df = trends[
    (trends["county"].isin(selected_counties)) &
    (trends["metric"] == selected_metric)
].dropna(subset=["value"]).copy()

# NC statewide average across all counties for this metric
nc_avg_df = (trends[trends["metric"] == selected_metric]
             .groupby("year")["value"]
             .mean()
             .reset_index()
             .rename(columns={"value": "nc_avg"}))

# Color palette for lines (cycle through a distinct set)
LINE_COLORS = [
    CUMBERLAND_COLOR, "#2980b9", "#27ae60", "#8e44ad",
    "#e67e22", "#16a085", "#2c3e50",
]

fig = go.Figure()

for i, county in enumerate(selected_counties):
    county_df = plot_df[plot_df["county"] == county].sort_values("year")
    if len(county_df) == 0:
        continue
    color = CUMBERLAND_COLOR if county == "Cumberland" else LINE_COLORS[i % len(LINE_COLORS)]
    fig.add_trace(go.Scatter(
        x=county_df["year"],
        y=county_df["value"],
        mode="lines+markers",
        name=county,
        line=dict(color=color, width=2),
        marker=dict(size=6),
        hovertemplate=f"<b>{county}</b><br>%{{x}}: %{{y:.1f}}%<extra></extra>",
    ))

# NC statewide average overlay
if len(nc_avg_df) > 0:
    fig.add_trace(go.Scatter(
        x=nc_avg_df["year"],
        y=nc_avg_df["nc_avg"],
        mode="lines",
        name="NC Statewide Average",
        line=dict(color=COLORS["navy"], dash="dash", width=2),
        hovertemplate="NC Average %{x}: %{y:.1f}%<extra></extra>",
    ))

fig.update_layout(
    title=f"{selected_metric} — Trend by County",
    xaxis_title="Year",
    yaxis_title=f"{selected_metric} (%)",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font_color=COLORS["navy"],
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    hovermode="x unified",
    height=500,
)

fig.update_xaxes(dtick=1)

st.plotly_chart(fig, width="stretch")

# ── Data table ─────────────────────────────────────────────────────────────
with st.expander("View raw trend data"):
    pivot = (plot_df.pivot_table(index="county", columns="year", values="value")
             .round(1))
    st.dataframe(pivot, use_container_width=True)
