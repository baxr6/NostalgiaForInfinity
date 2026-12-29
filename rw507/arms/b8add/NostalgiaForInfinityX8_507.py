from datetime import datetime

from freqtrade.persistence import Order, Trade
from NostalgiaForInfinityX8 import NostalgiaForInfinityX8


class NostalgiaForInfinityX8_507(NostalgiaForInfinityX8):
  """NostalgiaForInfinityX8 plus one rule: close the whole trade once de-risk level 2 has filled.

  Keep this file next to NostalgiaForInfinityX8.py, which stays unchanged and keeps getting its updates.
  Trades opened before this file was in use are not marked, so the rule never touches them.
  """

  derisk_level_2_exit_key = "derisk_level_2_exit"

  def version(self) -> str:
    return f"NostalgiaForInfinityX8_L2 {super().version()}-l2.1"

  def order_filled(self, pair: str, trade: Trade, order: Order, current_time: datetime, **kwargs) -> None:
    super().order_filled(pair, trade, order, current_time, **kwargs)
    # Mark new trades on their first entry. The mark is stored with the trade and survives restarts.
    if trade.nr_of_successful_entries == 1 and trade.nr_of_successful_exits == 0:
      trade.set_custom_data(key=self.derisk_level_2_exit_key, value=True)

  def custom_exit(
    self, pair: str, trade: Trade, current_time: datetime, current_rate: float, current_profit: float, **kwargs
  ):
    if any(
      (order.ft_order_tag or "").split(" ", 1)[0] == "derisk_level_2"
      for order in trade.select_filled_orders(trade.exit_side)
    ) and trade.get_custom_data(key=self.derisk_level_2_exit_key):
      return f"exit_derisk_level_2 ( {trade.enter_tag or 'empty'})"
    return super().custom_exit(pair, trade, current_time, current_rate, current_profit, **kwargs)
