"""Pure, testable analytics helpers for NEXORA Revenue Intelligence."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

UNASSIGNED = "Unassigned / Unknown"
CLOSED_STAGES = ("Won", "Lost")


def safe_float(value: Any, default: float = 0.0) -> float:
    """Convert a scalar to float without leaking NaN/NA into UI calculations."""
    try:
        if pd.isna(value):
            return default
        result = float(value)
        return result if math.isfinite(result) else default
    except (TypeError, ValueError):
        return default


def metrics(frame: pd.DataFrame) -> dict[str, Any]:
    total = len(frame)
    if total == 0:
        return {"total": 0, "won": 0, "lost": 0, "open": 0, "closed": 0,
                "rate": None, "revenue": 0.0, "avg": None}
    stages = frame["deal_stage"].astype("string")
    won_n = int(stages.eq("Won").sum())
    lost_n = int(stages.eq("Lost").sum())
    open_n = int(stages.isin(["Prospecting", "Engaging"]).sum())
    closed_n = won_n + lost_n
    won_values = pd.to_numeric(frame.loc[stages.eq("Won").fillna(False), "close_value"], errors="coerce")
    revenue = safe_float(won_values.fillna(0).sum())
    avg = safe_float(won_values.mean(), default=float("nan")) if won_values.notna().any() else None
    rate = won_n / closed_n * 100 if closed_n else None
    return {"total": total, "won": won_n, "lost": lost_n, "open": open_n,
            "closed": closed_n, "rate": rate, "revenue": revenue, "avg": avg}


def breakdown(frame: pd.DataFrame, group_col: str) -> pd.DataFrame:
    columns = [group_col, "opportunities", "won", "lost", "won_revenue", "win_rate", "avg_won_deal"]
    if frame.empty or group_col not in frame.columns:
        return pd.DataFrame(columns=columns)
    work = frame.copy()
    work[group_col] = work[group_col].astype("string").fillna(UNASSIGNED).astype(str)
    is_won = work["deal_stage"].eq("Won").fillna(False)
    work["_won_value"] = work["close_value"].where(is_won, 0).fillna(0)
    work["_won_valid_value"] = work["close_value"].where(is_won)
    out = work.groupby(group_col, dropna=False).agg(
        opportunities=("opportunity_id", "count"),
        won=("deal_stage", lambda s: int(s.eq("Won").fillna(False).sum())),
        lost=("deal_stage", lambda s: int(s.eq("Lost").fillna(False).sum())),
        won_revenue=("_won_value", "sum"),
        avg_won_deal=("_won_valid_value", "mean"),
    ).reset_index()
    denominator = out["won"] + out["lost"]
    out["win_rate"] = (out["won"] / denominator.where(denominator.ne(0))) * 100
    return out.sort_values("won_revenue", ascending=False, kind="stable").reset_index(drop=True)


def delta_text(current: Any, prior: Any, mode: str = "percent", inverse: bool = False):
    if current is None or prior is None or pd.isna(current) or pd.isna(prior) or prior == 0:
        return None, "neutral"
    diff = current - prior
    if diff == 0:
        if mode == "points":
            return "— 0.00 pp vs prior", "neutral"
        return "— 0.0% vs prior", "neutral"
    if mode == "points":
        text = f"{'▲' if diff > 0 else '▼'} {abs(diff):.2f} pp vs prior"
    else:
        pct = diff / abs(prior) * 100
        text = f"{'▲' if diff > 0 else '▼'} {abs(pct):.1f}% vs prior"
    positive = diff < 0 if inverse else diff > 0
    state = "positive" if positive else "negative"
    return text, state


def monthly_series(frame: pd.DataFrame, date_col: str, value_col: str | None = None,
                   stage: str | None = None) -> pd.Series:
    """Continuous monthly series across the filtered date span, zero-filling gaps."""
    if frame.empty or date_col not in frame.columns:
        return pd.Series(dtype=float)
    valid = frame.loc[frame[date_col].notna()].copy()
    if valid.empty:
        return pd.Series(dtype=float)
    valid["_month"] = pd.to_datetime(valid[date_col]).dt.to_period("M").dt.to_timestamp()
    if stage is not None:
        valid = valid.loc[valid["deal_stage"].eq(stage)]
    if value_col is None:
        grouped = valid.groupby("_month").size()
    else:
        grouped = valid.groupby("_month")[value_col].sum(min_count=1).fillna(0)
    all_dates = frame[date_col].dropna()
    calendar = pd.date_range(all_dates.min().to_period("M").to_timestamp(),
                             all_dates.max().to_period("M").to_timestamp(), freq="MS")
    return grouped.reindex(calendar, fill_value=0).astype(float)


def sales_cycle(frame: pd.DataFrame) -> pd.DataFrame:
    """Closed opportunities with valid engagement/close dates and non-negative cycle."""
    if frame.empty:
        return pd.DataFrame(columns=["deal_stage", "cycle_days"])
    valid = frame.loc[
        frame["deal_stage"].isin(CLOSED_STAGES)
        & frame["engage_date"].notna()
        & frame["close_date"].notna()
        & (frame["close_date"] >= frame["engage_date"])
    ].copy()
    valid["cycle_days"] = (valid["close_date"] - valid["engage_date"]).dt.days
    return valid


def concentration(frame: pd.DataFrame, group_col: str, top_n: int) -> dict[str, float | None]:
    """Top-N revenue share. Missing entity labels are excluded from named entity share."""
    named = frame.loc[frame[group_col].notna()].copy() if group_col in frame.columns else frame.iloc[0:0]
    grouped = breakdown(named, group_col)
    total = safe_float(grouped["won_revenue"].sum()) if not grouped.empty else 0.0
    top_value = safe_float(grouped.head(top_n)["won_revenue"].sum()) if not grouped.empty else 0.0
    return {"share": (top_value / total * 100) if total > 0 else None,
            "top_value": top_value, "total_value": total}
