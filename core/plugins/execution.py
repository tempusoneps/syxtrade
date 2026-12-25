from typing import Any, Optional

import pandas as pd

from core.service.base_service import BaseExecutionPlugin
from core.service.base_signal import SignalConfig
from core.utils import now_tz

LONG_DEAL_TYPE = "NB"
SHORT_DEAL_TYPE = "NS"


class BrokerSimulator:
    """In-memory broker simulator for paper/replay execution."""

    def __init__(self) -> None:
        self.symbol = ""
        self.entry_price = 0.0
        self.exit_price = 0.0
        self.entry_time = ""
        self.exit_time = ""
        self.is_long_open = False
        self.is_short_open = False
        self.mode = "dev"
        self.qty = 0
        self.stoploss = 0.0
        self.trailing_sl = 0.0
        self.take_profit = 0.0
        self.deal_id = 0

    def set_qty(self, new_qty: int) -> None:
        self.qty = new_qty

    def set_symbol(self, symbol: str) -> None:
        self.symbol = symbol

    def set_stoploss(self, price: float) -> None:
        self.stoploss = price

    def set_trailing_sl(self, price: float) -> None:
        self.trailing_sl = price

    def set_take_profit(self, price: float) -> None:
        self.take_profit = price

    def has_opened_deal(self) -> bool:
        return bool(self.is_short_open or self.is_long_open)

    def open_long_deal(self, price: float) -> None:
        self.entry_time = now_tz().strftime("%Y-%m-%d %H:%M:%S")
        self.is_long_open = True
        self.is_short_open = False
        self.entry_price = price

    def open_short_deal(self, price: float) -> None:
        self.entry_time = now_tz().strftime("%Y-%m-%d %H:%M:%S")
        self.is_short_open = True
        self.is_long_open = False
        self.entry_price = price

    def close_all_open_deal(self, current_price: float) -> None:
        if not self.has_opened_deal():
            return
        self.entry_time = ""
        self.qty = 0
        self.exit_price = current_price
        self.exit_time = now_tz().strftime("%Y-%m-%d %H:%M:%S")
        self.is_long_open = False
        self.is_short_open = False


class SimulatorExecutionPlugin(BaseExecutionPlugin):
    """Built-in simulator execution plugin driven by a configurable signal column."""

    def __init__(self, name: str, config: Optional[dict[str, Any]] = None, log_queue: Any = None, mode: str = "live"):
        super().__init__(name, config=config, log_queue=log_queue, mode=mode)
        self.broker = BrokerSimulator()

    def run(self, data: Optional[pd.DataFrame] = None) -> dict[str, Any]:
        strategy_name = str(self.config.get("strategy_name", self.name))
        signal_col = str(self.config.get("signal_column", "signal"))
        self.trigger_before(data, strategy_name)
        output: dict[str, Any] = {}

        if data is not None and len(data) > 0:
            last_data = data.iloc[-1]
            signal = last_data.get(signal_col, SignalConfig.NO_SIGNAL)
            current_price = last_data["Close"]
            if current_price:
                if signal == SignalConfig.BUY_SIGNAL:
                    self.broker.open_long_deal(current_price)
                    output = {"price": current_price, "signal": signal, "order_side": LONG_DEAL_TYPE}
                elif signal == SignalConfig.SELL_SIGNAL:
                    self.broker.open_short_deal(current_price)
                    output = {"price": current_price, "signal": signal, "order_side": SHORT_DEAL_TYPE}
                elif signal in (SignalConfig.CLOSE_SIGNAL, SignalConfig.CLOSE_BUY_SIGNAL, SignalConfig.CLOSE_SELL_SIGNAL):
                    if self.broker.has_opened_deal():
                        self.broker.close_all_open_deal(current_price)
                        output = {"price": current_price, "signal": signal}
            self.trigger_after(output, strategy_name)

        return output
