import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from data_loader import (
    load_merged, load_geojson, render_sidebar_footer,
    COLORS, CUMBERLAND_COLOR, OTHER_COLOR, METRIC_OPTIONS, METRIC_LABELS,
    LOWER_IS_BETTER,
)

st.set_page_config(
    page_title="NC Education vs. Poverty",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Load data ──────────────────────────────────────────────────────────────
df, model, latest_year = load_merged()
counties_geojson = load_geojson()

if df is None:
    st.stop()

# ── Sidebar controls ───────────────────────────────────────────────────────
st.sidebar.title("NC Education vs. Poverty")

metric_label = st.sidebar.selectbox("Metric", list(METRIC_OPTIONS.keys()), index=0)
metric_col   = METRIC_OPTIONS[metric_label]

all_counties = sorted(df["county_clean"].tolist())
default_idx  = all_counties.index("Cumberland") if "Cumberland" in all_counties else 0
selected_county = st.sidebar.selectbox("Highlight County", all_counties, index=default_idx)

render_sidebar_footer()

# ── Page header ────────────────────────────────────────────────────────────
st.title("NC Education vs. Poverty")
st.markdown(
    f"Analyzing educational outcomes against poverty across NC's 100 counties · "
    f"{latest_year} data"
)
st.markdown("---")

# ── KPI row ────────────────────────────────────────────────────────────────
nc_avg_grad    = df["grad_rate"].mean()
nc_avg_poverty = df["poverty_all_pct"].mean()
beat_count     = int(df["beat_the_odds"].sum())

cumb = df[df["county_clean"] == "Cumberland"]
cumb_grad    = cumb["grad_rate"].iloc[0]     if len(cumb) else None
cumb_residual = cumb["residual"].iloc[0]     if len(cumb) else None

k1, k2, k3, k4 = st.columns(4)
k1.metric("NC Avg Graduation Rate", f"{nc_avg_grad:.1f}%")
k2.metric("NC Avg Poverty Rate",    f"{nc_avg_poverty:.1f}%")
k3.metric("Beat-the-Odds Counties", str(beat_count))
if cumb_grad is not None:
    k4.metric(
        "Cumberland Grad Rate",
        f"{cumb_grad:.1f}%",
        delta=f"{cumb_residual:+.1f}pp vs predicted",
    )

st.markdown("---")

# ── Choropleth map ─────────────────────────────────────────────────────────
map_df = df.dropna(subset=[metric_col, "fips"]).copy()
color_scale = "Blues_r" if metric_col in LOWER_IS_BETTER else "Blues"

fig_map = px.choropleth(
    map_df,
    geojson=counties_geojson,
    locations="fips",
    featureidkey="id",
    color=metric_col,
    color_continuous_scale=color_scale,
    hover_name="county_clean",
    hover_data={metric_col: False, "poverty_all_pct": False, "fips": False},
    labels={metric_col: metric_label, "poverty_all_pct": "Poverty Rate (%)"},
    title=f"{metric_label} by County — NC ({latest_year})  |  ★ {selected_county} highlighted",
    custom_data=["county_clean", metric_col, "poverty_all_pct"],
)

fig_map.update_traces(
    hovertemplate=(
        "<b>%{customdata[0]}</b><br>"
        + f"{metric_label}: " + "%{customdata[1]:.1f}%<br>"
        + "Poverty Rate: %{customdata[2]:.1f}%<extra></extra>"
    )
)

fig_map.update_geos(fitbounds="locations", visible=False)
fig_map.update_layout(
    margin={"r": 0, "t": 40, "l": 0, "b": 0},
    coloraxis_colorbar=dict(title=metric_label, ticksuffix="%"),
    paper_bgcolor="rgba(0,0,0,0)",
    font_color=COLORS["navy"],
)

st.plotly_chart(fig_map, width="stretch")

# ── County in focus ────────────────────────────────────────────────────────
st.subheader(f"★ {selected_county} County in Focus")
sel = df[df["county_clean"] == selected_county]
if len(sel) > 0:
    s = sel.iloc[0]
    nc_avg_metric = df[metric_col].mean()
    rank_metric   = int((df[metric_col] > s[metric_col]).sum()) + 1
    resid_rank    = int((df["residual"] > s["residual"]).sum()) + 1
    beat_label    = "Beats the Odds" if s["beat_the_odds"] else "Underperforms"

    fc1, fc2, fc3, fc4 = st.columns(4)
    fc1.metric(
        metric_label,
        f"{s[metric_col]:.1f}%",
        delta=f"{s[metric_col] - nc_avg_metric:+.1f}pp vs NC avg",
    )
    fc2.metric(
        "Poverty Rate",
        f"{s['poverty_all_pct']:.1f}%",
        delta=f"{s['poverty_all_pct'] - nc_avg_poverty:+.1f}pp vs NC avg",
        delta_color="inverse",
    )
    fc3.metric(f"{metric_label} Rank", f"#{rank_metric} of 100")
    fc4.metric(
        "Beat-the-Odds Status",
        beat_label,
        delta=f"Residual: {s['residual']:+.1f}pp | OLS rank #{resid_rank}",
    )

st.markdown("---")

# ── Key findings ───────────────────────────────────────────────────────────
st.subheader("Key Findings")

top_beat = df[df["beat_the_odds"]].nlargest(1, "residual")
top_name = top_beat["county_clean"].iloc[0] if len(top_beat) else "N/A"
top_resid = top_beat["residual"].iloc[0]    if len(top_beat) else 0

r2   = model.rsquared if model else 0
coef = model.params.get("poverty_all_pct", 0) if model else 0

st.markdown(f"""
- **Poverty explains {r2*100:.0f}% of the variation** in graduation rates across NC counties
  (OLS: each +1pp poverty → {coef:+.2f}pp graduation rate)
- **{beat_count} of 100 counties beat the odds** — they graduate more students than their
  poverty level predicts
- **{top_name} County** leads all beat-the-odds counties, outperforming its predicted
  graduation rate by **{top_resid:+.1f} percentage points**
""")
