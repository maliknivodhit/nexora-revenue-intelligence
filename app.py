import os
import html
import json
from io import BytesIO
from datetime import datetime, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import psycopg
import streamlit as st
from dotenv import load_dotenv
from google import genai

from nexora_logic import (
    UNASSIGNED, breakdown, concentration, delta_text, metrics, monthly_series, sales_cycle
)

# ============================================================
# NEXORA — REVENUE INTELLIGENCE | ENTERPRISE FINAL EDITION
# Complete replacement for app.py
# ============================================================

load_dotenv()
st.set_page_config(
    page_title="NEXORA | Revenue Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------
# Design system / CSS
# ------------------------------
CSS = r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root {
 --bg:#080f1c; --sidebar:#0c1727; --surface:#101c2d; --surface2:#15243a;
 --surface3:#1c2d45; --border:#2a3c55; --text:#E5E7EB; --text2:#CBD5E1;
 --muted:#9CA3AF; --cyan:#38BDF8; --blue:#60A5FA; --green:#34D399;
 --red:#FB7185; --amber:#FBBF24; --purple:#A78BFA;
 --r-sm:8px; --r-md:12px; --r-lg:16px; --space-1:4px; --space-2:8px;
 --space-3:12px; --space-4:16px; --space-6:24px;
 --shadow:0 10px 28px rgba(0,0,0,.20);
}
html, body, .stApp, .stMarkdown, p, label, input, textarea, button,
[data-testid="stWidgetLabel"], [data-testid="stCaptionContainer"] {
 font-family:'Inter',Arial,sans-serif !important;
}
/* Do not apply the Inter font to Streamlit Material icons. */
[data-testid="stIconMaterial"], span[class*="material"],
.material-symbols-rounded, [class*="material-symbols"] {
 font-family:"Material Symbols Rounded" !important;
 font-weight:normal !important; font-style:normal !important;
 letter-spacing:normal !important; text-transform:none !important;
 white-space:nowrap !important; word-wrap:normal !important;
 direction:ltr !important; font-feature-settings:'liga' !important;
 -webkit-font-feature-settings:'liga' !important;
 -webkit-font-smoothing:antialiased !important;
}
html, body, .stApp, [data-testid="stAppViewContainer"] {
 background:var(--bg) !important; color:var(--text) !important;
}
.block-container {max-width:1680px; padding:2.7rem 2rem 2.5rem;}
[data-testid="stHeader"] {background:var(--bg)!important;}
[data-testid="stToolbar"], #MainMenu, footer, [data-testid="stDecoration"] {
 visibility:hidden !important; height:0 !important;
}
h1,h2,h3,h4 {color:#F8FAFC!important; letter-spacing:-.025em;}
h1 {font-size:1.75rem!important;font-weight:800!important;}
h2 {font-size:1.28rem!important;font-weight:750!important;}
h3 {font-size:1.02rem!important;font-weight:700!important;}
p,li,label,[data-testid="stMarkdownContainer"],[data-testid="stWidgetLabel"] {color:var(--text2);}
[data-testid="stCaptionContainer"],.stCaption {color:var(--muted)!important;}
hr {border-color:var(--border)!important;}
[data-testid="stSidebar"] {background:var(--sidebar)!important;border-right:1px solid var(--border);}
[data-testid="stSidebar"] > div:first-child {padding-top:1.15rem;}
.nx-brand {font-size:1.48rem;font-weight:800;letter-spacing:.16em;color:#F8FAFC!important;margin:0;}
.nx-brand span {color:var(--cyan)!important;}
.nx-brand-sub {font-size:.67rem;letter-spacing:.16em;text-transform:uppercase;color:var(--muted)!important;margin-top:2px;}
.nx-side-label {font-size:.67rem;font-weight:800;letter-spacing:.15em;text-transform:uppercase;color:var(--muted)!important;margin:8px 0;}
.nx-topline {display:flex;justify-content:space-between;align-items:center;gap:16px;border-bottom:1px solid var(--border);padding:0 0 14px;margin-bottom:18px;}
.nx-breadcrumb {font-size:.74rem;color:var(--muted)!important;}
.nx-page-title {font-size:1.55rem;font-weight:800;color:#F8FAFC!important;margin-top:5px;}
.nx-updated {font-size:.73rem;color:var(--muted)!important;text-align:right;white-space:nowrap;}
.nx-kicker {font-size:.68rem;font-weight:800;letter-spacing:.15em;text-transform:uppercase;color:#7DD3FC!important;}
.nx-subtitle {font-size:.88rem;color:#B8C7D9!important;margin-top:4px;}
.nx-kpi {background:linear-gradient(145deg,#142238,#101b2b);border:1px solid var(--border);border-radius:13px;padding:15px 16px;min-height:154px;height:154px;box-shadow:var(--shadow);display:flex;flex-direction:column;}
.nx-kpi-label {font-size:.74rem;font-weight:650;color:var(--text2)!important;}
.nx-kpi-value {font-size:1.72rem;line-height:1.2;font-weight:800;letter-spacing:-.045em;color:#fff!important;font-variant-numeric:tabular-nums;margin:10px 0 7px;}
.nx-delta {display:inline-block;padding:4px 8px;border-radius:6px;font-size:.66rem;font-weight:750;width:max-content;}
.nx-positive {background:#123B35;color:#86EFC5!important;}
.nx-negative {background:#48232F;color:#FDA4AF!important;}
.nx-neutral {background:#29384D;color:#D1D9E5!important;}
.nx-spark {width:100%;height:26px;margin-top:auto;padding-top:7px;}
.nx-card {background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:14px 15px;box-shadow:var(--shadow);}
.nx-card-title {font-size:.98rem;font-weight:750;color:#F8FAFC!important;margin:0 0 3px;}
.nx-card-sub {font-size:.74rem;color:var(--muted)!important;margin:0 0 8px;}
.nx-note {font-size:.75rem;color:var(--muted)!important;margin:8px 0 14px;}
.nx-info {font-size:.74rem;color:#AFC0D4!important;background:#111F32;border:1px solid #293F5B;border-radius:8px;padding:8px 11px;}
.nx-footer {border-top:1px solid var(--border);margin-top:28px;padding-top:12px;color:#8293A9!important;font-size:.70rem;}
[data-testid="stPlotlyChart"] {background:transparent!important;border:0!important;padding:0!important;overflow:visible!important;}
[data-testid="stDataFrame"] {border:1px solid var(--border);border-radius:10px;}
[data-baseweb="select"]>div,[data-baseweb="input"]>div,[data-baseweb="textarea"]>div {
 background:var(--surface2)!important;border:1px solid #3A4E69!important;border-radius:8px!important;color:#F1F5F9!important;
}
[data-baseweb="tag"] {background:#164568!important;border:1px solid #2876A2!important;border-radius:6px!important;max-width:100%;}
[data-baseweb="tag"] span {color:#E0F2FE!important;}
[data-baseweb="popover"],[data-baseweb="menu"],[role="listbox"] {background:var(--surface2)!important;color:#F1F5F9!important;}
[role="option"] {color:#F1F5F9!important;}
input,textarea {color:#F1F5F9!important;}
/* Unified premium controls: clear hierarchy, tactile hover, consistent sizing. */
.stButton>button,.stDownloadButton>button,[data-testid="stPopover"] button {
 background:linear-gradient(180deg,#1b2d46 0%,#14243a 100%)!important;
 color:#EAF4FF!important;border:1px solid #38516f!important;
 border-radius:10px!important;font-weight:650!important;letter-spacing:.005em;
 min-height:2.65rem;padding:.48rem .92rem!important;
 box-shadow:0 3px 10px rgba(0,0,0,.14)!important;
 transition:background .16s ease,border-color .16s ease,transform .16s ease,box-shadow .16s ease!important;
}
.stButton>button:hover,.stDownloadButton>button:hover,[data-testid="stPopover"] button:hover {
 background:linear-gradient(180deg,#25415f 0%,#1a3450 100%)!important;
 border-color:#48BDF2!important;color:#fff!important;transform:translateY(-1px);
 box-shadow:0 7px 18px rgba(0,0,0,.24)!important;
}
.stButton>button:active,.stDownloadButton>button:active {transform:translateY(0);}
.stButton>button[kind="primary"] {
 background:linear-gradient(135deg,#0EA5E9 0%,#0878B8 100%)!important;
 border:1px solid #38BDF8!important;color:#fff!important;
 box-shadow:0 5px 16px rgba(14,165,233,.20)!important;
}
.stButton>button[kind="primary"]:hover {
 background:linear-gradient(135deg,#38BDF8 0%,#0B88C8 100%)!important;
 border-color:#7DD3FC!important;box-shadow:0 8px 22px rgba(14,165,233,.28)!important;
}
.stButton>button:disabled,.stDownloadButton>button:disabled {opacity:.48!important;transform:none!important;box-shadow:none!important;}
.stDownloadButton>button {width:100%;}
[data-testid="stExpander"] {background:var(--surface);border:1px solid var(--border);border-radius:10px;}
[data-testid="stSidebar"] .stButton>button {text-align:left;justify-content:flex-start;background:transparent!important;border-color:transparent!important;color:#C5D2E1!important;}
[data-testid="stSidebar"] .stButton>button:hover {background:#17263B!important;border-color:#314862!important;}
[data-testid="stSidebar"] .stButton>button[kind="primary"] {background:#123B57!important;border-color:#1E658F!important;color:#E0F2FE!important;}
button:focus-visible,input:focus-visible,[tabindex]:focus-visible {outline:2px solid var(--cyan)!important;outline-offset:3px!important;}

.nx-loader-wrap {min-height:54vh;display:flex;align-items:center;justify-content:center;padding:28px 12px;}
.nx-loader-panel {width:min(560px,100%);text-align:center;padding:42px 34px;border:1px solid #263c57;border-radius:20px;
 background:radial-gradient(ellipse at 50% 0%,rgba(14,165,233,.13),transparent 58%),linear-gradient(145deg,#111f33,#0c1727);
 box-shadow:0 22px 70px rgba(0,0,0,.28);}
.nx-loader-brand {font-size:1.15rem;font-weight:800;letter-spacing:.22em;color:#F8FAFC;margin-bottom:7px;}
.nx-loader-brand span {color:#38BDF8;}
.nx-loader-sub {font-size:.72rem;letter-spacing:.14em;text-transform:uppercase;color:#91A6C1;margin-bottom:28px;}
.nx-loader-ring {width:42px;height:42px;margin:0 auto 20px;border-radius:50%;border:3px solid #263b55;border-top-color:#38BDF8;border-right-color:#0EA5E9;animation:nxspin .85s linear infinite;}
.nx-loader-title {font-size:1rem;font-weight:700;color:#F1F5F9;margin-bottom:6px;}
.nx-loader-copy {font-size:.8rem;color:#93A7C1;}
.nx-loader-track {height:4px;max-width:250px;margin:24px auto 0;background:#1b2c42;border-radius:9px;overflow:hidden;}
.nx-loader-track:after {content:"";display:block;width:38%;height:100%;border-radius:9px;background:linear-gradient(90deg,#0EA5E9,#67E8F9);animation:nxload 1.45s ease-in-out infinite;}
@keyframes nxspin {to {transform:rotate(360deg)}}
@keyframes nxload {0%{transform:translateX(-110%)}100%{transform:translateX(370%)}}
[data-testid="stStatusWidget"] {background:#101c2d!important;border:1px solid #2a3c55!important;border-radius:10px!important;}
[data-testid="stAlert"] {border-radius:10px!important;}

@media(max-width:1100px){
 .block-container{padding:1.35rem 1.2rem 2rem}
 .nx-kpi{min-height:142px;height:142px}
 .nx-kpi-value{font-size:1.52rem}
}
@media(max-width:900px){
 .block-container{padding:1rem .85rem 1.8rem}
 .nx-page-title{font-size:1.3rem}
 .nx-kpi{min-height:132px;height:132px;padding:13px}
 .nx-kpi-value{font-size:1.4rem}
 .nx-updated{text-align:left;white-space:normal}
 .nx-loader-panel{padding:32px 20px}
}
/* NEXORA v11.1 — cohesive visual system and motion polish */
:root {
 --bg:#070D18; --sidebar:#0A1424; --surface:#101C2D; --surface2:#14243A;
 --surface3:#1B304B; --border:rgba(148,177,209,.16);
 --text:#F4F8FD; --text2:#C5D3E3; --muted:#8296AE;
 --cyan:#55D6F5; --blue:#6C9DFF; --green:#4ADEB5;
 --shadow:0 16px 42px rgba(0,0,0,.24);
}
.stApp, [data-testid="stAppViewContainer"] {
 background:
  radial-gradient(ellipse at 78% -12%,rgba(38,115,178,.16),transparent 36%),
  radial-gradient(ellipse at 4% 32%,rgba(23,75,121,.10),transparent 34%),
  var(--bg)!important;
}
.block-container {max-width:1540px!important;padding:2.1rem clamp(1rem,2.6vw,2.6rem) 3rem!important;}
[data-testid="stHeader"] {background:rgba(7,13,24,.72)!important;backdrop-filter:blur(16px)!important;}
[data-testid="stSidebar"] {
 background:linear-gradient(180deg,#0B1729 0%,#091321 100%)!important;
 border-right:1px solid rgba(120,163,205,.16)!important;
 box-shadow:12px 0 38px rgba(0,0,0,.12)!important;
}
[data-testid="stSidebar"] > div:first-child {padding:1.35rem .85rem!important;}
.nx-brand {font-size:1.62rem!important;letter-spacing:.19em!important;}
.nx-brand-sub {letter-spacing:.19em!important;color:#829CB8!important;}
.nx-side-label {margin:18px 10px 9px!important;color:#6F8BA9!important;}
[data-testid="stSidebar"] .stButton>button {
 min-height:2.85rem!important;padding:.55rem .85rem!important;border-radius:11px!important;
 color:#AFC2D8!important;font-weight:600!important;
 transition:all .22s cubic-bezier(.2,.8,.2,1)!important;
}
[data-testid="stSidebar"] .stButton>button:hover {
 background:linear-gradient(100deg,rgba(50,119,174,.20),rgba(36,73,111,.12))!important;
 border-color:rgba(91,180,235,.25)!important;transform:translateX(3px)!important;color:#F2F8FF!important;
}
[data-testid="stSidebar"] .stButton>button[kind="primary"] {
 background:linear-gradient(105deg,rgba(24,112,166,.34),rgba(31,71,112,.25))!important;
 border:1px solid rgba(75,185,237,.36)!important;color:#E7F7FF!important;
 box-shadow:inset 3px 0 0 #45C7F2,0 6px 18px rgba(0,0,0,.12)!important;
}
h1,h2,h3,h4 {letter-spacing:-.035em!important;}
h1 {font-size:clamp(1.7rem,2.5vw,2.25rem)!important;}
h2 {font-size:1.38rem!important;margin-top:1.65rem!important;}
h3 {font-size:1.08rem!important;}
.nx-topline {border-bottom:1px solid rgba(148,177,209,.14)!important;padding-bottom:18px!important;margin-bottom:24px!important;}
.nx-page-title {font-size:clamp(1.55rem,2.2vw,2rem)!important;letter-spacing:-.045em!important;}
.nx-kpi {
 position:relative;overflow:hidden;
 background:linear-gradient(145deg,rgba(24,43,67,.96),rgba(13,25,42,.98))!important;
 border:1px solid rgba(130,169,208,.20)!important;border-radius:17px!important;
 padding:18px 19px!important;min-height:164px!important;height:164px!important;
 box-shadow:0 12px 30px rgba(0,0,0,.19),inset 0 1px 0 rgba(255,255,255,.035)!important;
 transition:transform .24s cubic-bezier(.2,.8,.2,1),border-color .24s ease,box-shadow .24s ease!important;
}
.nx-kpi:before {
 content:"";position:absolute;inset:0 auto 0 0;width:3px;
 background:linear-gradient(180deg,#5DE0F5,#568BFF);opacity:.72;
}
.nx-kpi:after {
 content:"";position:absolute;width:150px;height:150px;right:-78px;top:-90px;border-radius:50%;
 background:rgba(62,164,224,.10);filter:blur(2px);pointer-events:none;
}
.nx-kpi:hover {
 transform:translateY(-4px)!important;border-color:rgba(82,196,239,.43)!important;
 box-shadow:0 19px 38px rgba(0,0,0,.28),0 0 0 1px rgba(72,177,224,.06)!important;
}
.nx-kpi-label {font-size:.73rem!important;letter-spacing:.045em!important;text-transform:uppercase;color:#9EB4CC!important;}
.nx-kpi-value {font-size:clamp(1.65rem,2vw,2.05rem)!important;letter-spacing:-.055em!important;margin:13px 0 8px!important;}
.nx-card {
 background:linear-gradient(145deg,rgba(17,31,50,.94),rgba(12,23,39,.98))!important;
 border:1px solid rgba(130,169,208,.17)!important;border-radius:17px!important;
 padding:18px!important;box-shadow:0 12px 32px rgba(0,0,0,.17)!important;
 transition:border-color .2s ease,transform .2s ease,box-shadow .2s ease!important;
}
.nx-card:hover {border-color:rgba(83,177,224,.28)!important;box-shadow:0 16px 38px rgba(0,0,0,.22)!important;}
.nx-card-title {font-size:1.02rem!important;letter-spacing:-.02em!important;}
.nx-card-sub {color:#8198B2!important;line-height:1.5!important;}
[data-testid="stPlotlyChart"] {padding:8px 0 2px!important;}
[data-testid="stMetric"] {
 background:linear-gradient(145deg,rgba(24,43,67,.96),rgba(13,25,42,.98))!important;
 border:1px solid rgba(130,169,208,.18)!important;border-radius:15px!important;
 padding:16px!important;box-shadow:0 10px 26px rgba(0,0,0,.16)!important;
 transition:transform .2s ease,border-color .2s ease!important;
}
[data-testid="stMetric"]:hover {transform:translateY(-2px);border-color:rgba(82,196,239,.35)!important;}
.stButton>button,.stDownloadButton>button,[data-testid="stPopover"] button {
 border-radius:11px!important;transition:all .2s cubic-bezier(.2,.8,.2,1)!important;
}
[data-testid="stDataFrame"],[data-testid="stTable"] {
 border:1px solid rgba(130,169,208,.18)!important;border-radius:13px!important;overflow:hidden!important;
}
[data-testid="stExpander"] {
 background:rgba(15,28,46,.72)!important;border:1px solid rgba(130,169,208,.17)!important;border-radius:13px!important;
}
[data-testid="stAlert"] {border-radius:12px!important;}
[data-testid="stSidebarCollapseButton"],[data-testid="stSidebarCollapsedControl"] {z-index:100000!important;}
/* Native browser title popups on KPI cards are intentionally removed. */
.nx-kpi[title]:hover:after {display:none!important;}
@media(max-width:900px) {
 .block-container {padding:1.2rem .85rem 2rem!important;}
 .nx-kpi {min-height:145px!important;height:145px!important;padding:15px!important;}
}

/* NEXORA v11.2 layout corrections: header actions, navigation and charts */
[data-testid="stHeader"] {height:0!important;min-height:0!important;background:transparent!important;overflow:visible!important;position:relative!important;z-index:10000!important;}
[data-testid="stAppViewContainer"] > .main > .block-container {
 padding-top:1.35rem!important; max-width:1600px!important;
}
.nx-topline {position:relative!important;z-index:1!important;}
.nx-breadcrumb {font-size:.66rem!important;letter-spacing:.11em!important;color:#7F9AB7!important;}
.nx-breadcrumb span {color:#405873!important;padding:0 .25rem;}
.nx-page-title {line-height:1.15!important;margin:7px 0 5px!important;}
.nx-updated {font-size:.68rem!important;color:#7189A5!important;text-align:left!important;margin-top:9px!important;}
[data-testid="stPopover"] > button, [data-testid="stPopover"] button {
 min-height:2.7rem!important;white-space:nowrap!important;
}
[data-testid="stPopoverBody"] {min-width:230px!important;background:#101C2D!important;border:1px solid rgba(130,169,208,.22)!important;border-radius:13px!important;}
[data-testid="stPlotlyChart"] {width:100%!important;min-width:0!important;overflow:visible!important;margin:0!important;}
[data-testid="stPlotlyChart"] > div {width:100%!important;min-width:0!important;}
[data-testid="stPlotlyChart"] .js-plotly-plot, [data-testid="stPlotlyChart"] .plot-container,
[data-testid="stPlotlyChart"] .svg-container {max-width:100%!important;}
.nx-card-title {margin-top:3px!important;}
[data-testid="stSidebar"] [data-testid="stRadio"] > label {display:none!important;}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {gap:7px!important;}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label {
 display:flex!important;align-items:center!important;gap:11px!important;
 min-height:45px!important;padding:0 13px!important;margin:0!important;
 border:1px solid transparent!important;border-radius:11px!important;
 background:transparent!important;color:#AFC2D8!important;
 transition:all .18s ease!important;cursor:pointer!important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label:hover {
 background:rgba(47,105,157,.17)!important;border-color:rgba(91,180,235,.20)!important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label:has(input:checked) {
 background:linear-gradient(100deg,rgba(23,117,169,.28),rgba(35,67,105,.20))!important;
 border-color:rgba(80,188,235,.32)!important;color:#F0FAFF!important;
 box-shadow:inset 3px 0 0 #55D6F5!important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label > div:first-child {
 display:none!important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label p {
 color:inherit!important;font-size:.84rem!important;font-weight:650!important;margin:0!important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] > label:has(input:checked) p {color:#F0FAFF!important;}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] input {display:none!important;}
[data-testid="stSidebar"] .nx-side-label {font-size:.65rem!important;letter-spacing:.16em!important;margin:18px 8px 10px!important;}
@media(max-width:1050px) {
 .block-container {padding-left:1rem!important;padding-right:1rem!important;}
 [data-testid="stPlotlyChart"] {overflow-x:auto!important;}
}
@media(max-width:720px) {
 .nx-page-title {font-size:1.45rem!important;}
 .nx-updated {margin-top:5px!important;}
}

@media(prefers-reduced-motion:reduce){
 *,*::before,*::after{scroll-behavior:auto!important;animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important}
}
[data-testid="stMetric"]{
 background:linear-gradient(145deg,#142238,#101b2b);
 border:1px solid var(--border);border-radius:12px;padding:12px 14px;
}
[data-testid="stMetricLabel"]{color:var(--muted)!important;font-weight:650}
[data-testid="stMetricValue"]{color:#F8FAFC!important;font-variant-numeric:tabular-nums}
[data-testid="stDataFrame"]{background:var(--surface)!important}

</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# ------------------------------
# Plotly theme and reusable helpers
# ------------------------------
STAGE_COLORS = {
    "Prospecting": "#60A5FA", "Engaging": "#FBBF24",
    "Won": "#34D399", "Lost": "#FB7185",
}


def style_fig(fig, height=320):
    fig.update_layout(
        template="plotly_dark", height=height,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Arial, sans-serif", color="#CBD5E1", size=12),
        margin=dict(l=18, r=26, t=18, b=58), title=None, autosize=True,
        legend=dict(orientation="h", y=-0.30, x=0, xanchor="left", yanchor="top",
                    font=dict(color="#CBD5E1", size=10), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#0F172A", bordercolor="#334155", font=dict(color="#F8FAFC")),
        uniformtext_minsize=10, uniformtext_mode="hide",
    )
    fig.update_xaxes(gridcolor="rgba(148,163,184,.12)", zeroline=False, color="#CBD5E1", automargin=True)
    fig.update_yaxes(gridcolor="rgba(148,163,184,.12)", zeroline=False, color="#CBD5E1", automargin=True)
    return fig


def display_value(value, fallback=UNASSIGNED):
    """Render missing scalar values consistently in detail views."""
    try:
        return fallback if pd.isna(value) else str(value)
    except (TypeError, ValueError):
        return str(value)


def money_compact(value, symbol="Unspecified"):
    if pd.isna(value):
        return "—"
    value = float(value)
    prefix = {"₹": "₹", "$": "$", "€": "€", "£": "£"}.get(symbol, "")
    if abs(value) >= 1_000_000:
        return f"{prefix}{value/1_000_000:.2f}M"
    if abs(value) >= 1_000:
        return f"{prefix}{value/1_000:.1f}K"
    return f"{prefix}{value:,.0f}"


def kpi_card(title, value, delta=None, delta_type="neutral", tooltip="", sparkline_data=None):
    delta_html = ""
    if delta and delta_type in {"positive", "negative", "neutral"}:
        safe_delta = html.escape(str(delta))
        delta_html = f'<span class="nx-delta nx-{delta_type}">{safe_delta}</span>'
    vals = pd.to_numeric(pd.Series(sparkline_data or []), errors="coerce").dropna().tolist()
    spark = '<div class="nx-spark" aria-hidden="true"></div>'
    if len(vals) >= 2:
        lo, hi = min(vals), max(vals)
        span = hi - lo or 1
        coords = [f"{2+i*96/(len(vals)-1):.1f},{23-((v-lo)/span)*19:.1f}" for i, v in enumerate(vals)]
        spark = (
            '<svg class="nx-spark" viewBox="0 0 100 27" preserveAspectRatio="none" role="img" '
            f'aria-label="{html.escape(str(title))} monthly trend"><polyline points="{" ".join(coords)}" '
            'fill="none" stroke="#38BDF8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
        )
    st.markdown(
        f'<div class="nx-kpi" aria-label="{html.escape(str(title), quote=True)}">'
        f'<div class="nx-kpi-label">{html.escape(str(title))}</div>'
        f'<div class="nx-kpi-value">{html.escape(str(value))}</div>{delta_html}{spark}</div>',
        unsafe_allow_html=True,
    )



def show_chart(title, subtitle, fig, height=320):
    st.markdown(f'<div class="nx-card-title">{html.escape(title)}</div><div class="nx-card-sub">{html.escape(subtitle)}</div>', unsafe_allow_html=True)
    st.plotly_chart(
        style_fig(fig, height), use_container_width=True,
        config={"displayModeBar": False, "displaylogo": False, "responsive": True},
    )

# ------------------------------
# Database access
# ------------------------------
@st.cache_data(ttl=300, show_spinner=False)
def load_data(db_url):
    sql = """
    SELECT so.opportunity_id, so.sales_agent, so.product, so.account, so.deal_stage,
           so.engage_date, so.close_date, so.close_value,
           team.manager, team.regional_office,
           acc.sector, acc.office_location, prod.series, prod.sales_price
    FROM sales_opportunities so
    LEFT JOIN sales_teams team ON so.sales_agent = team.sales_agent
    LEFT JOIN accounts acc ON so.account = acc.account
    LEFT JOIN products prod ON so.product = prod.product
    ORDER BY so.opportunity_id;
    """
    # Read-only SELECT only. Existing Neon schema and records are never modified.
    with psycopg.connect(db_url, connect_timeout=15) as conn:
        df = pd.read_sql_query(sql, conn)
    for c in ["engage_date", "close_date"]:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    for c in ["close_value", "sales_price"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["sector_display"] = df["sector"].fillna(UNASSIGNED)
    df["effective_date"] = df["close_date"].fillna(df["engage_date"])
    return df


def get_secret_value(key):
    value = os.getenv(key)
    if value:
        return value
    try:
        return st.secrets.get(key)
    except Exception:
        return None


db_url = get_secret_value("DATABASE_URL")
if not db_url:
    st.error("NEXORA cannot connect because DATABASE_URL is not configured.")
    st.markdown("Add DATABASE_URL to your local **.env** file or your deployment platform's **Streamlit Secrets**.")
    st.stop()

loading_slot = st.empty()
loading_slot.markdown(
    '<div class="nx-loader-wrap"><div class="nx-loader-panel">'
    '<div class="nx-loader-brand">NEX<span>O</span>RA</div>'
    '<div class="nx-loader-sub">Revenue Intelligence Workspace</div>'
    '<div class="nx-loader-ring"></div>'
    '<div class="nx-loader-title">Preparing your workspace</div>'
    '<div class="nx-loader-copy">Securely loading historical CRM data and analytics…</div>'
    '<div class="nx-loader-track"></div></div></div>',
    unsafe_allow_html=True,
)
try:
    data = load_data(db_url)
except Exception as exc:
    loading_slot.empty()
    st.error("NEXORA could not load the database. Your database and records have not been changed.")
    st.caption("Check the configured DATABASE_URL, Neon availability and Streamlit app logs. Credentials are not displayed here.")
    with st.expander("Diagnostic information"):
        st.code(f"Error type: {type(exc).__name__}")
        st.caption("For the full traceback, open Manage app → Logs in Streamlit Community Cloud.")
    if st.button("Retry connection", type="primary", icon=":material/refresh:"):
        load_data.clear()
        st.rerun()
    st.stop()
loading_slot.empty()
if data.empty:
    st.warning("The database connection succeeded, but no sales opportunities were returned.")
    st.stop()

# ------------------------------
# Sidebar navigation and filters
# ------------------------------
if "nx_page" not in st.session_state:
    st.session_state["nx_page"] = "Overview"

st.sidebar.markdown(
    '<p class="nx-brand">NEX<span>O</span>RA</p><p class="nx-brand-sub">Revenue Intelligence</p>',
    unsafe_allow_html=True,
)
st.sidebar.caption("Historical CRM analytics workspace")
st.sidebar.divider()
st.sidebar.markdown('<div class="nx-side-label">WORKSPACE</div>', unsafe_allow_html=True)
nav_items = ["Overview", "Sales Team", "Product & Accounts", "Opportunity Explorer", "AI Insights"]
page = st.sidebar.radio(
    "Workspace navigation", nav_items,
    index=nav_items.index(st.session_state["nx_page"]) if st.session_state["nx_page"] in nav_items else 0,
    key="nx_workspace_navigation", label_visibility="collapsed",
)
st.session_state["nx_page"] = page

st.sidebar.divider()
st.sidebar.markdown('<div class="nx-side-label">Global filters</div>', unsafe_allow_html=True)
st.sidebar.caption("Selections apply across every workspace.")
def filter_options(series):
    values = series.astype("string").fillna(UNASSIGNED).astype(str).unique().tolist()
    return sorted(values, key=lambda value: (value == UNASSIGNED, value.casefold()))


regions = filter_options(data["regional_office"])
managers = filter_options(data["manager"])
agents = filter_options(data["sales_agent"])
products = filter_options(data["product"])
sectors = filter_options(data["sector_display"])
stage_values = set(data["deal_stage"].dropna().astype(str).unique())
stages = [s for s in ["Prospecting", "Engaging", "Won", "Lost"] if s in stage_values]
if data["deal_stage"].isna().any():
    stages.append(UNASSIGNED)


def select_all_callback(key, options):
    st.session_state[key] = list(options)


def clear_filter_callback(key):
    st.session_state[key] = []


def filter_widget(label, options, key):
    if key not in st.session_state:
        st.session_state[key] = list(options)
    selected_now = st.session_state.get(key, list(options))
    count = len(selected_now)
    with st.sidebar.expander(f"{label}  ·  {count}/{len(options)}", expanded=False):
        c1, c2 = st.columns(2)
        c1.button("Select all", key=f"{key}_all_btn", on_click=select_all_callback, args=(key, options), use_container_width=True)
        c2.button("Clear", key=f"{key}_clear_btn", on_click=clear_filter_callback, args=(key,), use_container_width=True)
        st.multiselect(label, options, key=key, label_visibility="collapsed", placeholder=f"Choose {label.lower()}...")
    return st.session_state.get(key, [])

selected_regions = filter_widget("Region", regions, "nx_regions")
selected_managers = filter_widget("Manager", managers, "nx_managers")
selected_agents = filter_widget("Sales representative", agents, "nx_agents")
selected_products = filter_widget("Product", products, "nx_products")
selected_sectors = filter_widget("Customer sector", sectors, "nx_sectors")
selected_stages = filter_widget("Deal stage", stages, "nx_stages")

all_dates = data["effective_date"].dropna()
if not all_dates.empty:
    min_date, max_date = all_dates.min().date(), all_dates.max().date()
    if "nx_date_range" not in st.session_state:
        st.session_state["nx_date_range"] = (min_date, max_date)
    with st.sidebar.expander("Date range", expanded=False):
        date_range = st.date_input(
            "Opportunity date", min_value=min_date, max_value=max_date,
            key="nx_date_range", format="YYYY-MM-DD",
        )
else:
    date_range = ()

currency_symbol = st.sidebar.selectbox("Revenue display unit", ["Unspecified", "₹", "$", "€", "£"], index=0, help="Only select a symbol if you have independently verified the source dataset currency.")
if st.sidebar.button("Reset all filters", icon=":material/restart_alt:", use_container_width=True):
    for key in ["nx_regions", "nx_managers", "nx_agents", "nx_products", "nx_sectors", "nx_stages"]:
        st.session_state[key] = {"nx_regions": regions, "nx_managers": managers, "nx_agents": agents, "nx_products": products, "nx_sectors": sectors, "nx_stages": stages}[key]
    if not all_dates.empty:
        st.session_state["nx_date_range"] = (min_date, max_date)
    st.rerun()

# ------------------------------
# Apply global filters
# ------------------------------
base_filter = (
    data["regional_office"].astype("string").fillna(UNASSIGNED).isin(selected_regions)
    & data["manager"].astype("string").fillna(UNASSIGNED).isin(selected_managers)
    & data["sales_agent"].astype("string").fillna(UNASSIGNED).isin(selected_agents)
    & data["product"].astype("string").fillna(UNASSIGNED).isin(selected_products)
    & data["sector_display"].astype("string").fillna(UNASSIGNED).isin(selected_sectors)
    & data["deal_stage"].astype("string").fillna(UNASSIGNED).isin(selected_stages)
)
filtered = data.loc[base_filter].copy()
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    d0, d1 = date_range
    dates = filtered["effective_date"]
    full_date_selection = (not all_dates.empty and d0 == min_date and d1 == max_date)
    in_range = dates.notna() & dates.dt.date.ge(d0) & dates.dt.date.le(d1)
    # Undated rows remain visible in the all-date view, never in a narrowed period.
    filtered = filtered.loc[in_range | (dates.isna() & full_date_selection)].copy()
else:
    d0 = min_date if not all_dates.empty else None
    d1 = max_date if not all_dates.empty else None

# Previous comparable window, same categorical filters
previous = pd.DataFrame()
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    days = max((d1 - d0).days + 1, 1)
    p0, p1 = d0 - timedelta(days=days), d0 - timedelta(days=1)
    base = data.loc[base_filter].copy()
    bd = base["effective_date"]
    previous = base.loc[bd.notna() & bd.dt.date.ge(p0) & bd.dt.date.le(p1)].copy()

cur = metrics(filtered)
prev = metrics(previous)

# Monthly sparkline series use the appropriate date basis for each metric.
monthly_total = monthly_series(filtered, "effective_date")
monthly_won = monthly_series(filtered, "effective_date", stage="Won")
monthly_lost = monthly_series(filtered, "effective_date", stage="Lost")
monthly_closed_won = monthly_series(filtered, "close_date", stage="Won")
monthly_closed_lost = monthly_series(filtered, "close_date", stage="Lost")
if not monthly_closed_won.empty or not monthly_closed_lost.empty:
    rate_index = monthly_closed_won.index.union(monthly_closed_lost.index).sort_values()
    closed_won_values = monthly_closed_won.reindex(rate_index, fill_value=0)
    closed_lost_values = monthly_closed_lost.reindex(rate_index, fill_value=0)
    denominator = closed_won_values + closed_lost_values
    monthly_rate = (closed_won_values / denominator.where(denominator.ne(0))) * 100
else:
    monthly_rate = pd.Series(dtype=float)
monthly_revenue = monthly_series(filtered, "close_date", value_col="close_value", stage="Won")

scope_signature = json.dumps({
    "regions": selected_regions, "managers": selected_managers, "agents": selected_agents,
    "products": selected_products, "sectors": selected_sectors, "stages": selected_stages,
    "date_range": [str(x) for x in date_range] if isinstance(date_range, (tuple, list)) else str(date_range),
}, sort_keys=True, default=str)

# ------------------------------
# AI report function (available on Overview and AI Insights)
# ------------------------------
def generate_ai_report(frame):
    api_key = get_secret_value("GEMINI_API_KEY")
    if not api_key:
        st.error("GEMINI_API_KEY is not configured. Add it to your local .env or deployment secrets.")
        return None
    if frame.empty:
        st.warning("No records match the selected filters.")
        return None
    m = metrics(frame)
    region = breakdown(frame, "regional_office")
    product = breakdown(frame, "product")
    manager = breakdown(frame, "manager")
    sector = breakdown(frame, "sector_display")
    cycle = sales_cycle(frame)
    cycle_medians = cycle.groupby("deal_stage")["cycle_days"].median().round(1).to_dict() if not cycle.empty else {}
    account_top5 = concentration(frame, "account", 5)
    product_top3 = concentration(frame, "product", 3)
    rate_text = f"{m['rate']:.2f}%" if m["rate"] is not None else "N/A (no closed deals)"
    avg_text = f"{m['avg']:.2f}" if m["avg"] is not None else "N/A (no won deals)"
    prompt = f"""
You are NEXORA, a careful senior B2B revenue operations analyst. Analyse ONLY the supplied filtered historical CRM records.
FILTER SCOPE: regions={selected_regions}; managers={selected_managers}; representatives={selected_agents}; products={selected_products}; sectors={selected_sectors}; stages={selected_stages}; date_range={date_range}.
KPIs: total opportunities={m['total']}; won={m['won']}; lost={m['lost']}; historical open records={m['open']}; closed-deal win rate={rate_text}; won revenue={m['revenue']:.2f}; average won deal={avg_text}.
SALES CYCLE MEDIANS (days, valid closed records only): {cycle_medians}.
REVENUE CONCENTRATION: top 5 named accounts share={account_top5['share']}; top 3 products share={product_top3['share']}.
REGIONS:
{region.to_string(index=False)}
PRODUCTS:
{product.to_string(index=False)}
MANAGERS:
{manager.to_string(index=False)}
SECTORS:
{sector.to_string(index=False)}
RULES: This is historical 2016–2017 data, not current performance. Distinguish opportunity records from customers. Revenue is not profit. Currency is unconfirmed. Open means historical Prospecting/Engaging records, not open today. Do not infer causes without evidence. Flag small samples and missing data. Do not invent figures or causal claims. State when a comparison is unavailable.
REPORT: Executive summary; KPI analysis; regional/manager observations; product/sector observations; sales-cycle and concentration observations; 3 practical recommendations with evidence, implication, action and measurement; further data required. Concise professional Markdown.
"""
    with st.spinner("NEXORA AI is analysing the selected records…"):
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
    return getattr(response, "text", None)

# ------------------------------
# Header: one title, no duplicate hero
# ------------------------------
head_left, head_right = st.columns([7, 3], gap="medium")
with head_left:
    st.markdown(
        f'<div class="nx-breadcrumb">NEXORA <span> / </span> REVENUE INTELLIGENCE <span> / </span> HISTORICAL CRM</div>'
        f'<div class="nx-page-title">{html.escape(page)}</div>'
        '<div class="nx-subtitle">Historical sales performance, conversion and revenue intelligence.</div>'
        f'<div class="nx-updated">Workspace session · {datetime.now().strftime("%d %b %Y, %H:%M")}</div>',
        unsafe_allow_html=True,
    )
with head_right:
    action_export, action_refresh = st.columns([1.15, 1], gap="small")
    with action_export:
        with st.popover("Export", use_container_width=True, icon=":material/download:"):
            st.download_button(
                "Download CSV", data=filtered.to_csv(index=False).encode("utf-8"),
                file_name="nexora_filtered_sales.csv", mime="text/csv", use_container_width=True,
            )
            try:
                excel_buffer = BytesIO()
                with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
                    filtered.to_excel(writer, index=False, sheet_name="Filtered Opportunities")
                st.download_button(
                    "Download Excel", data=excel_buffer.getvalue(),
                    file_name="nexora_filtered_sales.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            except Exception:
                st.caption("Excel export requires openpyxl. CSV export is available.")
    with action_refresh:
        if st.button("Refresh", icon=":material/refresh:", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

st.markdown(
    '<div class="nx-info">ⓘ Revenue values retain the dataset’s numeric units. The source does not confirm a currency; choose a symbol in the sidebar only if independently verified.</div>',
    unsafe_allow_html=True,
)

# ------------------------------
# KPI row
# ------------------------------
kpi_specs = [
    ("Total Opportunities", f"{cur['total']:,}", delta_text(cur["total"], prev["total"]), monthly_total.tolist(), "Count of filtered opportunity records."),
    ("Won Deals", f"{cur['won']:,}", delta_text(cur["won"], prev["won"]), monthly_won.tolist(), "Opportunities marked Won."),
    ("Lost Deals", f"{cur['lost']:,}", delta_text(cur["lost"], prev["lost"], inverse=True), monthly_lost.tolist(), "Opportunities marked Lost; an increase is adverse."),
    ("Win Rate", f"{cur['rate']:.2f}%" if cur["rate"] is not None else "N/A", delta_text(cur["rate"], prev["rate"], mode="points"), monthly_rate.tolist(), "Won divided by Won plus Lost; N/A when no deals are closed."),
    ("Won Revenue", money_compact(cur["revenue"], currency_symbol), delta_text(cur["revenue"], prev["revenue"]), monthly_revenue.tolist(), "Sum of close_value for Won opportunities; currency unit is unconfirmed."),
]
cols = st.columns(5, gap="small")
for col, (title, value, delta_pair, spark, tip) in zip(cols, kpi_specs):
    delta, dtype = delta_pair
    with col:
        kpi_card(title, value, delta, dtype, tip, spark)
avg_won_label = f"{cur['avg']:,.2f}" if cur["avg"] is not None else "N/A"
st.markdown(
    f'<div class="nx-note">Historical open records: <b>{cur["open"]:,}</b> &nbsp;·&nbsp; '
    f'Average won deal: <b>{avg_won_label}</b> &nbsp;·&nbsp; '
    f'Filtered opportunities: <b>{cur["total"]:,}</b></div>',
    unsafe_allow_html=True,
)

# Empty state without hiding navigation/header
if filtered.empty:
    st.info("No data for these filters. Select a different filter combination or use Reset all filters in the sidebar.")
    st.stop()

# ------------------------------
# Charts
# ------------------------------
def stage_chart(frame):
    order = ["Prospecting", "Engaging", "Won", "Lost"]
    if frame["deal_stage"].isna().any():
        order.append(UNASSIGNED)
    stage_values = frame["deal_stage"].fillna(UNASSIGNED).astype(str)
    counts = stage_values.value_counts().reindex(order, fill_value=0).rename_axis("stage").reset_index(name="count")
    fig = px.bar(
        counts, y="stage", x="count", orientation="h", text="count", color="stage",
        category_orders={"stage": order}, color_discrete_map=STAGE_COLORS,
    )
    fig.update_traces(
        texttemplate="%{x:,}", textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: %{x:,} opportunities<extra></extra>",
    )
    fig.update_layout(showlegend=False, xaxis_title="Opportunity records", yaxis_title="", height=330,
                      margin=dict(l=12, r=42, t=8, b=32), bargap=.32)
    fig.update_xaxes(rangemode="tozero", range=[0, max(int(counts["count"].max() * 1.18), 1)], showline=True, linecolor="#475569")
    fig.update_yaxes(categoryorder="array", categoryarray=order, autorange="reversed")
    return fig


def revenue_trend(frame):
    # Build a complete month calendar before calculating the rolling average.
    dated = frame[frame["close_date"].notna()].copy()
    if dated.empty or not dated["deal_stage"].eq("Won").any():
        return None
    dated["month"] = dated["close_date"].dt.to_period("M").dt.to_timestamp()
    wins = dated[dated["deal_stage"].eq("Won")].copy()
    monthly = wins.groupby("month")["close_value"].sum(min_count=1).fillna(0)
    calendar = pd.date_range(dated["month"].min(), dated["month"].max(), freq="MS")
    monthly = monthly.reindex(calendar, fill_value=0)
    m = monthly.rename_axis("month").reset_index(name="close_value")
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=m["month"], y=m["close_value"], mode="lines+markers", name="Monthly revenue",
        line=dict(color="#38BDF8", width=2.5), marker=dict(size=6, color="#7DD3FC"),
        hovertemplate="%{x|%b %Y}<br>Won revenue: %{y:,.2f}<extra></extra>",
    ))
    rolling = m["close_value"].rolling(3, min_periods=1).mean()
    fig.add_trace(go.Scatter(
        x=m["month"], y=rolling, mode="lines", name="3-month average",
        line=dict(color="#A1A1AA", width=2, dash="dot"),
        hovertemplate="%{x|%b %Y}<br>3-month average: %{y:,.2f}<extra></extra>",
    ))
    fig.update_layout(height=330, yaxis_title="Won revenue", xaxis_title="Close month", margin=dict(l=12,r=12,t=8,b=35))
    fig.update_yaxes(rangemode="tozero", tickformat="~s", zeroline=True, zerolinecolor="#64748B")
    return fig

# ------------------------------
# Overview
# ------------------------------
if page == "Overview":
    st.subheader("Pipeline & Revenue Trends")
    a, b = st.columns(2, gap="large")
    with a:
        show_chart("Opportunity Stage Distribution", "Historical opportunity records by stage", stage_chart(filtered), 330)
    with b:
        trend = revenue_trend(filtered)
        if trend is not None:
            show_chart("Monthly Won Revenue", "Monthly closed revenue with a three-month rolling average", trend, 330)
        else:
            st.markdown('<div class="nx-card"><div class="nx-card-title">Monthly Won Revenue</div><div class="nx-card-sub">No won opportunities with close dates in this filter selection.</div></div>', unsafe_allow_html=True)

    st.subheader("Regional Performance")
    reg = breakdown(filtered, "regional_office").sort_values("won_revenue", ascending=True)
    if not reg.empty:
        fig = px.bar(reg, x="won_revenue", y="regional_office", orientation="h", text="won_revenue")
        fig.update_traces(marker_color="#38BDF8", texttemplate="%{x:,.0f}", textposition="outside", cliponaxis=False,
                          hovertemplate="%{y}<br>Won revenue: %{x:,.2f}<extra></extra>")
        fig.update_layout(showlegend=False, xaxis_title="Won revenue", yaxis_title="", height=260, margin=dict(l=12,r=45,t=8,b=28))
        fig.update_xaxes(rangemode="tozero", range=[0, max(float(reg["won_revenue"].max()) * 1.18, 1)])
        show_chart("Won Revenue by Region", "Sorted ascending · same color represents the same metric", fig, 260)

    st.subheader("Monthly Conversion Trend")
    closed_months = filtered[
        filtered["close_date"].notna() & filtered["deal_stage"].isin(["Won", "Lost"])
    ].copy()
    if not closed_months.empty:
        closed_months["month"] = closed_months["close_date"].dt.to_period("M").dt.to_timestamp()
        pivot = closed_months.pivot_table(
            index="month", columns="deal_stage", values="opportunity_id", aggfunc="count", fill_value=0
        )
        month_calendar = pd.date_range(pivot.index.min(), pivot.index.max(), freq="MS")
        pivot = pivot.reindex(month_calendar, fill_value=0)
        for stage_name in ["Won", "Lost"]:
            if stage_name not in pivot.columns:
                pivot[stage_name] = 0
        denominator = pivot["Won"] + pivot["Lost"]
        pivot["Win rate"] = (pivot["Won"] / denominator.where(denominator.ne(0))) * 100
        conversion_fig = go.Figure()
        conversion_fig.add_trace(go.Scatter(
            x=pivot.index, y=pivot["Win rate"], mode="lines+markers", name="Win rate",
            line=dict(color="#34D399", width=2.5), marker=dict(size=6),
            hovertemplate="%{x|%b %Y}<br>Win rate: %{y:.1f}%<extra></extra>",
        ))
        conversion_fig.update_layout(height=280, yaxis_title="Closed-deal win rate (%)", xaxis_title="Close month")
        conversion_fig.update_yaxes(range=[0, 100], ticksuffix="%")
        show_chart("Monthly Closed-Deal Win Rate", "Won ÷ (Won + Lost), by close month", conversion_fig, 280)
    else:
        st.info("No closed opportunities with close dates are available for the selected filters.")

    st.subheader("Data Coverage & Quality")
    qa, qb, qc, qd = st.columns(4, gap="small")
    qa.metric("Missing account", f"{filtered['account'].isna().sum():,}")
    qb.metric("Missing engagement date", f"{filtered['engage_date'].isna().sum():,}")
    qc.metric("Missing close date", f"{filtered['close_date'].isna().sum():,}")
    qd.metric("Missing won value", f"{filtered.loc[filtered['deal_stage'].eq('Won'), 'close_value'].isna().sum():,}")
    st.caption("Missing values are retained, not imputed. Undated records are included only in the full available date-range view.")

    st.subheader("AI Revenue Analyst")
    st.caption("Generate a report using exactly the records selected by the global filters.")
    if st.button("Generate AI Insights", type="primary", key="overview_ai_button", icon=":material/auto_awesome:"):
        try:
            report = generate_ai_report(filtered)
            if report:
                st.session_state["nx_ai_report"] = report
                st.session_state["nx_ai_scope"] = scope_signature
                st.session_state["nx_ai_source_page"] = "Overview"
                st.success("AI insight report generated for the current filters.")
        except Exception as exc:
            st.error("AI analysis could not be completed. Check that GEMINI_API_KEY is valid and review the Streamlit app logs.")
            with st.expander("AI diagnostic information"):
                st.code(f"Error type: {type(exc).__name__}")
    if st.session_state.get("nx_ai_report") and st.session_state.get("nx_ai_scope") == scope_signature:
        with st.expander("Latest AI insight report · current filters", expanded=True):
            st.markdown(st.session_state["nx_ai_report"])
    elif st.session_state.get("nx_ai_report"):
        st.caption("A previous AI report is saved, but it was generated with different filters. Generate a fresh report for this view.")

# ------------------------------
# Sales Team
# ------------------------------
elif page == "Sales Team":
    st.subheader("Regional & Sales Team Performance")
    team = breakdown(filtered, "sales_agent").merge(
        data[["sales_agent", "manager", "regional_office"]].drop_duplicates(),
        on="sales_agent", how="left",
    )
    a, b = st.columns(2, gap="large")
    with a:
        reg = breakdown(filtered, "regional_office").sort_values("won_revenue", ascending=True)
        if not reg.empty:
            fig = px.bar(reg, x="won_revenue", y="regional_office", orientation="h", text="won_revenue")
            fig.update_traces(marker_color="#38BDF8", texttemplate="%{x:,.0f}", textposition="outside", cliponaxis=False,
                              hovertemplate="%{y}<br>Won revenue: %{x:,.2f}<extra></extra>")
            fig.update_layout(showlegend=False, xaxis_title="Won revenue", yaxis_title="", height=330, margin=dict(l=12,r=40,t=8,b=28))
            fig.update_xaxes(rangemode="tozero")
            show_chart("Regional Revenue", "Won revenue by regional office", fig, 330)
        else:
            st.info("No regional data is available for this selection.")
    with b:
        top = team.sort_values("won_revenue", ascending=False).head(12).sort_values("won_revenue")
        fig = px.bar(top, x="won_revenue", y="sales_agent", orientation="h", color="win_rate",
                     color_continuous_scale=["#FB7185", "#FBBF24", "#34D399"])
        fig.update_layout(showlegend=False, xaxis_title="Won revenue", yaxis_title="", height=430,
                          coloraxis_colorbar_title="Win rate %")
        fig.update_xaxes(rangemode="tozero")
        show_chart("Top Sales Representatives", "Top 12 by won revenue", fig, 430)
    st.subheader("Sales Representative Leaderboard")
    display = team.sort_values("won_revenue", ascending=False).copy()
    display["win_rate"] = display["win_rate"].map(lambda x: f"{x:.2f}%" if pd.notna(x) else "N/A")
    display["won_revenue"] = display["won_revenue"].map(lambda x: f"{x:,.2f}")
    display["avg_won_deal"] = display["avg_won_deal"].map(lambda x: f"{x:,.2f}" if pd.notna(x) else "N/A")
    st.dataframe(display, use_container_width=True, hide_index=True)
    st.download_button("Download team leaderboard CSV", display.to_csv(index=False).encode(), "nexora_team_leaderboard.csv", "text/csv")

# ------------------------------
# Product & Accounts
# ------------------------------
elif page == "Product & Accounts":
    st.subheader("Product Performance")
    product_perf = breakdown(filtered, "product")
    a, b = st.columns(2, gap="large")
    with a:
        pp = product_perf.sort_values("won_revenue", ascending=True)
        fig = px.bar(pp, x="won_revenue", y="product", orientation="h", text="won_revenue")
        fig.update_traces(marker_color="#38BDF8", texttemplate="%{x:,.0f}", textposition="outside", cliponaxis=False,
                          hovertemplate="%{y}<br>Won revenue: %{x:,.2f}<extra></extra>")
        fig.update_layout(showlegend=False, xaxis_title="Won revenue", yaxis_title="", height=390, margin=dict(l=12,r=42,t=8,b=28))
        fig.update_xaxes(rangemode="tozero")
        show_chart("Won Revenue by Product", "Sorted by revenue contribution", fig, 390)
    with b:
        p = product_perf.copy()
        fig = px.scatter(p, x="opportunities", y="win_rate", size="won_revenue", color="product", hover_name="product")
        fig.update_layout(xaxis_title="Opportunities", yaxis_title="Win rate (%)", height=390)
        show_chart("Product Volume vs Win Rate", "Bubble size represents won revenue", fig, 390)
    pdisp = product_perf.copy()
    pdisp["win_rate"] = pdisp["win_rate"].map(lambda x: f"{x:.2f}%" if pd.notna(x) else "N/A")
    pdisp["won_revenue"] = pdisp["won_revenue"].map(lambda x: f"{x:,.2f}")
    pdisp["avg_won_deal"] = pdisp["avg_won_deal"].map(lambda x: f"{x:,.2f}" if pd.notna(x) else "N/A")
    st.dataframe(pdisp, use_container_width=True, hide_index=True)
    st.subheader("Account Intelligence")
    accounts = breakdown(filtered.dropna(subset=["account"]), "account").merge(
        data[["account", "sector"]].drop_duplicates(), on="account", how="left")
    adisp = accounts.sort_values("won_revenue", ascending=False).head(25).copy()
    adisp["win_rate"] = adisp["win_rate"].map(lambda x: f"{x:.2f}%" if pd.notna(x) else "N/A")
    adisp["won_revenue"] = adisp["won_revenue"].map(lambda x: f"{x:,.2f}")
    adisp["avg_won_deal"] = adisp["avg_won_deal"].map(lambda x: f"{x:,.2f}" if pd.notna(x) else "N/A")
    st.dataframe(adisp, use_container_width=True, hide_index=True)

# ------------------------------
# Opportunity Explorer
# ------------------------------
elif page == "Opportunity Explorer":
    st.subheader("Search and inspect historical opportunities")
    q = st.text_input("Search by opportunity ID, account, product, representative or manager", placeholder="Type to search...")
    exp = filtered.copy()
    if q.strip():
        search_cols = ["opportunity_id", "account", "product", "sales_agent", "manager", "regional_office"]
        mask = pd.Series(False, index=exp.index)
        for c in search_cols:
            mask |= exp[c].fillna("").astype(str).str.contains(q.strip(), case=False, regex=False)
        exp = exp[mask]
    cols = ["opportunity_id", "account", "sector_display", "product", "sales_agent", "manager", "regional_office", "deal_stage", "engage_date", "close_date", "close_value"]
    st.caption(f"{len(exp):,} matching opportunities · {len(filtered):,} after global filters")
    st.dataframe(exp[cols].sort_values("close_date", ascending=False, na_position="last"), use_container_width=True, hide_index=True, height=440)
    st.download_button("Download search results CSV", exp[cols].to_csv(index=False).encode(), "nexora_opportunity_results.csv", "text/csv")
    if not exp.empty:
        selected_id = st.selectbox("Open opportunity details", exp["opportunity_id"].astype(str).tolist())
        record = exp.loc[exp["opportunity_id"].astype(str).eq(selected_id)].iloc[0]
        with st.expander(f"Opportunity detail · {selected_id}", expanded=True):
            d1, d2, d3 = st.columns(3)
            d1.write(f"**Account:** {display_value(record['account'])}")
            d2.write(f"**Product:** {display_value(record['product'])}")
            d3.write(f"**Stage:** {display_value(record['deal_stage'])}")
            d1.write(f"**Representative:** {display_value(record['sales_agent'])}")
            d2.write(f"**Manager:** {display_value(record['manager'])}")
            d3.write(f"**Region:** {display_value(record['regional_office'])}")
            d1.write(f"**Sector:** {display_value(record['sector_display'])}")
            d2.write(f"**Close date:** {record['close_date'].date() if pd.notna(record['close_date']) else 'Not recorded'}")
            d3.write(f"**Close value:** {record['close_value']:,.2f}" if pd.notna(record["close_value"]) else "**Close value:** Not recorded")

# ------------------------------
# AI Insights
# ------------------------------
elif page == "AI Insights":
    st.subheader("NEXORA AI Revenue Analyst")
    st.write("Generate evidence-based insights from the exact records selected by your global filters.")
    with st.expander("Review analysis scope", expanded=False):
        st.write(f"**Selected opportunities:** {len(filtered):,}")
        st.write(f"**Regions:** {', '.join(selected_regions) or 'None'}")
        st.write(f"**Managers:** {', '.join(selected_managers) or 'None'}")
        st.write(f"**Products:** {', '.join(selected_products) or 'None'}")
        st.write(f"**Sectors:** {', '.join(selected_sectors) or 'None'}")
        st.write(f"**Stages:** {', '.join(selected_stages) or 'None'}")
        st.write(f"**Date range:** {date_range}")
    if st.button("Generate AI Insights for Selected Filters", type="primary", key="ai_page_button", icon=":material/auto_awesome:", use_container_width=True):
        try:
            report = generate_ai_report(filtered)
            if report:
                st.session_state["nx_ai_report"] = report
                st.session_state["nx_ai_scope"] = scope_signature
                st.success(f"AI report generated for {len(filtered):,} filtered opportunities.")
        except Exception as exc:
            st.error("AI analysis could not be completed. Check that GEMINI_API_KEY is valid and review the Streamlit app logs.")
            with st.expander("AI diagnostic information"):
                st.code(f"Error type: {type(exc).__name__}")
    if st.session_state.get("nx_ai_report") and st.session_state.get("nx_ai_scope") == scope_signature:
        st.markdown("### Latest AI analysis · current filters")
        st.markdown(st.session_state["nx_ai_report"])
    elif st.session_state.get("nx_ai_report"):
        st.info("The saved report belongs to a different filter selection. Generate a new report to avoid mixing scopes.")

# ------------------------------
# Advanced revenue analytics (keeps the current enterprise UI)
# ------------------------------
if page in ["Overview", "Sales Team", "Product & Accounts"] and not filtered.empty:
    st.divider()
    st.subheader("Sales Cycle Analysis")
    cycle = sales_cycle(filtered)
    if cycle.empty:
        st.info("No closed opportunities have both valid engagement and close dates in this selection.")
    else:
        med = cycle["cycle_days"].median()
        avg = cycle["cycle_days"].mean()
        won_cycle = cycle.loc[cycle["deal_stage"].eq("Won"), "cycle_days"]
        lost_cycle = cycle.loc[cycle["deal_stage"].eq("Lost"), "cycle_days"]
        c1, c2, c3, c4, c5 = st.columns(5, gap="small")
        with c1: kpi_card("Median Sales Cycle", f"{med:.0f} days", tooltip="Median days from engagement to close for valid closed records.")
        with c2: kpi_card("Average Sales Cycle", f"{avg:.1f} days", tooltip="Average days from engagement to close for valid closed records.")
        with c3: kpi_card("Won Median Cycle", f"{won_cycle.median():.0f} days" if not won_cycle.empty else "N/A", tooltip="Median cycle for Won records only.")
        with c4: kpi_card("Lost Median Cycle", f"{lost_cycle.median():.0f} days" if not lost_cycle.empty else "N/A", tooltip="Median cycle for Lost records only.")
        with c5: kpi_card("Valid Closed Records", f"{len(cycle):,}", tooltip="Closed records with both dates present and valid sequence.")
        c_left, c_right = st.columns(2, gap="large")
        with c_left:
            cycle_summary = cycle.groupby("deal_stage", as_index=False)["cycle_days"].median()
            cycle_fig = px.bar(cycle_summary, x="deal_stage", y="cycle_days", color="deal_stage",
                               color_discrete_map={"Won": "#34D399", "Lost": "#FB7185"}, text_auto=".0f")
            cycle_fig.update_layout(showlegend=False, xaxis_title="Outcome", yaxis_title="Median days", height=300)
            show_chart("Median Cycle by Outcome", "Valid closed records only", cycle_fig, 300)
        with c_right:
            cycle_box = px.box(cycle, x="deal_stage", y="cycle_days", color="deal_stage", points="outliers",
                               color_discrete_map={"Won": "#34D399", "Lost": "#FB7185"})
            cycle_box.update_layout(showlegend=False, xaxis_title="Outcome", yaxis_title="Days", height=300)
            show_chart("Sales Cycle Distribution", "Spread of days from engagement to close", cycle_box, 300)
        if len(cycle) < 30:
            st.caption("Small sample: interpret the cycle comparison cautiously.")
    st.caption("Sales cycle excludes open records, missing dates and close dates earlier than engagement dates.")

    st.divider()
    st.subheader("Revenue Concentration")
    account_conc = breakdown(filtered.dropna(subset=["account"]), "account")
    product_conc = breakdown(filtered.dropna(subset=["product"]), "product")
    rep_conc = breakdown(filtered.dropna(subset=["sales_agent"]), "sales_agent")
    def top_share(frame, n):
        total_value = float(frame["won_revenue"].sum()) if not frame.empty else 0.0
        top_value = float(frame.sort_values("won_revenue", ascending=False).head(n)["won_revenue"].sum()) if not frame.empty else 0.0
        share = (top_value / total_value * 100) if total_value > 0 else None
        return share, top_value, total_value
    conc_cols = st.columns(3, gap="small")
    for col, label, frame, n in [
        (conc_cols[0], "Top 5 Accounts", account_conc, 5),
        (conc_cols[1], "Top 3 Products", product_conc, 3),
        (conc_cols[2], "Top 5 Representatives", rep_conc, 5),
    ]:
        share, top_value, total_value = top_share(frame, n)
        with col:
            kpi_card(label, f"{share:.1f}%" if share is not None else "N/A",
                     f"{money_compact(top_value, currency_symbol)} of {money_compact(total_value, currency_symbol)}",
                     tooltip=f"Share of selected-scope won revenue attributed to the top {n} entities.")
    st.caption("Concentration is descriptive; it does not establish dependency or commercial risk on its own. Unassigned accounts are excluded from account concentration.")

# ------------------------------
# Footer
# ------------------------------
st.markdown(
    '<div class="nx-footer">NEXORA Revenue Intelligence · v11.0 · Source: historical CRM sales opportunities dataset · '
    'Independent portfolio project; historical records are not live company performance.</div>',
    unsafe_allow_html=True,
)
