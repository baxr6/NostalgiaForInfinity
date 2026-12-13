"""Long signals can be moved to the Grind First mode from the config."""

from unittest.mock import MagicMock

import pytest
from freqtrade.enums import RunMode

from NostalgiaForInfinityX8 import NostalgiaForInfinityX8
from tests.unit import test_NFIX8_liquidation_rescue
from tests.unit.test_NFIX8_liquidation_rescue import NOW


rescue_case = test_NFIX8_liquidation_rescue.rescue_case
TAGS = ["201", "41", "43", "173"]


@pytest.mark.parametrize(
  "config,expected",
  [({}, ["201"]), ({"nfi_parameters": {"long_grind_first_mode_tags": TAGS}}, TAGS)],
  ids=["default", "config"],
)
def test_tags_are_read_from_the_config(tmp_path, config, expected):
  base = {
    "exchange": {"name": "binance"},
    "runmode": RunMode.BACKTEST,
    "user_data_dir": tmp_path,
    "stake_currency": "USDT",
    "trading_mode": "futures",
  }
  assert NostalgiaForInfinityX8(base | config).long_grind_first_mode_tags == expected
  assert NostalgiaForInfinityX8.long_grind_first_mode_tags == ["201"]


@pytest.mark.parametrize("rescue_case", [(False, 3)], indirect=True)
@pytest.mark.parametrize(
  "tag,listed,expected,version",
  [
    ("41", False, 750.0, "system_v4"),
    ("41", True, 200.0, "system_v4_1"),
    ("43", True, 200.0, "system_v4_1"),
    ("173", True, 200.0, "system_v4_1"),
    ("41 173", True, 200.0, "system_v4_1"),
    ("1", True, 750.0, "system_v4"),
    ("1 41", True, 750.0, "system_v4"),
    ("41 61", True, 250.0, "system_v4"),  # the rebuy signal decides
    ("201", False, 200.0, "system_v4_1"),
  ],
)
def test_listed_signals_use_the_mode(rescue_case, tag, listed, expected, version):
  strategy, trade = rescue_case
  if listed:
    strategy.long_grind_first_mode_tags = TAGS
  strategy.is_backtest_mode = MagicMock(return_value=True)
  trade.enter_tag = tag
  stake = strategy.custom_stake_amount(
    pair=trade.pair,
    current_time=NOW,
    current_rate=100.0,
    proposed_stake=1000.0,
    min_stake=5.0,
    max_stake=10000.0,
    leverage=3.0,
    entry_tag=tag,
    side="long",
  )
  assert stake == pytest.approx(expected)
  strategy.order_filled(trade.pair, trade, trade.orders[0], NOW)
  assert trade.get_custom_data("system_version") == version
