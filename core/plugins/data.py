from datetime import timedelta
from pathlib import Path
import time
from typing import Any, Optional

import pandas as pd

from core.service.base_service import BaseDataPlugin
from core.utils import now_tz
from lib.stockHistory import get_vn30f1m_ohcl_history_data


class CsvReplayDataPlugin(BaseDataPlugin):
    """Built-in CSV replay data plugin for local simulation/testing."""

    def __init__(self, name: str, config: Optional[dict[str, Any]] = None, log_queue: Any = None, mode: str = "live"):
        super().__init__(name, config=config, log_queue=log_queue, mode=mode)
        self.start_from = 0
        self.df: Optional[pd.DataFrame] = None

    def setup(self) -> None:
        csv_path = self.config.get("csv_path")
        if not csv_path:
            raise ValueError(f"[{self.name}] Missing required config field 'csv_path'.")
        path = Path(csv_path)
        if not path.is_file():
            raise FileNotFoundError(f"[{self.name}] CSV file not found: {path}")
        raw = pd.read_csv(path)
        raw["Date"] = pd.to_datetime(raw["Date"])
        self.df = raw.set_index("Date")

    def run(self, data: Any = None) -> Optional[pd.DataFrame]:
        if self.df is None:
            return None
        window_size = int(self.config.get("window_size", 350))
        strategy_name = str(self.config.get("strategy_name", self.name))
        to_row = self.start_from + window_size
        if to_row < len(self.df):
            self.start_from += 1
            chunk = self.df.iloc[:to_row]
            self.trigger_after(chunk, strategy_name)
            return chunk
        return None


class DnseDataPlugin(BaseDataPlugin):
    """Built-in OHLCV data plugin fetching from DNSE/SSI/VPS/VNDirect."""

    def run(self, data: Any = None) -> Optional[pd.DataFrame]:
        current_time = now_tz()
        if self.config.get("check_trading_hours", False):
            system_min = current_time.hour * 60 + current_time.minute
            in_session = (
                (9 * 60 <= system_min <= 11 * 60 + 30)
                or (13 * 60 < system_min <= 14 * 60 + 30)
                or system_min == 14 * 60 + 45
            )
            if not in_session:
                self.trigger_after(None, str(self.config.get("strategy_name", self.name)))
                return None

        df = self.get_stock_data()
        self.trigger_after(df, str(self.config.get("strategy_name", self.name)))
        return df

    def get_stock_data(self) -> Optional[pd.DataFrame]:
        ticker = str(self.config.get("ticker", "VN30F1M"))
        resolution = self.config.get("resolution", 5)
        lookback_days = int(self.config.get("lookback_days", 365))
        broker = str(self.config.get("broker", "DNSE"))
        retries = int(self.config.get("retries", 15))
        retry_delay = float(self.config.get("retry_delay", 2.0))

        from_ts = int((now_tz() - timedelta(days=lookback_days)).timestamp())
        for attempt in range(retries):
            try:
                data = get_vn30f1m_ohcl_history_data(
                    ticker=ticker,
                    resolution=resolution,
                    from_=from_ts,
                    broker=broker,
                )
                if data is not None and not data.empty:
                    return data
            except Exception:
                pass
            if attempt < retries - 1:
                time.sleep(retry_delay)
        return None
