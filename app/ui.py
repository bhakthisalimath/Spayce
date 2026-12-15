from __future__ import annotations

import html
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

_GREEN = "#10b981"
_YELLOW = "#f59e0b"
_ORANGE = "#f97316"
_RED = "#ef4444"
_CYAN = "#22d3ee"


def _risk_word(score: float) -> str:
    if score < 0.25:
        return "LOW"
    if score < 0.5:
        return "MODERATE"
    if score < 0.75:
        return "HIGH"
    return "CRITICAL"


def _kpi_risk_class(score: float) -> str:
    if score < 0.25:
        return "kpi-risk-low"
    if score < 0.5:
        return "kpi-risk-mid"
    if score < 0.75:
        return "kpi-risk-high"
    return "kpi-risk-critical"


def render_hero() -> None:
    st.markdown(
        """
        <section class="sp-hero">
          <div class="sp-badge">Spayce Intelligence Platform</div>
          <h1>Spayce</h1>
          <p class="sp-subtitle">Predictive crowd risk intelligence from video</p>
          <p class="sp-body">Turn real-time crowd movement into actionable foresight with early-risk signals, zone pressure forecasts, and operator-ready interventions.</p>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_kpis(summary: dict[str, Any], people_count: int) -> None:
    risk = float(summary.get("latest_current_risk", 0.0))
    pred = float(summary.get("latest_predicted_risk", 0.0))
    level = str(summary.get("risk_level", "—"))
    zone = str(summary.get("busiest_zone", "—"))
    st.markdown(
        f"""
        <div class="kpi-grid">
          <article class="kpi-card {_kpi_risk_class(risk)}">
            <span class="kpi-label">Current Crowd Stress Risk</span>
            <h3 class="kpi-value">{risk:.2f}</h3>
            <p class="kpi-note">{_risk_word(risk)}</p>
          </article>
          <article class="kpi-card {_kpi_risk_class(pred)}">
            <span class="kpi-label">Predicted Crowd Stress Risk</span>
            <h3 class="kpi-value">{pred:.2f}</h3>
            <p class="kpi-note">forward signal</p>
          </article>
          <article class="kpi-card">
            <span class="kpi-label">People Count</span>
            <h3 class="kpi-value">{people_count}</h3>
            <p class="kpi-note">latest frame</p>
          </article>
          <article class="kpi-card">
            <span class="kpi-label">Active Alert Level</span>
            <h3 class="kpi-value">{html.escape(level)}</h3>
            <p class="kpi-note">session status</p>
          </article>
          <article class="kpi-card">
            <span class="kpi-label">Most Congested Zone</span>
            <h3 class="kpi-value">{html.escape(zone)}</h3>
            <p class="kpi-note">operational focus</p>
          </article>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metrics_header(summary: dict[str, Any]) -> None:
    # Kept for compatibility with existing calls
    render_kpis(summary, int(summary.get("peak_people_count", 0)))


def render_video_header() -> None:
    st.markdown(
        """
        <div class="sp-section-head">
          <h2>Main Analysis Feed</h2>
          <p>Processed video with overlays is the live centerpiece.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_alerts(alerts: list[str]) -> None:
    st.markdown('<div class="panel-title">Alerts</div>', unsafe_allow_html=True)
    if not alerts:
        st.success("All zones within safe limits.")
        return
    for alert in alerts[-8:]:
        if "CRITICAL" in alert or "IMMEDIATE" in alert or "DEPLOY" in alert:
            st.error(alert)
        elif "BIMODAL" in alert or "escalation" in alert:
            st.warning(alert)
        else:
            st.info(alert)


def render_recommendations(recommendations: list[str]) -> None:
    st.markdown('<div class="panel-title">Recommendations</div>', unsafe_allow_html=True)
    if not recommendations:
        st.info("No actions required. Continue monitoring.")
        return
    for item in recommendations[:8]:
        st.markdown(f"- {item}")


def render_operator_actions(actions: list[str]) -> None:
    st.markdown('<div class="panel-title">Operator Actions</div>', unsafe_allow_html=True)
    if not actions:
        st.markdown('<div class="action-clear">ALL CLEAR — All zones within safe limits</div>', unsafe_allow_html=True)
        return
    for action in actions:
        if action.startswith("IMMEDIATE"):
            st.markdown(f'<div class="action-immediate">{html.escape(action)}</div>', unsafe_allow_html=True)
        elif action.startswith("PRE-EMPTIVE") or action.startswith("CAUTION"):
            st.markdown(f'<div class="action-preemptive">{html.escape(action)}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="action-watch">{html.escape(action)}</div>', unsafe_allow_html=True)


def render_zone_table(zone_snapshots: list[dict[str, Any]]) -> None:
    st.markdown('<div class="sp-section-head"><h2>Zone Intelligence</h2><p>Operational density and risk by zone.</p></div>', unsafe_allow_html=True)
    if not zone_snapshots:
        st.info("No zone data available.")
        return
    df = pd.DataFrame(zone_snapshots)
    if df.empty:
        return
    col_map = {"zone": "Zone", "zone_type": "Type", "count": "People", "local_risk": "Risk"}
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
    cols = [c for c in ["Zone", "Type", "People", "Risk"] if c in df.columns]
    if "Risk" in df.columns:
        df = df.sort_values("Risk", ascending=False)
    st.dataframe(df[cols], use_container_width=True, hide_index=True)
    if "Zone" in df.columns and len(df):
        st.caption(f"Highest-risk zone: {df.iloc[0]['Zone']}")


def render_zone_predictions(zone_predictions: dict[str, dict[str, Any]]) -> None:
    st.markdown('<div class="sp-section-head"><h2>Zone Forecasts</h2><p>Flow-informed zone projections.</p></div>', unsafe_allow_html=True)
    if not zone_predictions:
        st.info("Prediction data not available yet.")
        return
    for zname, zp in zone_predictions.items():
        trend = zp.get("risk_trend", "stable")
        ttc = zp.get("time_to_critical")
        current = zp.get("current_density", 0.0)
        predicted = zp.get("predicted_density", 0.0)
        net_flow = zp.get("net_flow", 0.0)
        if trend == "rapidly_increasing" or (ttc is not None and ttc < 60):
            clr = _RED
        elif "increasing" in trend or (ttc is not None and ttc < 120):
            clr = _ORANGE
        elif "decreasing" in trend:
            clr = _CYAN
        else:
            clr = _GREEN
        ttc_text = f"{ttc:.0f}s to critical" if ttc is not None else "within limits"
        st.markdown(
            f"""
            <div class="zone-card" style="border-left: 4px solid {clr};">
              <div class="zone-head">
                <span>{html.escape(zname)}</span><b style="color:{clr};">{html.escape(str(trend))}</b>
              </div>
              <div class="zone-stats">
                <span>Now <strong>{current:.0f}</strong></span>
                <span>Pred <strong>{predicted:.0f}</strong></span>
                <span>Flow <strong>{net_flow:+.1f}</strong></span>
                <span>{ttc_text}</span>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_trend_charts(timeline_df: pd.DataFrame) -> None:
    st.markdown('<div class="sp-section-head"><h2>Trend Analytics</h2><p>Session trend cards for movement and risk.</p></div>', unsafe_allow_html=True)
    if timeline_df is None or timeline_df.empty:
        st.info("No trend data available.")
        return

    layout = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.35)",
        font=dict(color="#d1d5db", size=11),
        margin=dict(l=36, r=18, t=42, b=30),
    )
    c1, c2 = st.columns(2)
    with c1:
        fig1 = go.Figure()
        fig1.add_trace(go.Scatter(x=timeline_df["second"], y=timeline_df["people_count"], name="People", line=dict(color=_CYAN, width=2)))
        fig1.add_trace(go.Scatter(x=timeline_df["second"], y=timeline_df["avg_speed"], name="Avg speed", line=dict(color=_YELLOW, width=1.8, dash="dot")))
        fig1.update_layout(title="People & Movement", template="plotly_dark", height=290, **layout)
        st.plotly_chart(fig1, use_container_width=True)
    with c2:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=timeline_df["second"], y=timeline_df["current_risk"], name="Current", line=dict(color=_CYAN, width=2), fill="tozeroy", fillcolor="rgba(34,211,238,0.08)"))
        fig2.add_trace(go.Scatter(x=timeline_df["second"], y=timeline_df["predicted_risk"], name="Predicted", line=dict(color=_RED, width=1.8, dash="dash")))
        fig2.update_layout(title="Risk Timeline", template="plotly_dark", height=290, **layout)
        st.plotly_chart(fig2, use_container_width=True)

    fig3 = go.Figure()
    for col, name, clr in [
        ("max_zone_density", "Zone Density", _YELLOW),
        ("predicted_bottleneck_risk", "Bottleneck Risk", _RED),
        ("bimodal_predicted_risk", "Bi-Modal Prediction", _ORANGE),
    ]:
        if col in timeline_df.columns:
            fig3.add_trace(go.Scatter(x=timeline_df["second"], y=timeline_df[col], name=name, line=dict(color=clr, width=1.8)))
    fig3.update_layout(title="Zone Congestion & Prediction", template="plotly_dark", height=290, **layout)
    st.plotly_chart(fig3, use_container_width=True)
