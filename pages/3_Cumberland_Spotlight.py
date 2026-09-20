import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from data_loader import (
    load_merged, render_sidebar_footer,
    COLORS, CUMBERLAND_COLOR, OTHER_COLOR, METRIC_OPTIONS,
)

st.set_page_config(
    page_title="Cumberland Spotlight — NC Education vs. Poverty",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

df, model, latest_year = load_merged()
if df is None:
    st.stop()

# ── Sidebar ────────────────────────────────────────────────────────────────
st.sidebar.title("Cumberland Spotlight")

neighbor_metric_label = st.sidebar.selectbox(
    "Neighbor comparison metric",
    list(METRIC_OPTIONS.keys()),
    index=0,
)
neighbor_metric_col = METRIC_OPTIONS[neighbor_metric_label]

render_sidebar_footer()

# ── Fetch Cumberland row ───────────────────────────────────────────────────
cumb_row = df[df["county_clean"] == "Cumberland"]
if len(cumb_row) == 0:
    st.error("Cumberland County data not found.")
    st.stop()
cumb = cumb_row.iloc[0]

# ── Page header ────────────────────────────────────────────────────────────
st.title("Cumberland County — A Closer Look")
st.markdown(f"Deep dive on Cumberland County vs. neighbors and NC average · {latest_year} data")
st.markdown("---")

# ── KPI row ───────────────────────────────────────────────────────────────
kpi_metrics = {
    "Graduation Rate (%)":       "grad_rate",
    "Poverty Rate (%)":          "poverty_all_pct",
    "Chronic Absenteeism (%)":   "absenteeism",
    "FAFSA Completion (%)":      "fafsa_rate",
}

cols = st.columns(4)
for col, (label, col_name) in zip(cols, kpi_metrics.items()):
    nc_avg  = df[col_name].mean()
    val     = cumb[col_name]
    delta   = val - nc_avg
    col.metric(
        label,
        f"{val:.1f}%",
        delta=f"{delta:+.1f}pp vs NC avg",
        delta_color="inverse" if col_name == "poverty_all_pct" or col_name == "absenteeism" else "normal",
    )

st.markdown("---")

# ── Neighboring counties bar chart ────────────────────────────────────────
NEIGHBORS = ["Cumberland", "Scotland", "Robeson", "Hoke",
             "Bladen", "Sampson", "Harnett"]
neighbor_df = df[df["county_clean"].isin(NEIGHBORS)].copy()
neighbor_df = neighbor_df.sort_values(neighbor_metric_col, ascending=False)

bar_colors = [
    CUMBERLAND_COLOR if c == "Cumberland" else OTHER_COLOR
    for c in neighbor_df["county_clean"]
]

fig_bar = go.Figure()
fig_bar.add_trace(go.Bar(
    x=neighbor_df["county_clean"],
    y=neighbor_df[neighbor_metric_col],
    marker_color=bar_colors,
    hovertemplate="%{x}: %{y:.1f}%<extra></extra>",
))

nc_avg_metric = df[neighbor_metric_col].mean()
fig_bar.add_hline(
    y=nc_avg_metric,
    line_dash="dash",
    line_color=COLORS["navy"],
    annotation_text=f"NC avg {nc_avg_metric:.1f}%",
    annotation_position="top right",
)

fig_bar.update_layout(
    title=f"{neighbor_metric_label} — Cumberland vs. Neighboring Counties",
    xaxis_title="County",
    yaxis_title=f"{neighbor_metric_label} (%)",
    showlegend=False,
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font_color=COLORS["navy"],
)

st.subheader("Cumberland vs. Neighboring Counties")
st.plotly_chart(fig_bar, width="stretch")

# ── Radar chart ────────────────────────────────────────────────────────────
st.markdown("---")
st.subheader("Cumberland vs. NC Average — Multi-Metric Profile")

radar_metrics = {
    "Graduation Rate":          "grad_rate",
    "Math Proficiency":         "math_prof",
    "Reading Proficiency":      "read_prof",
    "FAFSA Completion":         "fafsa_rate",
    "Postsec. Enrollment":      "postsec_enroll",
}

# Normalize each metric to 0-100 scale relative to the statewide range
def normalize(series):
    lo, hi = series.min(), series.max()
    if hi == lo:
        return series * 0 + 50
    return (series - lo) / (hi - lo) * 100

nc_avg_radar  = []
cumb_radar    = []
for label, col in radar_metrics.items():
    col_normalized = normalize(df[col])
    # NC average of normalized values
    nc_avg_radar.append(col_normalized.mean())
    # Cumberland's normalized value
    cumb_val = df.loc[df["county_clean"] == "Cumberland", col].values
    cumb_radar.append(float(normalize(df[col])[df["county_clean"] == "Cumberland"].values[0])
                      if len(cumb_val) > 0 else 0)

theta = list(radar_metrics.keys()) + [list(radar_metrics.keys())[0]]
nc_avg_radar_closed  = nc_avg_radar  + [nc_avg_radar[0]]
cumb_radar_closed    = cumb_radar    + [cumb_radar[0]]

fig_radar = go.Figure()
fig_radar.add_trace(go.Scatterpolar(
    r=nc_avg_radar_closed,
    theta=theta,
    fill="toself",
    fillcolor=f"rgba(26,46,74,0.15)",
    line=dict(color=COLORS["navy"], width=2),
    name="NC Average",
))
fig_radar.add_trace(go.Scatterpolar(
    r=cumb_radar_closed,
    theta=theta,
    fill="toself",
    fillcolor=f"rgba(226,75,74,0.2)",
    line=dict(color=CUMBERLAND_COLOR, width=2),
    name="Cumberland County",
))

fig_radar.update_layout(
    polar=dict(
        radialaxis=dict(
            visible=True,
            range=[0, 100],
            ticksuffix="",
            showticklabels=True,
        )
    ),
    showlegend=True,
    legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5),
    title="Normalized Education Profile (0 = statewide minimum, 100 = maximum)",
    paper_bgcolor="rgba(0,0,0,0)",
    font_color=COLORS["navy"],
    height=500,
)

st.plotly_chart(fig_radar, width="stretch")
st.caption(
    "Each axis is scaled 0–100 relative to the statewide min/max for that metric. "
    "Higher is better for all metrics shown."
)

# ── Beat the odds context ──────────────────────────────────────────────────
st.markdown("---")
st.subheader("Beat the Odds Context")

residual_rank = int((df["residual"] > cumb["residual"]).sum()) + 1
direction     = "above" if cumb["residual"] >= 0 else "below"
status        = "beats the odds" if cumb["beat_the_odds"] else "underperforms"

st.markdown(
    f"Cumberland County has a poverty rate of **{cumb['poverty_all_pct']:.1f}%**. "
    f"The OLS model predicts a graduation rate of **{cumb['predicted_grad']:.1f}%**. "
    f"Cumberland's actual graduation rate is **{cumb['grad_rate']:.1f}%**, "
    f"**{abs(cumb['residual']):.1f} pp {direction}** the prediction — "
    f"ranking **#{residual_rank} of 100** counties on residual performance. "
    f"Cumberland **{status}**."
)

# ── Cross-reference callout ────────────────────────────────────────────────
st.markdown("---")
st.info(
    "**Companion Dashboard**\n\n"
    "Cumberland County's economic poverty profile — income distribution, poverty trends, "
    "and racial disparities — is explored in detail in the companion "
    "[NC Poverty Dashboard](https://nc-poverty-dashboard-magmil.streamlit.app). "
    "That app focuses on economic poverty; this app focuses on educational outcomes."
)
