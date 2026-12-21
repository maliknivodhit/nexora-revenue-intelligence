"""Offline smoke test: executes every Streamlit page against a synthetic read-only DB fixture."""
import os
import runpy
import sys
import types
from contextlib import nullcontext
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def fixture():
    rows = []
    stages = ["Won", "Lost", "Prospecting", "Engaging"]
    reps = ["Rep A", "Rep B", "Rep C", "Rep D"]
    regions = ["Central", "East", "West"]
    products = ["GTX Pro", "GTX Basic", "MG Advanced"]
    for i in range(96):
        stage = stages[i % len(stages)]
        engage = pd.Timestamp(2017, 1, 1) + pd.Timedelta(days=i * 3)
        close = engage + pd.Timedelta(days=10 + (i % 20)) if stage in ("Won", "Lost") else pd.NaT
        rows.append({
            "opportunity_id": i + 1, "sales_agent": reps[i % len(reps)],
            "product": products[i % len(products)], "account": f"Account {i % 12}",
            "deal_stage": stage, "engage_date": engage, "close_date": close,
            "close_value": float((i % 7 + 1) * 250) if stage == "Won" else (0.0 if stage == "Lost" else None),
            "manager": f"Manager {i % 3}", "regional_office": regions[i % len(regions)],
            "sector": ["technology", "finance", "retail"][i % 3],
            "office_location": f"City {i % 3}", "series": "Series A",
            "sales_price": 500.0, "sector_display": ["technology", "finance", "retail"][i % 3],
            "effective_date": close if pd.notna(close) else engage,
        })
    # Explicit missing-data rows ensure the null-safe filters and data coverage are exercised.
    rows.append({"opportunity_id": 97, "sales_agent": None, "product": None, "account": None,
                 "deal_stage": "Prospecting", "engage_date": pd.NaT, "close_date": pd.NaT,
                 "close_value": None, "manager": None, "regional_office": None, "sector": None,
                 "office_location": None, "series": None, "sales_price": None,
                 "sector_display": "Unassigned / Unknown", "effective_date": pd.NaT})
    return pd.DataFrame(rows)


class FakeContainer:
    def __init__(self, st_obj=None):
        self.st = st_obj
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def markdown(self, *a, **k): pass
    def empty(self): pass
    def caption(self, *a, **k): pass
    def divider(self, *a, **k): pass
    def title(self, *a, **k): pass
    def subheader(self, *a, **k): pass
    def write(self, *a, **k): pass
    def metric(self, *a, **k): pass
    def info(self, *a, **k): pass
    def warning(self, *a, **k): pass
    def error(self, *a, **k): pass
    def success(self, *a, **k): pass
    def code(self, *a, **k): pass
    def dataframe(self, *a, **k): pass
    def plotly_chart(self, *a, **k): pass
    def download_button(self, *a, **k): return False
    def button(self, *a, **k): return False
    def segmented_control(self, label, options, key=None, default=None, **kwargs):
        value = default if default is not None else (options[-1] if options else None)
        if self.st and key:
            return self.st.session_state.setdefault(key, value)
        return value
    def container(self, *a, **k): return FakeContainer(self.st)
    def multiselect(self, label, options=None, key=None, default=None, **kwargs):
        if self.st and key:
            return self.st.session_state.setdefault(key, list(options or []))
        return list(default or options or [])
    def selectbox(self, label, options, index=0, **kwargs): return options[index] if options else None
    def date_input(self, label, value=None, key=None, **kwargs):
        if self.st and key:
            return self.st.session_state.setdefault(key, value)
        return value
    def expander(self, *a, **k): return FakeContainer(self.st)
    def popover(self, *a, **k): return FakeContainer(self.st)
    def spinner(self, *a, **k): return nullcontext()
    def text_input(self, *a, **k): return ""


