from collections import defaultdict

import pytest

from NostalgiaForInfinityX8 import NostalgiaForInfinityX8


@pytest.mark.parametrize("scenario", ["off", "dip", "shallow_dip", "grind_open", "weak_trend"])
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
      "close": 91.0 if scenario == "shallow_dip" else 89.0,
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
  fires = scenario == "dip"
  assert result is fires
  assert strategy._grind_entry_tag == ("g28" if fires else "")
