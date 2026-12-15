from __future__ import annotations

import streamlit as st


def apply_dark_theme() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');

        :root {
          --bg: #070b15;
          --bg-2: #0b1220;
          --panel: #121a2b;
          --panel-2: #151f34;
          --text: #ecf1ff;
          --muted: #8aa0c7;
          --accent: #22d3ee;
          --accent-2: #818cf8;
          --border: rgba(148, 163, 184, 0.2);
          --green: #10b981;
          --yellow: #f59e0b;
          --orange: #f97316;
          --red: #ef4444;
        }

        .stApp, [data-testid="stAppViewContainer"] {
          background: radial-gradient(circle at 80% -20%, rgba(56,189,248,0.16), transparent 45%), linear-gradient(180deg, var(--bg), var(--bg-2));
          color: var(--text);
          font-family: Inter, sans-serif !important;
        }
        [data-testid="stSidebar"] { background: rgba(9,14,26,.94) !important; border-right: 1px solid var(--border); }
        [data-testid="stSidebar"] * { font-family: Inter, sans-serif !important; }
        h1, h2, h3, p, span, label { color: var(--text) !important; }

        .sp-hero {
          border: 1px solid var(--border);
          background: linear-gradient(130deg, rgba(13,20,36,.95), rgba(12,19,34,.75));
          border-radius: 18px;
          padding: 2rem 2.2rem;
          box-shadow: 0 18px 42px rgba(0,0,0,0.35), inset 0 1px 0 rgba(255,255,255,0.03);
          margin-bottom: 1.1rem;
        }
        .sp-hero h1 { font-size: clamp(2.6rem, 7vw, 4rem); margin: 0; font-weight: 800; letter-spacing: -.04em; background: linear-gradient(90deg, #e2e8f0, #22d3ee, #818cf8); -webkit-background-clip: text; -webkit-text-fill-color: transparent;}
        .sp-badge { display:inline-block; font-size:.68rem; text-transform:uppercase; letter-spacing:.15em; color:#22d3ee; border:1px solid rgba(34,211,238,.45); padding:.3rem .6rem; border-radius:999px; margin-bottom:.9rem; font-weight:700;}
        .sp-subtitle { margin: .5rem 0 .3rem 0; font-size: 1.15rem; color: #cdd8f7 !important; font-weight: 500;}
        .sp-body { margin: 0; color: var(--muted) !important; max-width: 52rem; line-height: 1.5; }

        .sp-section-head h2 { margin-bottom:.2rem; text-transform: uppercase; letter-spacing:.08em; font-size:.86rem; color:#9db4dd !important; }
        .sp-section-head p { margin-top:0; color:var(--muted) !important; font-size:.84rem; }

        .kpi-grid { display:grid; grid-template-columns: repeat(5,minmax(0,1fr)); gap: .9rem; margin: 1rem 0 1.1rem; }
        @media (max-width: 1150px) { .kpi-grid { grid-template-columns: repeat(2,minmax(0,1fr)); } }
        .kpi-card { background: linear-gradient(150deg, var(--panel), var(--panel-2)); border: 1px solid var(--border); border-radius: 14px; padding: .95rem 1rem; box-shadow: 0 8px 18px rgba(0,0,0,.28); }
        .kpi-card::before { content:''; display:block; height:3px; border-radius:2px; margin-bottom:.6rem; background: linear-gradient(90deg, var(--accent), var(--accent-2)); }
        .kpi-risk-low::before { background: var(--green); }
        .kpi-risk-mid::before { background: var(--yellow); }
        .kpi-risk-high::before { background: var(--orange); }
        .kpi-risk-critical::before { background: var(--red); }
        .kpi-label { color: #9bb0d6 !important; text-transform: uppercase; font-size: .64rem; letter-spacing: .1em; font-weight: 700; }
        .kpi-value { margin: .5rem 0 .2rem; font-size: 1.55rem; line-height:1.1; font-family: "JetBrains Mono", monospace; }
        .kpi-note { margin:0; color: var(--muted) !important; font-size:.74rem; }

        [data-testid="stVideo"] { border:1px solid var(--border); border-radius:18px; padding:10px; background:linear-gradient(160deg,#10182a,#0f172a); box-shadow: 0 20px 40px rgba(0,0,0,.3); margin-bottom: .9rem; }
        video { border-radius:12px !important; }

        [data-testid="stDataFrame"], [data-testid="stExpander"] {
          border: 1px solid var(--border); border-radius: 12px; background: linear-gradient(150deg, var(--panel), var(--panel-2));
        }
        .panel-title { text-transform: uppercase; letter-spacing:.1em; color:#9db4dd; font-size:.7rem; margin-bottom:.5rem; font-weight:700; }
        .action-immediate, .action-preemptive, .action-watch, .action-clear { border-radius: 10px; padding: .65rem .75rem; margin-bottom:.45rem; font-size: .84rem; border-left: 4px solid transparent; }
        .action-immediate { background: rgba(239,68,68,.12); border-left-color: var(--red); color:#fecaca; }
        .action-preemptive { background: rgba(249,115,22,.12); border-left-color: var(--orange); color:#fed7aa; }
        .action-watch { background: rgba(34,211,238,.1); border-left-color: var(--accent); color:#bae6fd; }
        .action-clear { background: rgba(16,185,129,.12); border-left-color: var(--green); color:#bbf7d0; }

        .zone-card { border:1px solid var(--border); border-radius: 12px; padding: .75rem .9rem; background: linear-gradient(160deg, rgba(17,25,42,.9), rgba(18,30,52,.9)); margin-bottom:.55rem; }
        .zone-head { display:flex; justify-content:space-between; margin-bottom:.45rem; }
        .zone-stats { display:flex; flex-wrap:wrap; gap:.9rem; color:#c2d2f5; font-size:.78rem; }
        .zone-stats strong { color:#fff; }

        [data-testid="stMetric"] { background: linear-gradient(150deg, var(--panel), var(--panel-2)) !important; border: 1px solid var(--border) !important; border-radius: 12px !important; }
        .stButton > button[kind="primary"] { background: linear-gradient(135deg,#22d3ee,#0ea5e9) !important; color:#04101f !important; border: none !important; font-weight: 800 !important; }
        .stButton > button { border-radius:10px !important; }
        .stDownloadButton > button { border-radius:10px !important; border:1px solid rgba(34,211,238,.45) !important; color:#67e8f9 !important; background:rgba(14,26,47,.75) !important; }

        .stCaption, [data-testid="stCaptionContainer"] { color: var(--muted) !important; font-family: "JetBrains Mono", monospace !important; }
        hr { border-color: var(--border) !important; }
        #MainMenu, footer { visibility: hidden; }
        </style>
        """,
        unsafe_allow_html=True,
    )