class FakeStreamlit(FakeContainer):
    def __init__(self, page):
        super().__init__(self)
        self.session_state = {"nx_page": page}
        self.sidebar = FakeContainer(self)
        self.secrets = {}
        self.column_config = types.SimpleNamespace(
            TextColumn=lambda *a, **k: None,
            DateColumn=lambda *a, **k: None,
            NumberColumn=lambda *a, **k: None,
        )
    def set_page_config(self, *a, **k): pass
    def empty(self): return FakeContainer(self)
    def columns(self, spec, **kwargs):
        n = spec if isinstance(spec, int) else len(spec)
        return [FakeContainer(self) for _ in range(n)]
    def cache_data(self, *args, **kwargs):
        def decorator(fn):
            fn.clear = lambda: None
            return fn
        return decorator
    cache_data = staticmethod(lambda *args, **kwargs: (lambda fn: fn))
    def stop(self): raise SystemExit
    def rerun(self): raise SystemExit
    def dataframe(self, *a, **k): pass
    def plotly_chart(self, *a, **k): pass
    def download_button(self, *a, **k): return False
    def button(self, label="", *a, **k): return str(label).startswith("Generate AI")
    def markdown(self, *a, **k): pass
    def subheader(self, *a, **k): pass
    def title(self, *a, **k): pass
    def caption(self, *a, **k): pass
    def divider(self, *a, **k): pass
    def metric(self, *a, **k): pass
    def info(self, *a, **k): pass
    def warning(self, *a, **k): pass
    def error(self, *a, **k): pass
    def success(self, *a, **k): pass
    def write(self, *a, **k): pass
    def code(self, *a, **k): pass
    def text_input(self, *a, **k): return ""
    def selectbox(self, label, options, index=0, **kwargs): return options[index] if options else None
    def date_input(self, label, value=None, key=None, **kwargs): return self.session_state.setdefault(key, value) if key else value
    def multiselect(self, label, options=None, key=None, default=None, **kwargs): return self.session_state.setdefault(key, list(options or [])) if key else list(default or options or [])
    def expander(self, *a, **k): return FakeContainer(self)
    def popover(self, *a, **k): return FakeContainer(self)
    def spinner(self, *a, **k): return nullcontext()


def run_page(page):
    st = FakeStreamlit(page)
    streamlit_module = types.ModuleType("streamlit")
    streamlit_module.__dict__.update({name: getattr(st, name) for name in dir(st) if not name.startswith("_")})
    streamlit_module.session_state = st.session_state
    streamlit_module.sidebar = st.sidebar
    streamlit_module.secrets = {}
    # A Streamlit-compatible cache decorator with .clear on the wrapped function.
    class Cache:
        def __call__(self, *a, **k):
            def decorate(fn):
                fn.clear = lambda: None
                return fn
            return decorate
        def clear(self): pass
    streamlit_module.cache_data = Cache()
    streamlit_module.set_page_config = st.set_page_config
    streamlit_module.empty = st.empty
    streamlit_module.columns = st.columns
    streamlit_module.stop = st.stop
    streamlit_module.rerun = st.rerun
    sys.modules["streamlit"] = streamlit_module

    psycopg = types.ModuleType("psycopg")
    class FakeConnection:
        def __enter__(self): return self
        def __exit__(self, *a): return False
    psycopg.connect = lambda *a, **k: FakeConnection()
    sys.modules["psycopg"] = psycopg

    google = types.ModuleType("google")
    genai = types.ModuleType("google.genai")
    class FakeModels:
        def generate_content(self, *a, **k):
            return types.SimpleNamespace(text="Smoke-test AI report: evidence-based output generated.")
    class Client:
        def __init__(self, *a, **k): self.models = FakeModels()
    genai.Client = Client
    google.genai = genai
    sys.modules["google"] = google
    sys.modules["google.genai"] = genai

    original_read_sql = pd.read_sql_query
    pd.read_sql_query = lambda *a, **k: fixture()
    os.environ["DATABASE_URL"] = "postgresql://smoke-test.invalid/nexora"
    os.environ["GEMINI_API_KEY"] = "smoke-test-key"
    try:
        runpy.run_path(str(ROOT / "app.py"), run_name="__main__")
    finally:
        pd.read_sql_query = original_read_sql


if __name__ == "__main__":
    for page in ["Overview", "Sales Team", "Product & Accounts", "Opportunity Explorer", "AI Insights"]:
        run_page(page)
        print(f"PASS: {page} (including AI action when present)")
