from pathlib import Path
import shutil

APP = Path("app.py")
THEME = Path("nexora_theme.css")

if not APP.exists():
    raise SystemExit("ERROR: Run this script from the NEXORA project root (where app.py exists).")

source = APP.read_text(encoding="utf-8")
original = source

# Keep the Streamlit sidebar's native expand/collapse control visible.
old_toolbar = '''[data-testid="stToolbar"], #MainMenu, footer, [data-testid="stDecoration"] {
 visibility:hidden !important; height:0 !important;
}'''
new_toolbar = '''/* Keep Streamlit's native sidebar expand/collapse control accessible. */
#MainMenu, footer, [data-testid="stDecoration"] {
 visibility:hidden !important; height:0 !important;
}
[data-testid="stHeader"] {
 background:rgba(8,15,28,.92)!important;
}
[data-testid="stSidebarCollapsedControl"],
[data-testid="stSidebarCollapsedControl"] button,
[data-testid="stSidebar"] button[kind="header"] {
 visibility:visible!important;
 opacity:1!important;
 pointer-events:auto!important;
 color:#BAE6FD!important;
}
[data-testid="stSidebarCollapsedControl"] {
 display:flex!important;
 z-index:100000!important;
}'''
if old_toolbar not in source:
    raise SystemExit("ERROR: Could not find the expected toolbar CSS. No files were changed.")
source = source.replace(old_toolbar, new_toolbar, 1)

# Replace the old chart helper with predictable, non-zooming chart behaviour.
old_chart = '''def style_fig(fig, height=320):
    fig.update_layout(
        template="plotly_dark", height=height,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Arial, sans-serif", color="#CBD5E1", size=12),
        margin=dict(l=12, r=12, t=8, b=12), title=None,
        legend=dict(orientation="h", y=-0.20, x=0, font=dict(color="#CBD5E1", size=10)),
        hoverlabel=dict(bgcolor="#0F172A", bordercolor="#334155", font=dict(color="#F8FAFC")),
        uniformtext_minsize=10, uniformtext_mode="hide",
    )
    fig.update_xaxes(gridcolor="rgba(148,163,184,.12)", zeroline=False, color="#CBD5E1", automargin=True)
    fig.update_yaxes(gridcolor="rgba(148,163,184,.12)", zeroline=False, color="#CBD5E1", automargin=True)
    return fig'''
new_chart = '''def style_fig(fig, height=320):
    """Apply consistent sizing and prevent accidental Plotly zoom/crop behaviour."""
    fig.update_layout(
        template="plotly_dark", height=height, autosize=True,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Arial, sans-serif", color="#CBD5E1", size=12),
        margin=dict(l=18, r=24, t=16, b=34), title=None,
        legend=dict(orientation="h", y=-0.22, x=0, font=dict(color="#CBD5E1", size=10)),
        hoverlabel=dict(bgcolor="#0F172A", bordercolor="#334155", font=dict(color="#F8FAFC")),
        uniformtext_minsize=10, uniformtext_mode="hide",
        dragmode=False, uirevision="nexora-stable",
    )
    fig.update_xaxes(
        gridcolor="rgba(148,163,184,.12)", zeroline=False, color="#CBD5E1",
        automargin=True, fixedrange=True, constrain="domain",
    )
    fig.update_yaxes(
        gridcolor="rgba(148,163,184,.12)", zeroline=False, color="#CBD5E1",
        automargin=True, fixedrange=True, constrain="domain",
    )
    return fig'''
if old_chart not in source:
    raise SystemExit("ERROR: Could not find the expected style_fig function. No files were changed.")
source = source.replace(old_chart, new_chart, 1)

old_show = '''    st.plotly_chart(
        style_fig(fig, height), use_container_width=True,
        config={"displayModeBar": False, "displaylogo": False, "responsive": True},
    )'''
new_show = '''    st.plotly_chart(
        style_fig(fig, height),
        use_container_width=True,
        config={
            "displayModeBar": True,
            "displaylogo": False,
            "responsive": True,
            "scrollZoom": False,
            "doubleClick": "reset",
            "modeBarButtonsToRemove": ["zoom2d", "pan2d", "select2d", "lasso2d", "zoomIn2d", "zoomOut2d"],
        },
    )'''
if old_show not in source:
    raise SystemExit("ERROR: Could not find the expected show_chart function. No files were changed.")
source = source.replace(old_show, new_show, 1)

# Fix a separate Pandas truth-value edge case in KPI sparkline rendering.
old_spark = 'vals = pd.to_numeric(pd.Series(sparkline_data or []), errors="coerce").dropna().tolist()'
new_spark = 'vals = pd.to_numeric(pd.Series([] if sparkline_data is None else sparkline_data), errors="coerce").dropna().tolist()'
if old_spark in source:
    source = source.replace(old_spark, new_spark, 1)

if source == original:
    raise SystemExit("ERROR: No changes were applied; source did not match expected v11 code.")

backup = APP.with_suffix(".py.v11-backup")
if not backup.exists():
    shutil.copy2(APP, backup)
APP.write_text(source, encoding="utf-8")

