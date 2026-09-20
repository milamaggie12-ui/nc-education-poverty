import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from data_loader import (
    load_merged, render_sidebar_footer,
    COLORS, CUMBERLAND_COLOR, OTHER_COLOR, METRIC_OPTIONS, LOWER_IS_BETTER,
)

st.set_page_config(
    page_title="County Explorer — NC Education vs. Poverty",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

df, model, latest_year = load_merged()
if df is None:
    st.stop()

# ── Sidebar ────────────────────────────────────────────────────────────────
st.sidebar.title("County Explorer")

metric_label = st.sidebar.selectbox("Metric", list(METRIC_OPTIONS.keys()), index=0)
metric_col   = METRIC_OPTIONS[metric_label]

all_counties = sorted(df["county_clean"].tolist())
default_idx  = all_counties.index("Cumberland") if "Cumberland" in all_counties else 0
selected_county = st.sidebar.selectbox("County", all_counties, index=default_idx)

regions = ["All Regions"] + sorted(df["region"].dropna().unique().tolist())
selected_region = st.sidebar.selectbox("Prosperity Zone", regions, index=0)

render_sidebar_footer()

# ── Filter by region ───────────────────────────────────────────────────────
plot_df = df.copy()
if selected_region != "All Regions":
    plot_df = plot_df[plot_df["region"] == selected_region]

# ── Page header ────────────────────────────────────────────────────────────
st.title("County Explorer")
st.markdown(f"**{metric_label}** across NC counties · {latest_year} data")
st.markdown("---")

# ── County spotlight KPIs ──────────────────────────────────────────────────
county_row = df[df["county_clean"] == selected_county]
if len(county_row) == 0:
    st.warning(f"No data found for {selected_county}.")
    st.stop()

county_row = county_row.iloc[0]
nc_avg     = df[metric_col].mean()
rank       = int((df[metric_col] > county_row[metric_col]).sum()) + 1

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    metric_label,
    f"{county_row[metric_col]:.1f}%",
    delta=f"{county_row[metric_col] - nc_avg:+.1f}pp vs NC avg",
)
col2.metric("Graduation Rate", f"{county_row['grad_rate']:.1f}%")
col3.metric("Poverty Rate", f"{county_row['poverty_all_pct']:.1f}%")
col4.metric("Rank (out of 100)", f"#{rank}")

st.markdown("---")

# ── Bar chart: all counties ranked ────────────────────────────────────────
bar_df = plot_df.dropna(subset=[metric_col]).sort_values(metric_col, ascending=False).copy()
bar_df["color"] = bar_df["county_clean"].apply(
    lambda x: CUMBERLAND_COLOR if x == selected_county else OTHER_COLOR
)
bar_df["label"] = bar_df["county_clean"].apply(
    lambda x: f"★ {x}" if x == selected_county else x
)

fig_bar = go.Figure()

fig_bar.add_trace(go.Bar(
    x=bar_df["label"],
    y=bar_df[metric_col],
    marker_color=bar_df["color"],
    hovertemplate="%{x}: %{y:.1f}%<extra></extra>",
))

nc_avg_region = plot_df[metric_col].mean()
fig_bar.add_hline(
    y=nc_avg_region,
    line_dash="dash",
    line_color=COLORS["navy"],
    annotation_text=f"NC avg {nc_avg_region:.1f}%",
    annotation_position="top right",
)

region_label = selected_region if selected_region != "All Regions" else "All NC Counties"
fig_bar.update_layout(
    title=f"{metric_label} — {region_label} ({len(bar_df)} counties, ranked)",
    xaxis_title="County",
    yaxis_title=f"{metric_label} (%)",
    showlegend=False,
    xaxis_tickangle=-60,
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font_color=COLORS["navy"],
    margin=dict(b=120),
)

# Manual legend entries
fig_bar.add_trace(go.Bar(
    x=[None], y=[None],
    marker_color=CUMBERLAND_COLOR,
    name=f"{selected_county} County",
    showlegend=True,
))
fig_bar.add_trace(go.Bar(
    x=[None], y=[None],
    marker_color=OTHER_COLOR,
    name="All other counties",
    showlegend=True,
))

st.plotly_chart(fig_bar, width="stretch")

# ── Scatter: metric vs poverty rate ───────────────────────────────────────
scatter_df = df.dropna(subset=[metric_col, "poverty_all_pct"]).copy()

# Trendline via numpy
z = np.polyfit(scatter_df["poverty_all_pct"], scatter_df[metric_col], 1)
x_line = np.linspace(scatter_df["poverty_all_pct"].min(),
                     scatter_df["poverty_all_pct"].max(), 100)
y_line = np.polyval(z, x_line)

fig_scatter = go.Figure()

# Other counties
other = scatter_df[scatter_df["county_clean"] != selected_county]
fig_scatter.add_trace(go.Scatter(
    x=other["poverty_all_pct"],
    y=other[metric_col],
    mode="markers",
    marker=dict(color=OTHER_COLOR, size=7, opacity=0.7),
    text=other["county_clean"],
    hovertemplate="%{text}<br>Poverty: %{x:.1f}%<br>" + metric_label + ": %{y:.1f}%<extra></extra>",
    name="All other counties",
))

# Selected county
sel = scatter_df[scatter_df["county_clean"] == selected_county]
if len(sel) > 0:
    fig_scatter.add_trace(go.Scatter(
        x=sel["poverty_all_pct"],
        y=sel[metric_col],
        mode="markers+text",
        marker=dict(color=CUMBERLAND_COLOR, size=14, symbol="star"),
        text=[f"★ {selected_county}"],
        textposition="top right",
        hovertemplate=f"{selected_county}<br>Poverty: %{{x:.1f}}%<br>{metric_label}: %{{y:.1f}}%<extra></extra>",
        name=selected_county,
    ))

# Trendline
fig_scatter.add_trace(go.Scatter(
    x=x_line,
    y=y_line,
    mode="lines",
    line=dict(color=COLORS["navy"], dash="dash", width=2),
    name="Trend",
    hoverinfo="skip",
))

fig_scatter.update_layout(
    title=f"{metric_label} vs. Poverty Rate",
    xaxis_title="Poverty Rate (%)",
    yaxis_title=f"{metric_label} (%)",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font_color=COLORS["navy"],
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
)

st.plotly_chart(fig_scatter, width="stretch")
