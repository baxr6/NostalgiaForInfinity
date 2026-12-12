from collections import defaultdict

import pytest

from NostalgiaForInfinityX8 import NostalgiaForInfinityX8


@pytest.mark.parametrize("scenario", ["off", "dip", "shallow_dip", "grind_open"])
def test_g28_dip_grind_entry(scenario):
  strategy = NostalgiaForInfinityX8.__new__(NostalgiaForInfinityX8)
  strategy.system_v4_grind_g28_enable = scenario != "off"
  strategy._grind_entry_tag = ""
  # Only the g28 columns are set; every other block reads NaN and stays false.
  candle = defaultdict(
    lambda: float("nan"),
    {
      "protections_long_global": True,
      "enter_long": False,
      "close": 97.0 if scenario == "shallow_dip" else 96.0,
      "close_max_48": 100.0,
    },
  )
  num_open_grinds_and_buybacks = 1 if scenario == "grind_open" else 0

  result = strategy.long_grind_entry_v4(candle, candle, num_open_grinds_and_buybacks, -0.05, -0.05, 0.0, False)

  # g28 needs the switch, no grind open and a close at least 3.5% under the 48-candle high.
  fires = scenario == "dip"
  assert result is fires
  assert strategy._grind_entry_tag == ("g28" if fires else "")