THEME.write_text(r"""/* NEXORA v11 — visual system refresh */
:root {
  --bg:#070d18; --sidebar:#0a1423; --surface:#0e1a2b; --surface2:#14243a;
  --border:rgba(148,177,210,.16); --text:#edf5ff; --muted:#91a4bd;
  --cyan:#54d5f5; --blue:#6ca8ff; --shadow:0 18px 44px rgba(0,0,0,.24);
}
.stApp, [data-testid="stAppViewContainer"] {
  background:
    radial-gradient(ellipse at 78% -12%, rgba(28,104,155,.16), transparent 38%),
    radial-gradient(ellipse at 5% 22%, rgba(29,78,126,.10), transparent 32%),
    var(--bg)!important;
}
.block-container {max-width:1540px!important;padding-top:2.1rem!important;padding-bottom:3rem!important;}
[data-testid="stSidebar"] {
  background:linear-gradient(180deg,#0b1728 0%,#081321 100%)!important;
  border-right:1px solid rgba(148,177,210,.18)!important;
}
[data-testid="stSidebar"] > div:first-child {padding:1.35rem .9rem 1.5rem!important;}
.nx-brand {font-size:1.62rem!important;letter-spacing:.19em!important;}
.nx-brand-sub {letter-spacing:.19em!important;color:#8198b5!important;}
.nx-side-label {margin:16px 0 9px!important;color:#7891ad!important;letter-spacing:.18em!important;}
[data-testid="stSidebar"] .stButton>button {
  min-height:2.85rem!important;border-radius:11px!important;padding:.62rem .82rem!important;
  font-size:.88rem!important;transition:all .18s ease!important;
}
[data-testid="stSidebar"] .stButton>button[kind="primary"] {
  background:linear-gradient(105deg,rgba(22,119,164,.34),rgba(21,68,105,.22))!important;
  border:1px solid rgba(84,213,245,.30)!important;
  box-shadow:inset 3px 0 0 #54d5f5,0 8px 22px rgba(0,0,0,.14)!important;
}
.nx-topline {padding-bottom:18px!important;margin-bottom:24px!important;border-color:var(--border)!important;}
.nx-page-title {font-size:1.82rem!important;letter-spacing:-.045em!important;}
h1,h2,h3 {letter-spacing:-.035em!important;}
h2, [data-testid="stHeading"] h2 {margin-top:1.55rem!important;margin-bottom:.9rem!important;}
.nx-kpi {
  position:relative;overflow:hidden;
  background:linear-gradient(145deg,rgba(21,42,66,.96),rgba(12,25,42,.98))!important;
  border:1px solid rgba(148,177,210,.18)!important;border-radius:17px!important;
  min-height:164px!important;height:164px!important;padding:19px!important;
  box-shadow:0 14px 34px rgba(0,0,0,.19)!important;
  transition:transform .18s ease,border-color .18s ease,box-shadow .18s ease!important;
}
.nx-kpi:before {
  content:"";position:absolute;inset:0 0 auto;height:2px;
  background:linear-gradient(90deg,rgba(84,213,245,.85),rgba(108,168,255,.05) 78%);
}
.nx-kpi:hover {transform:translateY(-2px);border-color:rgba(84,213,245,.34)!important;box-shadow:0 18px 42px rgba(0,0,0,.28)!important;}
.nx-kpi-label {font-size:.76rem!important;letter-spacing:.035em!important;color:#a9bbd1!important;}
.nx-kpi-value {font-size:1.88rem!important;letter-spacing:-.055em!important;margin:13px 0 9px!important;}
.nx-delta {font-size:.68rem!important;border-radius:7px!important;padding:5px 8px!important;}
.nx-card {background:linear-gradient(145deg,rgba(16,31,50,.94),rgba(11,23,39,.98))!important;border:1px solid var(--border)!important;border-radius:17px!important;padding:17px!important;box-shadow:var(--shadow)!important;}
.nx-card-title {font-size:1rem!important;letter-spacing:-.015em!important;}
.nx-card-sub {font-size:.76rem!important;color:#879db8!important;margin-bottom:12px!important;}
[data-testid="stPlotlyChart"] {background:transparent!important;border:0!important;padding:0!important;overflow:hidden!important;width:100%!important;}
[data-testid="stPlotlyChart"] > div {width:100%!important;max-width:100%!important;}
[data-testid="stPlotlyChart"] .js-plotly-plot,
[data-testid="stPlotlyChart"] .plot-container,
[data-testid="stPlotlyChart"] .svg-container {max-width:100%!important;}
[data-testid="stDataFrame"] {border:1px solid var(--border)!important;border-radius:13px!important;overflow:hidden!important;}
[data-testid="stExpander"] {background:rgba(15,29,47,.72)!important;border:1px solid var(--border)!important;border-radius:13px!important;}
.stButton>button,.stDownloadButton>button {
  border-radius:11px!important;min-height:2.75rem!important;font-weight:650!important;
}
[data-testid="stHeader"] {z-index:100001!important;}
[data-testid="stSidebarCollapsedControl"] {position:fixed!important;top:.55rem!important;left:.55rem!important;}
[data-testid="stSidebarCollapsedControl"] button {
  background:#10243a!important;border:1px solid rgba(84,213,245,.38)!important;
  border-radius:10px!important;min-width:2.5rem!important;min-height:2.5rem!important;
  box-shadow:0 8px 22px rgba(0,0,0,.28)!important;
}
[data-testid="stSidebarCollapsedControl"] button:hover {background:#173653!important;}
@media(max-width:900px) {
  .block-container {padding:1.1rem .85rem 2rem!important;}
  .nx-kpi {min-height:140px!important;height:140px!important;padding:14px!important;}
  .nx-kpi-value {font-size:1.48rem!important;}
  .nx-page-title {font-size:1.42rem!important;}
}
@media(prefers-reduced-motion:reduce) {
  .nx-kpi:hover {transform:none!important;}
}
""", encoding="utf-8")

print("SUCCESS: NEXORA v11 chart, sidebar and visual refresh applied.")
print(f"Backup: {backup}")
print(f"Created: {THEME}")
print("Next: run python -m py_compile app.py, then python -m pytest -v.")
