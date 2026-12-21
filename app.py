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
    initial_sidebar_state="collapsed",
)

# ------------------------------
# Design system / CSS
# ------------------------------
CSS = r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Instrument+Serif:ital@0;1&family=Inter:wght@400;500;600;650;700;750;800&display=swap');
:root{
 --paper:#F7F6F2;--white:#FFFFFF;--ink:#141413;--muted:#5C5B57;--line:#E5E3DC;
 --green:#1B4332;--green-soft:#E8F3EE;--red:#B84A39;--red-soft:#FCEEEB;
 --ochre:#B45309;--mono:'IBM Plex Mono',monospace;--serif:'Instrument Serif',Georgia,serif;
}
html,body,.stApp,[data-testid="stAppViewContainer"]{
 background-color:var(--paper)!important;color:var(--ink)!important;
 font-family:Inter,Arial,sans-serif!important;
}
[data-testid="stAppViewContainer"]{
 background-image:radial-gradient(#D6D3CD .65px,transparent .65px)!important;
 background-size:24px 24px!important;
}
*,*:before,*:after{box-sizing:border-box}
.block-container{max-width:1380px!important;padding:1.5rem clamp(1rem,3vw,2.8rem) 3rem!important}
h1,h2,h3,h4{color:var(--ink)!important;letter-spacing:-.025em!important}
h1,.nx-page-title{font-family:var(--serif),Georgia,serif!important;font-weight:400!important;letter-spacing:-.025em!important}
h1{font-size:2.25rem!important}
h2{font-size:1.35rem!important;font-weight:650!important;margin-top:1.5rem!important}
h3{font-size:1.02rem!important;font-weight:650!important}
p,li,label,[data-testid="stMarkdownContainer"]{color:var(--ink)}
[data-testid="stCaptionContainer"],.stCaption{color:var(--muted)!important}
hr{border-color:var(--line)!important}
[data-testid="stSidebar"]{display:none!important}
header[data-testid="stHeader"],[data-testid="stHeader"]{display:none!important;height:0!important;visibility:hidden!important}
#MainMenu,footer{visibility:hidden!important}
.nx-navbar{display:flex;align-items:center;gap:18px;padding:0 0 13px;border-bottom:1px solid var(--line);margin-bottom:22px}
.nx-brand{font-size:1.12rem;font-weight:800;letter-spacing:.18em;color:var(--ink)!important;white-space:nowrap}
.nx-brand span{color:var(--green)!important}
.nx-brand-sub{font:500 .58rem var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)!important;margin-top:2px}
.nx-page-title{font-size:clamp(2rem,3vw,2.75rem);line-height:1.05;color:var(--ink)!important;margin:8px 0 4px}
.nx-subtitle{font-size:.84rem;color:var(--muted)!important}
.nx-updated{font: .64rem var(--mono);color:var(--muted)!important;margin-top:7px}
.nx-filterbar{background:rgba(255,255,255,.86);border:1px solid var(--line);border-radius:6px;padding:12px 14px;margin:0 0 20px}
.nx-filter-label{font:600 .62rem var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--muted)!important;margin-bottom:7px}
.nx-card-title{font-size:.91rem;font-weight:700;color:var(--ink)!important;margin:2px 0 4px}
.nx-card-sub{font-size:.7rem;color:var(--muted)!important;margin:0 0 8px;line-height:1.45}
.nx-kpi{position:relative;background:var(--white)!important;border:1px solid var(--line)!important;border-radius:6px!important;padding:15px 16px!important;min-height:185px!important;box-shadow:none!important;transition:transform .2s ease,border-color .2s ease}
.nx-kpi:before{display:none}
.nx-kpi-label{font:600 .62rem var(--mono)!important;letter-spacing:.07em!important;text-transform:uppercase;color:var(--muted)!important}
.nx-kpi-value{font:600 clamp(1.35rem,1.8vw,1.8rem) var(--mono)!important;line-height:1.2;color:var(--ink)!important;margin:13px 0 8px!important;letter-spacing:-.06em}
.nx-delta{display:inline-block;padding:4px 7px;border-radius:4px;font:500 .62rem var(--mono)}
.nx-positive{background:var(--green-soft);color:var(--green)!important}.nx-negative{background:var(--red-soft);color:var(--red)!important}.nx-neutral{background:#F0EFEA;color:var(--muted)!important}
.nx-spark{width:100%;height:20px;margin-top:auto;padding-top:4px}
.nx-kpi:hover{transform:translateY(-2px);border-color:#B9C7BE!important}
.nx-kpi-compact{min-height:112px!important;padding:12px 14px 8px!important}
.nx-kpi-compact .nx-kpi-value{margin:9px 0 5px!important}
.nx-kpi-compact .nx-spark{height:12px;padding-top:0}
.nx-filter-chips{display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin:-8px 0 18px}
.nx-filter-chip{display:inline-flex;align-items:center;padding:4px 8px;border-radius:99px;background:#ECEAE4;color:#141413;font:500 .64rem var(--mono);white-space:nowrap}
.nx-filter-chip-label{font:600 .62rem var(--mono);letter-spacing:.06em;text-transform:uppercase;color:#5C5B57;margin-right:3px}
.nx-progress{height:4px;background:#ECEAE4;border-radius:99px;overflow:hidden;margin-top:10px}
.nx-progress>span{display:block;height:100%;background:#1B4332;border-radius:99px}
.nx-quality{display:flex;align-items:center;gap:7px;font-size:.75rem;color:#5C5B57;margin-top:4px}
.nx-quality-dot{width:7px;height:7px;border-radius:50%;display:inline-block;flex:0 0 7px}
.nx-ai-marker{display:none}
div[data-testid="stVerticalBlockBorderWrapper"]:has(.nx-ai-marker){background:#F1F5F2!important;border:1px solid #D8E2DC!important;border-left:3px solid #1B4332!important;border-radius:8px!important}
div[data-testid="stVerticalBlockBorderWrapper"]:has(.nx-ai-marker) [data-testid="stButton"] button:not([kind="primary"]){border-radius:99px!important;background:#ECEAE4!important;border-color:#ECEAE4!important;color:#141413!important;font-size:.68rem!important;min-height:1.9rem!important}
.nx-card{background:var(--white)!important;border:1px solid var(--line)!important;border-radius:6px!important;padding:16px!important;box-shadow:none!important}
[data-testid="stVerticalBlockBorderWrapper"]{background:var(--white)!important;border:1px solid var(--line)!important;border-radius:6px!important;padding:12px 14px!important;box-shadow:none!important}
[data-testid="stVerticalBlockBorderWrapper"]>div{gap:.45rem!important}
.nx-note{font-size:.72rem;color:var(--muted)!important;margin:8px 0 14px}
.nx-footer{border-top:1px solid var(--line);margin-top:28px;padding-top:12px;color:var(--muted)!important;font: .64rem var(--mono)}
.stButton>button,.stDownloadButton>button,[data-testid="stPopover"]>button{
 min-height:2.25rem!important;border-radius:5px!important;border:1px solid var(--line)!important;
 background:var(--white)!important;color:var(--ink)!important;font-weight:600!important;font-size:.76rem!important;
 transition:background .18s ease,border-color .18s ease,transform .18s ease!important;
}
.stButton>button:hover,.stDownloadButton>button:hover{background:#F0EFEA!important;border-color:#BDBAB1!important;transform:translateY(-1px)}
.stButton>button[kind="primary"],.stButton>button[kind="primary"] *,[data-testid="stPopover"]>button,[data-testid="stPopover"]>button *{background:var(--green)!important;border-color:var(--green)!important;color:#FFFFFF!important;fill:#FFFFFF!important}
.stDownloadButton>button[kind="primary"],.stDownloadButton>button[kind="primary"] *{color:#FFFFFF!important}
.stDownloadButton>button{width:100%}
[data-baseweb="select"]>div,[data-baseweb="input"]>div,[data-baseweb="textarea"]>div{background:#fff!important;border:1px solid var(--line)!important;border-radius:5px!important;color:var(--ink)!important}
[data-baseweb="tag"]{background:#E8F3EE!important;border:1px solid #C9DED2!important;border-radius:5px!important}
[data-baseweb="tag"] span,[data-baseweb="tag"] div,[data-baseweb="tag"] svg{color:#1B4332!important;fill:#1B4332!important}
[data-baseweb="tag"] button{color:#1B4332!important;background:transparent!important}
.stButton>button,[data-testid="stPopover"]>button,[data-testid="stSegmentedControl"] button{white-space:nowrap!important;min-width:max-content!important}
[data-testid="stSegmentedControl"]{white-space:nowrap!important;min-width:0!important}
[data-testid="stPopover"]{min-width:0!important}
[data-baseweb="popover"],[data-baseweb="menu"],[role="listbox"]{background:#fff!important;color:var(--ink)!important}
[role="option"]{color:var(--ink)!important}
input,textarea{color:var(--ink)!important}
[data-testid="stExpander"]{background:#fff!important;border:1px solid var(--line)!important;border-radius:6px!important}
[data-testid="stDataFrame"],[data-testid="stTable"]{background:#fff!important;border:1px solid var(--line)!important;border-radius:6px!important;overflow:hidden!important}
[data-testid="stMetric"]{background:#fff!important;border:1px solid var(--line)!important;border-radius:6px!important;padding:13px!important}
[data-testid="stMetricLabel"]{color:var(--muted)!important}
[data-testid="stMetricValue"]{color:var(--ink)!important;font-family:var(--mono)!important}
[data-testid="stPlotlyChart"]{width:100%!important;max-width:100%!important;min-width:0!important;background:transparent!important;padding:0!important;margin:0!important;overflow:visible!important}
[data-testid="stStatusWidget"]{background:#fff!important;border:1px solid var(--line)!important;border-radius:6px!important}
[data-testid="stAlert"]{border-radius:6px!important}
.nx-loader-wrap{min-height:42vh;display:flex;align-items:center;justify-content:center;padding:28px 12px}
.nx-loader-panel{width:min(560px,100%);text-align:center;padding:38px 30px;border:1px solid var(--line);border-radius:6px;background:#fff}
.nx-loader-brand{font-size:1.1rem;font-weight:800;letter-spacing:.2em;color:var(--ink);margin-bottom:7px}
.nx-loader-brand span{color:var(--green)}
.nx-loader-sub{font:.65rem var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--muted);margin-bottom:25px}
.nx-loader-ring{width:36px;height:36px;margin:0 auto 18px;border-radius:50%;border:3px solid #E8E6DF;border-top-color:var(--green);animation:nxspin .85s linear infinite}
.nx-loader-title{font-size:.95rem;font-weight:700;color:var(--ink);margin-bottom:6px}
.nx-loader-copy{font-size:.78rem;color:var(--muted)}
.nx-loader-track{height:3px;max-width:230px;margin:22px auto 0;background:#E8E6DF;border-radius:9px;overflow:hidden}
.nx-loader-track:after{content:"";display:block;width:38%;height:100%;background:var(--green);animation:nxload 1.45s ease-in-out infinite}
@keyframes nxspin{to{transform:rotate(360deg)}}@keyframes nxload{0%{transform:translateX(-110%)}100%{transform:translateX(370%)}}
@keyframes nxfade{from{opacity:0;transform:translateY(7px)}to{opacity:1;transform:translateY(0)}}
.block-container{animation:nxfade .35s ease both}
@media(max-width:900px){.block-container{padding:1rem .8rem 2rem!important}.nx-kpi{min-height:112px!important}.nx-kpi-value{font-size:1.3rem!important}.nx-navbar{gap:7px;flex-wrap:wrap}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# ------------------------------
# Persistent horizontal workspace navigation
# ------------------------------
if "nx_page" not in st.session_state:
    st.session_state["nx_page"] = "Overview"

nav_items = ["Overview", "Sales Team", "Product & Accounts", "Opportunity Explorer", "AI Insights"]
if st.session_state["nx_page"] not in nav_items:
    st.session_state["nx_page"] = "Overview"

nav_cols = st.columns([1.25, 1, 1, 1.35, 1.35, 1.0], gap="small")
with nav_cols[0]:
    st.markdown('<div class="nx-brand">NEX<span>O</span>RA</div><div class="nx-brand-sub">Revenue Intelligence</div>', unsafe_allow_html=True)
for i, nav_item in enumerate(nav_items, start=1):
    with nav_cols[i]:
        if st.button(nav_item, key=f"nx_nav_{i}", type="primary" if st.session_state["nx_page"] == nav_item else "secondary", use_container_width=True):
            st.session_state["nx_page"] = nav_item
            st.rerun()
page = st.session_state["nx_page"]

# ------------------------------
# Plotly theme and reusable helpers# ------------------------------
# Plotly theme and reusable helpers
# ------------------------------
STAGE_COLORS = {
    "Prospecting": "#60A5FA", "Engaging": "#FBBF24",
    "Won": "#1B4332", "Lost": "#B84A39",
}


def style_fig(fig, height=320):
    fig.update_layout(
        template="plotly_white", height=height, autosize=True, dragmode=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="IBM Plex Mono, monospace", color="#5C5B57", size=10),
        margin=dict(l=12, r=18, t=14, b=42), title=None,
        legend=dict(orientation="h", y=-0.22, x=0, xanchor="left", yanchor="top",
                    font=dict(color="#5C5B57", size=10), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#141413", bordercolor="#141413",
                        font=dict(color="#FFFFFF", family="IBM Plex Mono, monospace", size=11)),
        uniformtext_minsize=10, uniformtext_mode="hide",
    )
    fig.update_xaxes(gridcolor="#ECEAE4", zeroline=False, color="#5C5B57", tickfont=dict(color="#5C5B57"),
                     automargin=True, fixedrange=True, linecolor="#E5E3DC")
    fig.update_yaxes(gridcolor="#ECEAE4", zeroline=False, color="#5C5B57", tickfont=dict(color="#5C5B57"),
                     automargin=True, fixedrange=False, linecolor="#E5E3DC")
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


def kpi_card(title, value, delta=None, delta_type="neutral", tooltip="", sparkline_data=None, compact=False):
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
        spark_colors = {
            "Won Deals": "#1B4332", "Won Revenue": "#1B4332",
            "Lost Deals": "#B84A39", "Win Rate": "#64748B",
            "Total Opportunities": "#141413",
        }
        spark_color = spark_colors.get(str(title), "#64748B")
        spark = (
            '<svg class="nx-spark" viewBox="0 0 100 27" preserveAspectRatio="none" role="img" '
            f'aria-label="{html.escape(str(title))} monthly trend"><polyline points="{" ".join(coords)}" '
            f'fill="none" stroke="{spark_color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
        )
    st.markdown(
        f'<div class="nx-kpi{" nx-kpi-compact" if compact else ""}" aria-label="{html.escape(str(title), quote=True)}">'
        f'<div class="nx-kpi-label">{html.escape(str(title))}</div>'
        f'<div class="nx-kpi-value">{html.escape(str(value))}</div>{delta_html}{spark}</div>',
        unsafe_allow_html=True,
    )



def show_chart(title, subtitle, fig, height=320):
    with st.container(border=True):
        st.markdown(
            f'<div class="nx-card-title">{html.escape(title)}</div>'
            f'<div class="nx-card-sub">{html.escape(subtitle)}</div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(
            style_fig(fig, height),
            use_container_width=True,
            config={
                "displayModeBar": False,
                "displaylogo": False,
                "responsive": True,
                "scrollZoom": False,
                "doubleClick": False,
                "modeBarButtonsToRemove": ["zoom2d", "pan2d", "select2d", "lasso2d", "autoScale2d", "resetScale2d"],
            },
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
# Global horizontal filters
# ------------------------------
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

def set_all_filters():
    for key in [
        "nx_regions", "nx_managers", "nx_agents",
        "nx_products", "nx_sectors", "nx_stages",
    ]:
        st.session_state[key] = []
    if not all_dates.empty:
        st.session_state["nx_date_range"] = (min_date, max_date)

all_dates = data["effective_date"].dropna()
if not all_dates.empty:
    min_date, max_date = all_dates.min().date(), all_dates.max().date()
else:
    min_date = max_date = None

for key in [
    "nx_regions", "nx_managers", "nx_agents",
    "nx_products", "nx_sectors", "nx_stages",
]:
    if key not in st.session_state:
        st.session_state[key] = []

# Migrate the previous "all options selected" defaults to the new empty-means-all model.
if not st.session_state.get("nx_empty_means_all_v1"):
    for key, options in [
        ("nx_regions", regions), ("nx_managers", managers), ("nx_agents", agents),
        ("nx_products", products), ("nx_sectors", sectors), ("nx_stages", stages),
    ]:
        if st.session_state.get(key) == list(options):
            st.session_state[key] = []
    st.session_state["nx_empty_means_all_v1"] = True

if not all_dates.empty and "nx_date_range" not in st.session_state:
    st.session_state["nx_date_range"] = (min_date, max_date)
if "nx_timeframe" not in st.session_state:
    st.session_state["nx_timeframe"] = "All"
timeframe = st.session_state.get("nx_timeframe", "All")
if not all_dates.empty and st.session_state.get("nx_timeframe_applied") not in (timeframe, "Custom"):
    end_day = max_date
    if timeframe == "30D":
        start_day = max(min_date, end_day - timedelta(days=29))
    elif timeframe == "90D":
        start_day = max(min_date, end_day - timedelta(days=89))
    elif timeframe == "YTD":
        start_day = max(min_date, end_day.replace(month=1, day=1))
    else:
        start_day = min_date
    st.session_state["nx_date_range"] = (start_day, end_day)
    st.session_state["nx_timeframe_applied"] = timeframe

active_filter_count = sum(bool(st.session_state.get(key, [])) for key in [
    "nx_regions", "nx_managers", "nx_agents",
    "nx_products", "nx_sectors", "nx_stages",
])
if st.session_state.get("nx_timeframe", "All") != "All":
    active_filter_count += 1
current_date_range = st.session_state.get("nx_date_range")
if (
    isinstance(current_date_range, (tuple, list)) and len(current_date_range) == 2
    and min_date is not None and max_date is not None
    and (current_date_range[0] != min_date or current_date_range[1] != max_date)
    and st.session_state.get("nx_timeframe", "All") == "All"
):
    active_filter_count += 1
filter_expander_label = f"Global Filters ({active_filter_count} active)" if active_filter_count else "Global Filters"

with st.expander(filter_expander_label, expanded=False):
    f1, f2, f3, f4 = st.columns(4, gap="small")
    f5, f6, f7, f8 = st.columns(4, gap="small")
    with f1:
        selected_regions = st.multiselect("Region", regions, key="nx_regions", placeholder=f"All regions ({len(regions)})")
    with f2:
        selected_managers = st.multiselect("Manager", managers, key="nx_managers", placeholder=f"All managers ({len(managers)})")
    with f3:
        selected_agents = st.multiselect("Sales representative", agents, key="nx_agents", placeholder=f"All reps ({len(agents)})")
    with f4:
        selected_products = st.multiselect("Product", products, key="nx_products", placeholder=f"All products ({len(products)})")
    with f5:
        selected_sectors = st.multiselect("Customer sector", sectors, key="nx_sectors", placeholder=f"All sectors ({len(sectors)})")
    with f6:
        selected_stages = st.multiselect("Deal stage", stages, key="nx_stages", placeholder=f"All stages ({len(stages)})")
    with f7:
        currency_symbol = st.selectbox("Revenue unit", ["Unspecified", "₹", "$", "€", "£"], index=0, help="Only select a symbol if you have independently verified the source dataset currency.")
    with f8:
        if st.button("Reset filters", key="nx_reset_filters", icon=":material/restart_alt:", use_container_width=True):
            set_all_filters()
            st.session_state["nx_timeframe"] = "All"
            st.session_state["nx_timeframe_applied"] = "All"
            st.rerun()
    date_range = st.session_state.get("nx_date_range", (min_date, max_date)) if not all_dates.empty else ()

# ------------------------------
# Apply global filters
# ------------------------------
base_filter = pd.Series(True, index=data.index, dtype=bool)
if selected_regions:
    base_filter &= data["regional_office"].astype("string").fillna(UNASSIGNED).isin(selected_regions)
if selected_managers:
    base_filter &= data["manager"].astype("string").fillna(UNASSIGNED).isin(selected_managers)
if selected_agents:
    base_filter &= data["sales_agent"].astype("string").fillna(UNASSIGNED).isin(selected_agents)
if selected_products:
    base_filter &= data["product"].astype("string").fillna(UNASSIGNED).isin(selected_products)
if selected_sectors:
    base_filter &= data["sector_display"].astype("string").fillna(UNASSIGNED).isin(selected_sectors)
if selected_stages:
    base_filter &= data["deal_stage"].astype("string").fillna(UNASSIGNED).isin(selected_stages)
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
    "timeframe": st.session_state.get("nx_timeframe", "All"),
}, sort_keys=True, default=str)

# ------------------------------
# AI report function (available on Overview and AI Insights)
# ------------------------------
def generate_ai_report(frame, focus=None):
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
FOCUSED QUESTION: {focus or "Provide a balanced overview across revenue, conversion, regional performance, products, sales cycle and data quality."}
Prioritise the focused question above while grounding every observation in the supplied filtered data.
REPORT: Executive summary; KPI analysis; regional/manager observations; product/sector observations; sales-cycle and concentration observations; 3 practical recommendations with evidence, implication, action and measurement; further data required. Concise professional Markdown.
"""
    with st.spinner("NEXORA AI is analysing the selected records…"):
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
    return getattr(response, "text", None)

# ------------------------------
# Page heading and export actions
# ------------------------------
header_cols = st.columns([2.4, 2.0, 1.0, 0.9, 0.9], gap="small", vertical_alignment="center")
with header_cols[0]:
    st.markdown(
        f'<div class="nx-page-title">{html.escape(page)}</div>'
        f'<div class="nx-subtitle">{ "Inspect, search, and export individual CRM opportunity records." if page == "Opportunity Explorer" else "Historical sales performance, conversion and revenue intelligence." }</div>'
        f'<div class="nx-updated">HISTORICAL CRM DATASET · WORKSPACE SESSION · {datetime.now().strftime("%d %b %Y, %H:%M")}</div>',
        unsafe_allow_html=True,
    )
with header_cols[1]:
    st.segmented_control("Timeframe", options=["30D", "90D", "YTD", "All"], key="nx_timeframe", label_visibility="collapsed")
with header_cols[2]:
    with st.popover("Date", icon=":material/calendar_today:", use_container_width=True):
        if not all_dates.empty:
            st.date_input("Choose date range", min_value=min_date, max_value=max_date,
                          key="nx_date_range", format="YYYY-MM-DD",
                          on_change=lambda: st.session_state.__setitem__("nx_timeframe_applied", "Custom"))
        else:
            st.caption("No dated records are available.")
with header_cols[3]:
    if st.button("Refresh", key="nx_top_refresh", icon=":material/refresh:", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
with header_cols[4]:
    with st.popover("Export", icon=":material/download:", use_container_width=True):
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
                    use_container_width=True,
                )
            except Exception:
                st.caption("Excel export requires openpyxl. CSV export is available.")

# ------------------------------
# Editorial overview metrics
# ------------------------------
kpi_specs = [
    ("Total Opportunities", f"{cur['total']:,}", delta_text(cur["total"], prev["total"]), monthly_total.tolist(), "Count of filtered opportunity records."),
    ("Won Deals", f"{cur['won']:,}", delta_text(cur["won"], prev["won"]), monthly_won.tolist(), "Opportunities marked Won."),
    ("Lost Deals", f"{cur['lost']:,}", delta_text(cur["lost"], prev["lost"], inverse=True), monthly_lost.tolist(), "Opportunities marked Lost; an increase is adverse."),
    ("Win Rate", f"{cur['rate']:.2f}%" if cur["rate"] is not None else "N/A", delta_text(cur["rate"], prev["rate"], mode="points"), monthly_rate.tolist(), "Won divided by Won plus Lost; N/A when no deals are closed."),
    ("Won Revenue", money_compact(cur["revenue"], currency_symbol), delta_text(cur["revenue"], prev["revenue"]), monthly_revenue.tolist(), "Sum of close_value for Won opportunities; currency unit is unconfirmed."),
]
avg_won_label = f"{cur['avg']:,.2f}" if cur["avg"] is not None else "N/A"
st.markdown(
    f'<div class="nx-note">Historical open records: <b>{cur["open"]:,}</b> · Average won deal: <b>{avg_won_label}</b> · Filtered opportunities: <b>{cur["total"]:,}</b></div>',
    unsafe_allow_html=True,
)

if filtered.empty:
    st.info("No data for these filters. Select a different filter combination or use Reset filters.")
    st.stop()

# ------------------------------
# Charts
# ------------------------------
def stage_chart(frame):
    order = ["Prospecting", "Engaging", "Won", "Lost"]
    if frame["deal_stage"].isna().any():
        order.append(UNASSIGNED)
    values = frame["deal_stage"].fillna(UNASSIGNED).astype(str).value_counts().reindex(order, fill_value=0)
    colors = {"Prospecting": "#D6D3CD", "Engaging": "#B45309", "Won": "#1B4332", "Lost": "#B84A39", UNASSIGNED: "#8B8982"}
    total = max(int(values.sum()), 1)
    fig = go.Figure()
    for stage_name in order:
        count = int(values.get(stage_name, 0))
        if count:
            share = count / total * 100
            legend_name = f"{stage_name} · {share:.1f}%"
            fig.add_trace(go.Bar(
                x=[count], y=["Opportunities"], orientation="h", name=legend_name,
                marker=dict(color=colors.get(stage_name, "#8B8982"), line=dict(width=0)),
                text=[f"{share:.1f}%"], textposition="inside",
                hovertemplate=f"{stage_name}<br>{count:,} opportunities · {share:.1f}%<extra></extra>",
            ))
    fig.update_layout(barmode="stack", showlegend=True, height=175,
                      margin=dict(l=8, r=8, t=12, b=42), xaxis_title="Opportunity share",
                      yaxis=dict(showticklabels=False, showgrid=False, zeroline=False),
                      legend=dict(orientation="h", y=-.32, x=0, traceorder="normal"))
    fig.update_xaxes(range=[0, total], showticklabels=False, showgrid=False, zeroline=False)
    return fig


def revenue_trend(frame):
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
        x=m["month"], y=m["close_value"], mode="lines+markers", name="Won revenue",
        line=dict(color="#1B4332", width=3), marker=dict(size=6, color="#1B4332"),
        fill="tozeroy", fillcolor="rgba(27,67,50,.09)",
        hovertemplate="%{x|%b %Y}<br>Won revenue: %{y:,.2f}<extra></extra>",
    ))
    rolling = m["close_value"].rolling(3, min_periods=1).mean()
    fig.add_trace(go.Scatter(
        x=m["month"], y=rolling, mode="lines", name="3-month average",
        line=dict(color="#B45309", width=1.7, dash="dash"),
        hovertemplate="%{x|%b %Y}<br>3-month average: %{y:,.2f}<extra></extra>",
    ))
    max_val = float(m["close_value"].max()) if not m.empty else 0.0
    fig.update_layout(height=310, yaxis_title="Won revenue", xaxis_title="Close month",
                      margin=dict(l=8, r=8, t=12, b=35), hovermode="x unified")
    fig.update_yaxes(range=[0, max_val * 1.15 if max_val > 0 else 1], tickformat="~s")
    return fig

# ------------------------------
# Overview
# ------------------------------
if page == "Overview":
    st.markdown('<div class="nx-note">REVENUE OVERVIEW · FILTERED HISTORICAL PERFORMANCE</div>', unsafe_allow_html=True)
    hero_left, hero_right = st.columns([1.55, 1], gap="medium")
    with hero_left:
        with st.container(border=True):
            st.markdown('<div class="nx-filter-label">Won revenue · selected period</div>', unsafe_allow_html=True)
            st.markdown(f'<div style="font:400 clamp(2.6rem,5vw,4.2rem) Instrument Serif,Georgia,serif;color:#141413;line-height:1.05">{html.escape(money_compact(cur["revenue"], currency_symbol))}</div>', unsafe_allow_html=True)
            rev_delta, rev_type = delta_text(cur["revenue"], prev["revenue"])
            if not len(previous) and st.session_state.get("nx_timeframe", "All") == "All" and len(monthly_revenue):
                avg_monthly = cur["revenue"] / max(len(monthly_revenue), 1)
                rev_delta = f"Avg. Monthly: {money_compact(avg_monthly, currency_symbol)}"
                rev_type = "neutral"
            delta_class = "nx-positive" if rev_type == "positive" else "nx-negative" if rev_type == "negative" else "nx-neutral"
            st.markdown(f'<span class="nx-delta {delta_class}">{html.escape(str(rev_delta or "No comparison"))}</span><div class="nx-card-sub" style="margin-top:9px">Won opportunity close value · source currency unconfirmed</div>', unsafe_allow_html=True)
            trend = revenue_trend(filtered)
            if trend is not None:
                st.plotly_chart(style_fig(trend, 270), use_container_width=True, config={"displayModeBar": False, "responsive": True, "scrollZoom": False})
            else:
                st.caption("No won opportunities with close dates in this filter selection.")
    with hero_right:
        st.markdown('<div class="nx-filter-label">Performance indicators</div>', unsafe_allow_html=True)
        metric_grid = st.columns(2, gap="small")
        for col, spec in zip(metric_grid * 2, kpi_specs[:4]):
            with col:
                title, value, delta_pair, spark, tip = spec
                delta, dtype = delta_pair
                kpi_card(title, value, delta, dtype, tip, spark)
    stage_col, region_col = st.columns([1, 1.25], gap="medium")
    with stage_col:
        show_chart("Pipeline composition", "Share of historical opportunity records by deal stage", stage_chart(filtered), 175)
    with region_col:
        reg = breakdown(filtered, "regional_office").sort_values("won_revenue", ascending=False)
        if not reg.empty:
            reg = reg.copy()
            fig = go.Figure()
            for _, row in reg.iterrows():
                fig.add_trace(go.Scatter(
                    x=[0, row["won_revenue"]], y=[row["regional_office"], row["regional_office"]],
                    mode="lines", line=dict(color="#D6D3CD", width=2), showlegend=False, hoverinfo="skip",
                ))
                fig.add_trace(go.Scatter(
                    x=[row["won_revenue"]], y=[row["regional_office"]], mode="markers+text",
                    marker=dict(color="#1B4332", size=10),
                    text=[money_compact(row["won_revenue"])],
                    textposition="middle right",
                    textfont=dict(family="IBM Plex Mono, monospace", size=10, color="#141413"),
                    name=str(row["regional_office"]),
                    hovertemplate=f'{html.escape(str(row["regional_office"]))}<br>Won revenue: {row["won_revenue"]:,.2f}<extra></extra>',
                    showlegend=False,
                ))
            max_region = float(reg["won_revenue"].max()) if not reg.empty else 0.0
            fig.update_layout(height=max(220, 45 * len(reg)), showlegend=False,
                              xaxis_title="Won revenue", yaxis_title="",
                              margin=dict(l=8, r=58, t=10, b=35))
            fig.update_yaxes(autorange="reversed")
            fig.update_xaxes(range=[0, max_region * 1.12 if max_region > 0 else 1], showgrid=True)
            show_chart("Regional performance", "Sorted descending", fig, max(220, 45 * len(reg)))
        else:
            st.info("No regional performance data for this selection.")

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
            line=dict(color="#1B4332", width=2.5), marker=dict(size=6, color="#1B4332"),
            fill="tozeroy", fillcolor="rgba(27, 67, 50, 0.06)",
            hovertemplate="%{x|%b %Y}<br>Win rate: %{y:.1f}%<extra></extra>",
        ))
        if cur["rate"] is not None:
            conversion_fig.add_hline(
                y=cur["rate"], line_dash="dash", line_color="#B45309", opacity=0.62,
                annotation_text=f"{cur['rate']:.2f}% Avg",
                annotation_position="top right",
                annotation_font=dict(family="IBM Plex Mono, monospace", size=10, color="#B45309"),
            )
        conversion_fig.update_layout(height=280, yaxis_title="Closed-deal win rate (%)", xaxis_title="Close month")
        conversion_fig.update_yaxes(range=[0, 100], ticksuffix="%")
        show_chart("Monthly Closed-Deal Win Rate", "Won ÷ (Won + Lost), by close month", conversion_fig, 280)
    else:
        st.info("No closed opportunities with close dates are available for the selected filters.")

    st.subheader("Data Coverage & Quality")
    qa, qb, qc, qd = st.columns(4, gap="small")
    quality_metrics = [
        ("Missing account", int(filtered["account"].isna().sum()), len(filtered)),
        ("Missing engagement date", int(filtered["engage_date"].isna().sum()), len(filtered)),
        ("Missing close date", int(filtered["close_date"].isna().sum()), len(filtered)),
        ("Missing won value", int(filtered.loc[filtered["deal_stage"].eq("Won"), "close_value"].isna().sum()), max(len(filtered), 1)),
    ]
    for qcol, (qname, missing_count, denominator) in zip([qa, qb, qc, qd], quality_metrics):
        pct = missing_count / max(denominator, 1) * 100
        dot = "#B45309" if missing_count > 0 else "#1B4332"
        with qcol:
            st.markdown(
                f'<div class="nx-card"><div class="nx-card-sub">{html.escape(qname)}</div>'
                f'<div class="nx-kpi-value" style="margin:7px 0 4px">{missing_count:,}</div>'
                f'<div class="nx-quality"><span class="nx-quality-dot" style="background:{dot}"></span>'
                f'{pct:.1f}% of records</div></div>', unsafe_allow_html=True
            )
    st.caption("Missing values are retained, not imputed. Undated records are included only in the full available date-range view.")

    with st.container(border=True):
        st.markdown('<div class="nx-ai-marker"></div>', unsafe_allow_html=True)
        st.subheader("AI Revenue Analyst")
        st.caption("Generate a report using exactly the records selected by the global filters.")
        ai_actions = st.columns([1.05, 1, 1, 1], gap="small", vertical_alignment="center")
        ai_prompts = ["Explain monthly revenue dips", "Top product concentration risks", "Won vs. Lost cycle drivers"]
        ai_focuses = [
            "Explain monthly won-revenue dips and changes using the month-by-month revenue series; distinguish observed patterns from unsupported causes.",
            "Assess product revenue concentration, top-product contribution and portfolio exposure using only the selected records.",
            "Compare Won versus Lost sales-cycle medians and distributions; identify observed differences without asserting unsupported causality.",
        ]
        def run_overview_ai(focus=None):
            try:
                report = generate_ai_report(filtered, focus=focus)
                if report:
                    st.session_state["nx_ai_report"] = report
                    st.session_state["nx_ai_scope"] = scope_signature
                    st.session_state["nx_ai_source_page"] = "Overview"
                    st.success("AI insight report generated for the current filters.")
            except Exception as exc:
                st.error("AI analysis could not be completed. Check that GEMINI_API_KEY is valid and review the Streamlit app logs.")
                with st.expander("AI diagnostic information"):
                    st.code(f"Error type: {type(exc).__name__}")
        with ai_actions[0]:
            if st.button("Generate AI Insights", type="primary", key="overview_ai_button", icon=":material/auto_awesome:", use_container_width=True):
                run_overview_ai()
        for idx, (label, focus) in enumerate(zip(ai_prompts, ai_focuses), start=1):
            with ai_actions[idx]:
                if st.button(label, key=f"nx_ai_quick_{idx}", help="Generate a focused summary from the current filtered dataset.", use_container_width=True):
                    run_overview_ai(focus)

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
                     color_continuous_scale=["#B84A39", "#FBBF24", "#1B4332"])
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
    q = st.text_input(
        "Search opportunities",
        placeholder="Search by opportunity ID, account, product, rep, or manager...",
        label_visibility="collapsed",
    )
    exp = filtered.copy()
    if q.strip():
        search_cols = ["opportunity_id", "account", "product", "sales_agent", "manager", "regional_office"]
        mask = pd.Series(False, index=exp.index)
        for c in search_cols:
            mask |= exp[c].fillna("").astype(str).str.contains(q.strip(), case=False, regex=False)
        exp = exp[mask]
    cols = ["opportunity_id", "account", "sector_display", "product", "sales_agent", "manager", "regional_office", "deal_stage", "engage_date", "close_date", "close_value"]
    display = exp[cols].sort_values("close_date", ascending=False, na_position="last").copy()
    display["sector_display"] = display["sector_display"].astype("string").str.title()
    display = display.rename(columns={
        "opportunity_id": "Opportunity ID",
        "account": "Account",
        "sector_display": "Sector",
        "product": "Product",
        "sales_agent": "Sales Rep",
        "manager": "Manager",
        "regional_office": "Region",
        "deal_stage": "Stage",
        "engage_date": "Engaged",
        "close_date": "Closed",
        "close_value": "Value",
    })
    st.caption(f"{len(exp):,} matching opportunities · {len(filtered):,} after global filters")
    stage_style = display.style.map(
        lambda value: (
            "color: #1B4332; font-weight: 600" if value == "Won"
            else "color: #B84A39; font-weight: 600" if value == "Lost"
            else "color: #B45309; font-weight: 600" if value == "Engaging"
            else ""
        ),
        subset=["Stage"],
    )
    st.dataframe(
        stage_style,
        use_container_width=True,
        hide_index=True,
        height=440,
        column_config={
            "Opportunity ID": st.column_config.TextColumn("Opportunity ID"),
            "Account": st.column_config.TextColumn("Account"),
            "Sector": st.column_config.TextColumn("Sector"),
            "Product": st.column_config.TextColumn("Product"),
            "Sales Rep": st.column_config.TextColumn("Sales Rep"),
            "Manager": st.column_config.TextColumn("Manager"),
            "Region": st.column_config.TextColumn("Region"),
            "Stage": st.column_config.TextColumn("Stage"),
            "Engaged": st.column_config.DateColumn("Engaged", format="YYYY-MM-DD"),
            "Closed": st.column_config.DateColumn("Closed", format="YYYY-MM-DD"),
            "Value": st.column_config.NumberColumn("Value", format="%,d"),
        },
    )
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
        with c1: kpi_card("Median Sales Cycle", f"{med:.0f} days", tooltip="Median days from engagement to close for valid closed records.", compact=True)
        with c2: kpi_card("Average Sales Cycle", f"{avg:.1f} days", tooltip="Average days from engagement to close for valid closed records.", compact=True)
        with c3: kpi_card("Won Median Cycle", f"{won_cycle.median():.0f} days" if not won_cycle.empty else "N/A", tooltip="Median cycle for Won records only.", compact=True)
        with c4: kpi_card("Lost Median Cycle", f"{lost_cycle.median():.0f} days" if not lost_cycle.empty else "N/A", tooltip="Median cycle for Lost records only.", compact=True)
        with c5: kpi_card("Valid Closed Records", f"{len(cycle):,}", tooltip="Closed records with both dates present and valid sequence.", compact=True)
        c_left, c_right = st.columns(2, gap="large")
        with c_left:
            cycle_summary = cycle.groupby("deal_stage", as_index=False)["cycle_days"].median()
            cycle_summary["deal_stage"] = pd.Categorical(cycle_summary["deal_stage"], categories=["Won", "Lost"], ordered=True)
            cycle_summary = cycle_summary.sort_values("deal_stage")
            cycle_fig = px.bar(cycle_summary, x="deal_stage", y="cycle_days", color="deal_stage",
                               color_discrete_map={"Won": "#1B4332", "Lost": "#B84A39"}, text_auto=".0f")
            cycle_fig.update_traces(width=0.45)
            try:
                cycle_fig.update_traces(marker_cornerradius=4)
            except Exception:
                pass
            cycle_fig.update_layout(showlegend=False, xaxis_title="Outcome", yaxis_title="Median days", height=300,
                                    xaxis=dict(categoryorder="array", categoryarray=["Won", "Lost"]))
            show_chart("Median Cycle by Outcome", "Valid closed records only", cycle_fig, 300)
        with c_right:
            cycle_plot = cycle.copy()
            cycle_plot["deal_stage"] = pd.Categorical(cycle_plot["deal_stage"], categories=["Won", "Lost"], ordered=True)
            cycle_box = px.box(cycle_plot, x="deal_stage", y="cycle_days", color="deal_stage", points="outliers",
                               color_discrete_map={"Won": "#1B4332", "Lost": "#B84A39"})
            cycle_box.update_layout(showlegend=False, xaxis_title="Outcome", yaxis_title="Days", height=300,
                                    xaxis=dict(categoryorder="array", categoryarray=["Won", "Lost"]))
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
            with st.container(border=True):
                shown_share = f"{share:.1f}%" if share is not None else "N/A"
                bar_share = min(max(float(share or 0), 0), 100)
                st.markdown(
                    f'<div class="nx-card-title">{html.escape(label)}</div>'
                    f'<div class="nx-kpi-value">{shown_share}</div>'
                    f'<div class="nx-card-sub">{money_compact(top_value, currency_symbol)} of {money_compact(total_value, currency_symbol)}</div>'
                    f'<div class="nx-progress"><span style="width:{bar_share:.1f}%"></span></div>',
                    unsafe_allow_html=True,
                )
    st.caption("Concentration is descriptive; it does not establish dependency or commercial risk on its own. Unassigned accounts are excluded from account concentration.")

# ------------------------------
# Footer
# ------------------------------
st.markdown(
    '<div class="nx-footer">NEXORA Revenue Intelligence · v11.0 · Source: historical CRM sales opportunities dataset · '
    'Independent portfolio project; historical records are not live company performance.</div>',
    unsafe_allow_html=True,
)
