import sys
import unittest
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from nexora_logic import UNASSIGNED, breakdown, concentration, delta_text, metrics, monthly_series, sales_cycle


class NexoraLogicTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame({
            "opportunity_id": [1, 2, 3, 4, 5, 6],
            "deal_stage": ["Won", "Lost", "Prospecting", "Won", "Won", None],
            "close_value": [100.0, 0.0, None, 200.0, None, None],
            "account": ["A", "A", None, "B", "B", None],
            "sales_agent": ["Rep A", "Rep B", "Rep A", "Rep A", "Rep B", None],
            "engage_date": pd.to_datetime([
                "2017-01-01", "2017-01-02", None, "2017-03-01", "2017-04-01", "2017-01-01"
            ]),
            "close_date": pd.to_datetime([
                "2017-01-11", "2017-01-12", None, "2017-03-21", "2017-03-15", None
            ]),
            "effective_date": pd.to_datetime([
                "2017-01-11", "2017-01-12", None, "2017-03-21", "2017-03-15", None
            ]),
        })

    def test_metrics_use_closed_deals_for_win_rate(self):
        result = metrics(self.frame)
        self.assertEqual(result["total"], 6)
        self.assertEqual(result["won"], 3)
        self.assertEqual(result["lost"], 1)
        self.assertEqual(result["open"], 1)
        self.assertAlmostEqual(result["rate"], 75.0)
        self.assertEqual(result["revenue"], 300.0)
        self.assertEqual(result["avg"], 150.0)

    def test_no_closed_deals_returns_no_rate(self):
        result = metrics(self.frame[self.frame["deal_stage"] == "Prospecting"])
        self.assertIsNone(result["rate"])
        self.assertIsNone(result["avg"])

    def test_breakdown_preserves_unassigned_and_uses_na_for_no_closed(self):
        result = breakdown(self.frame, "account")
        self.assertIn(UNASSIGNED, result["account"].tolist())
        unassigned = result.loc[result["account"].eq(UNASSIGNED)].iloc[0]
        self.assertTrue(pd.isna(unassigned["win_rate"]))

    def test_monthly_series_fills_missing_months_with_zero(self):
        series = monthly_series(self.frame, "close_date", value_col="close_value", stage="Won")
        self.assertEqual(len(series), 3)
        self.assertEqual(series.iloc[0], 100.0)
        self.assertEqual(series.iloc[1], 0.0)
        self.assertEqual(series.iloc[2], 200.0)

    def test_sales_cycle_excludes_open_and_invalid_sequences(self):
        sample = self.frame.copy()
        sample.loc[4, "close_date"] = pd.Timestamp("2017-03-01")
        result = sales_cycle(sample)
        self.assertTrue(result["deal_stage"].isin(["Won", "Lost"]).all())
        self.assertTrue((result["cycle_days"] >= 0).all())
        self.assertEqual(len(result), 3)

    def test_concentration_excludes_unassigned_accounts(self):
        result = concentration(self.frame, "account", 1)
        self.assertEqual(result["total_value"], 300.0)
        self.assertEqual(result["top_value"], 200.0)
        self.assertAlmostEqual(result["share"], 200 / 300 * 100)

    def test_delta_handles_unavailable_comparison(self):
        self.assertEqual(delta_text(None, 0), (None, "neutral"))
        self.assertEqual(delta_text(5, 0), (None, "neutral"))

    def test_unchanged_comparison_is_neutral(self):
        text, state = delta_text(5, 5)
        self.assertEqual(state, "neutral")
        self.assertEqual(text, "— 0.0% vs prior")

        text, state = delta_text(5, 5, mode="points")
        self.assertEqual(state, "neutral")
        self.assertEqual(text, "— 0.00 pp vs prior")

        self.assertEqual(delta_text(5, 5, inverse=True)[1], "neutral")


if __name__ == "__main__":
    unittest.main(verbosity=2)
