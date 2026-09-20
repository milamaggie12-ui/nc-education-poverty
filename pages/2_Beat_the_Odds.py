import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import numpy as np

from data_loader import (
    load_merged, render_sidebar_footer,
    COLORS, CUMBERLAND_COLOR, BEAT_COLOR, UNDER_COLOR,
)

st.set_page_config(
    page_title="Beat the Odds — NC Education vs. Poverty",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

df, model, latest_year = load_merged()
if df is None:
    st.stop()

render_sidebar_footer()

# ── Page header ────────────────────────────────────────────────────────────
st.title("Beat the Odds")
st.markdown("### Counties that graduate more students than poverty predicts")
st.markdown("---")

# ── Explainer ──────────────────────────────────────────────────────────────
st.markdown("""
Poverty and graduation rates are strongly correlated across NC counties.
But some counties consistently graduate more students than their poverty level
alone would predict. We identify these counties using **OLS regression**: fitting
a line that predicts graduation rate from poverty rate, then finding counties
that sit significantly above that line.

A positive **residual** means the county outperforms its poverty-level prediction.
A negative residual means it underperforms.
""")
st.markdown("---")

# ── Model summary KPIs ─────────────────────────────────────────────────────
r2          = model.rsquared
coef        = model.params["poverty_all_pct"]
n_beat      = int(df["beat_the_odds"].sum())
n_under     = int((~df["beat_the_odds"]).sum())

col1, col2, col3, col4 = st.columns(4)
col1.metric("Model R²", f"{r2:.2f}",
            help="Fraction of graduation-rate variation explained by poverty alone")
col2.metric(
    "Poverty → Grad Rate Coefficient",
    f"{coef:.2f} pp",
    help="For every 1 pp increase in poverty rate, predicted graduation rate changes by this amount",
)
col3.metric("Beat-the-Odds Counties", str(n_beat))
col4.metric("Underperforming Counties", str(n_under))

st.markdown("---")

# ── Main scatter plot ──────────────────────────────────────────────────────
plot_df = df.dropna(subset=["poverty_all_pct", "grad_rate", "residual"]).copy()

# Regression line
x_line = np.linspace(plot_df["poverty_all_pct"].min(),
                     plot_df["poverty_all_pct"].max(), 200)
y_line = model.params["const"] + model.params["poverty_all_pct"] * x_line

# Top 3 beat-the-odds counties for annotation (exclude Cumberland — annotated separately)
top3 = (plot_df[plot_df["county_clean"] != "Cumberland"]
        .nlargest(3, "residual"))

# Colorscale: residual centered at 0 (RdBu: red=under, blue=beat)
max_abs = plot_df["residual"].abs().max()

fig = go.Figure()

# All counties scatter (color = residual)
fig.add_trace(go.Scatter(
    x=plot_df["poverty_all_pct"],
    y=plot_df["grad_rate"],
    mode="markers",
    marker=dict(
        color=plot_df["residual"],
        colorscale="RdBu",
        cmin=-max_abs,
        cmax=max_abs,
        size=9,
        colorbar=dict(title="Residual<br>(pp above/<br>below predicted)"),
        line=dict(width=0.5, color="white"),
    ),
    text=plot_df["county_clean"],
    customdata=plot_df[["poverty_all_pct", "grad_rate", "predicted_grad", "residual"]].values,
    hovertemplate=(
        "<b>%{text}</b><br>"
        "Poverty: %{customdata[0]:.1f}%<br>"
        "Actual grad rate: %{customdata[1]:.1f}%<br>"
        "Predicted: %{customdata[2]:.1f}%<br>"
        "Residual: %{customdata[3]:+.1f} pp<extra></extra>"
    ),
    name="County",
    showlegend=False,
))

# Regression line
fig.add_trace(go.Scatter(
    x=x_line,
    y=y_line,
    mode="lines",
    line=dict(color=COLORS["navy"], dash="dash", width=2),
    name="OLS regression line",
    hoverinfo="skip",
))

# Annotate top 3 beat-the-odds counties
for _, row in top3.iterrows():
    fig.add_annotation(
        x=row["poverty_all_pct"],
        y=row["grad_rate"],
        text=row["county_clean"],
        showarrow=True,
        arrowhead=2,
        arrowcolor=BEAT_COLOR,
        font=dict(size=10, color=BEAT_COLOR),
        ax=20,
        ay=-30,
    )

# Cumberland special marker
cumb = plot_df[plot_df["county_clean"] == "Cumberland"]
if len(cumb) > 0:
    cumb_row = cumb.iloc[0]
    fig.add_trace(go.Scatter(
        x=[cumb_row["poverty_all_pct"]],
        y=[cumb_row["grad_rate"]],
        mode="markers+text",
        marker=dict(color=CUMBERLAND_COLOR, size=16, symbol="star",
                    line=dict(width=1, color="white")),
        text=["★ Cumberland"],
        textposition="top right",
        hovertemplate=(
            "<b>Cumberland County</b><br>"
            f"Poverty: {cumb_row['poverty_all_pct']:.1f}%<br>"
            f"Actual grad rate: {cumb_row['grad_rate']:.1f}%<br>"
            f"Predicted: {cumb_row['predicted_grad']:.1f}%<br>"
            f"Residual: {cumb_row['residual']:+.1f} pp<extra></extra>"
        ),
        name="Cumberland County",
    ))

fig.update_layout(
    title=f"Graduation Rate vs. Poverty Rate — OLS Residual Analysis ({latest_year})",
    xaxis_title="Poverty Rate (%)",
    yaxis_title="4-Year Cohort Graduation Rate (%)",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font_color=COLORS["navy"],
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    height=550,
)

st.plotly_chart(fig, width="stretch")

# ── Tabbed residual tables ─────────────────────────────────────────────────
st.markdown("---")
tab1, tab2 = st.tabs(["Beat the Odds (top 15)", "Underperforming (bottom 15)"])

table_cols = ["county_clean", "poverty_all_pct", "grad_rate", "predicted_grad", "residual", "region"]
table_rename = {
    "county_clean":    "County",
    "poverty_all_pct": "Poverty Rate (%)",
    "grad_rate":       "Actual Grad Rate (%)",
    "predicted_grad":  "Predicted Grad Rate (%)",
    "residual":        "Outperforms By (pp)",
    "region":          "Prosperity Zone",
}

beat_table = (plot_df[plot_df["beat_the_odds"]]
              .nlargest(15, "residual")[table_cols]
              .rename(columns=table_rename)
              .reset_index(drop=True))

under_table = (plot_df[~plot_df["beat_the_odds"]]
               .nsmallest(15, "residual")[table_cols]
               .rename(columns=table_rename)
               .reset_index(drop=True))

with tab1:
    st.dataframe(
        beat_table.style.format({
            "Poverty Rate (%)": "{:.1f}",
            "Actual Grad Rate (%)": "{:.1f}",
            "Predicted Grad Rate (%)": "{:.1f}",
            "Outperforms By (pp)": "{:+.1f}",
        }),
        use_container_width=True,
        hide_index=True,
    )

with tab2:
    st.dataframe(
        under_table.style.format({
            "Poverty Rate (%)": "{:.1f}",
            "Actual Grad Rate (%)": "{:.1f}",
            "Predicted Grad Rate (%)": "{:.1f}",
            "Outperforms By (pp)": "{:+.1f}",
        }),
        use_container_width=True,
        hide_index=True,
    )

# ── Group comparison ───────────────────────────────────────────────────────
st.markdown("---")
st.subheader("What do beat-the-odds counties have in common?")
st.markdown(
    "Comparing top 10 beat-the-odds counties vs. bottom 10 underperforming counties "
    "on four additional education metrics."
)

compare_metrics = {
    "Chronic Absenteeism (%)": "absenteeism",
    "FAFSA Completion (%)":    "fafsa_rate",
    "Postsec. Enrollment (%)": "postsec_enroll",
    "AP/IB/CIE Participation (%)": "ap_participation",
}

top10   = plot_df.nlargest(10, "residual")
bottom10 = plot_df.nsmallest(10, "residual")

labels = list(compare_metrics.keys())
beat_means  = [top10[col].mean() for col in compare_metrics.values()]
under_means = [bottom10[col].mean() for col in compare_metrics.values()]

fig_cmp = go.Figure()
fig_cmp.add_trace(go.Bar(
    name="Top 10 Beat the Odds",
    x=labels,
    y=beat_means,
    marker_color=BEAT_COLOR,
))
fig_cmp.add_trace(go.Bar(
    name="Bottom 10 Underperforming",
    x=labels,
    y=under_means,
    marker_color=UNDER_COLOR,
))

fig_cmp.update_layout(
    barmode="group",
    title="Average Metric Values: Beat the Odds vs. Underperforming",
    yaxis_title="Mean Value (%)",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font_color=COLORS["navy"],
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
)

st.plotly_chart(fig_cmp, width="stretch")

# ── Cumberland in context ──────────────────────────────────────────────────
st.markdown("---")
st.subheader("Cumberland County in Context")

if len(cumb) > 0:
    c = cumb.iloc[0]
    direction  = "above" if c["residual"] >= 0 else "below"
    rank_resid = int((plot_df["residual"] > c["residual"]).sum()) + 1
    status     = "beats the odds" if c["beat_the_odds"] else "underperforms"

    st.markdown(
        f"Cumberland County has a poverty rate of **{c['poverty_all_pct']:.1f}%**. "
        f"The model predicts a graduation rate of **{c['predicted_grad']:.1f}%**. "
        f"Cumberland's actual graduation rate is **{c['grad_rate']:.1f}%**, placing it "
        f"**{abs(c['residual']):.1f} pp {direction}** the prediction — ranking "
        f"**#{rank_resid} of 100** counties on residual performance. "
        f"Cumberland **{status}**."
    )
