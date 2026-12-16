from collections import defaultdict
from unittest.mock import MagicMock

import pandas as pd
import pytest

from NostalgiaForInfinityX8 import NostalgiaForInfinityX8
from tests.unit import test_NFIX8_v4_grind_funding as funding_tests

adjust = funding_tests.adjust
fill = funding_tests.fill
v4_case = funding_tests.v4_case


@pytest.fixture
def level():
  return 1


@pytest.fixture
def g28_case(v4_case):
  strategy, trade, _ = v4_case
  if trade.is_short:
    pytest.skip("g28 is long only")

  def signal(*args):
    strategy._grind_entry_tag = "g28"
    return True

  strategy.system_v4_grind_1_use_derisk = False
  strategy.long_grind_entry_v4 = MagicMock(side_effect=signal)
  return v4_case


@pytest.mark.parametrize("scenario", ["off", "dip", "exact_dip", "shallow_dip", "grind_open", "weak_trend"])
def test_g28_deep_dip_grind_entry(scenario):
  strategy = NostalgiaForInfinityX8.__new__(NostalgiaForInfinityX8)
  strategy.system_v4_grind_g28_enable = scenario != "off"
  strategy._grind_entry_tag = ""
  # Only the g28 columns are set; every other block reads NaN and stays false.
  candle = defaultdict(
    lambda: float("nan"),
    {
      "protections_long_global": True,
      "enter_long": False,
      "close": {"shallow_dip": 91.0, "exact_dip": 90.0}.get(scenario, 89.0),
      "high_max_12_4h": 100.0,
      "ADX_14_4h": 20.0 if scenario == "weak_trend" else 30.0,
      "RSI_14_15m": 30.0,
      "RSI_3_1h": 30.0,
      "RSI_3_4h": 30.0,
      "ROC_9_1h": -5.0,
      "ROC_9_4h": -5.0,
      "STOCHRSIk_14_14_3_3_4h": 30.0,
    },
  )
  num_open_grinds_and_buybacks = 1 if scenario == "grind_open" else 0

  result = strategy.long_grind_entry_v4(candle, candle, num_open_grinds_and_buybacks, -0.05, -0.05, 0.0, False)

  # g28 needs the switch, no grind open, a close at least 10% under the 2 day high and the 4h ADX above 23.
  fires = scenario in ("dip", "exact_dip")
  assert result is fires
  assert strategy._grind_entry_tag == ("g28" if fires else "")


def test_g28_keeps_its_size_after_a_fallback_tag(g28_case):
  strategy, trade, _ = g28_case
  for n, stake in ((4, 0.10), (5, 0.05)):
    setattr(strategy, f"system_v4_grind_{n}_enable", True)
    for market in ("spot", "futures"):
      name = f"system_v4_grind_{n}_stakes_{market}"
      setattr(strategy, name, [stake] * len(getattr(strategy, name)))
  # grind 4 fires its own fallback and replaces the tag, grind 5 only has the cached g28 signal.
  candle = {
    "close": 86.0,
    "RSI_3": 6.0,
    "RSI_3_15m": 11.0,
    "RSI_14": 29.0,
    "EMA_20": 95.0,
    "AROONU_14": 100.0,
  }
  strategy.dp._set_cached_df(trade.pair, "5m", pd.DataFrame([candle, candle]), strategy.config["candle_type_def"])

  # 50 is the plain grind 5 size and 75 the g28 size, grind 1 (225) and grind 4 (100) never fit.
  assert adjust(g28_case, 60.0 / trade.leverage) is None
  assert adjust(g28_case, 80.0 / trade.leverage) == (pytest.approx(75.0 / trade.leverage), "grind_5_entry g28")


def test_g28_limit_counts_filled_orders_only(g28_case):
  strategy, trade, _ = g28_case
  proposal = (pytest.approx(225.0 / trade.leverage), "grind_1_entry g28")

  # Proposals without an order, as in the paused state, and a canceled order use no quota.
  for _ in range(3):
    assert adjust(g28_case, 1000.0) == proposal
  fill(trade, trade.entry_side, 1.0, 100.0, "grind_1_entry g28", filled=0.0)
  assert adjust(g28_case, 1000.0) == proposal

  fill(trade, trade.entry_side, 1.0, 100.0, "grind_1_entry g28")
  assert adjust(g28_case, 1000.0) == proposal
  fill(trade, trade.entry_side, 1.0, 100.0, "grind_1_entry g28")
  assert adjust(g28_case, 1000.0) is None


def test_g28_order_is_sold_as_its_grind(g28_case):
  strategy, trade, _ = g28_case
  strategy.long_grind_entry_v4 = MagicMock(return_value=False)
  strategy.system_v4_grind_1_use_derisk = True
  trade.orders[-1].ft_order_tag = "grind_1_entry g28"

  result = adjust(g28_case, 1000.0)

  assert result == (pytest.approx(-100.0 / trade.leverage), f"grind_1_derisk {trade.orders[-1].id}")
