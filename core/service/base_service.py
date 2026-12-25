from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Optional
import pandas as pd


class BaseServicePlugin:
    def __init__(self, name: str, config: Optional[dict[str, Any]] = None, log_queue: Any = None, mode: str = 'live'):
        self.name = name
        self.mode = mode
        self.config = config or {}
        self.log_queue = log_queue

    def setup(self) -> None:
        pass

    def run(self, data: Any = None) -> Any:
        pass

    def teardown(self) -> None:
        pass

    def trigger_before(self, data: Any = None, strategy_name: str = "") -> None:
        self.trigger(data=data, strategy_name=strategy_name, trigger_name_postfix="before")

    def trigger_after(self, data: Any = None, strategy_name: str = "") -> None:
        self.trigger(data=data, strategy_name=strategy_name, trigger_name_postfix="after")

    def trigger(self, data: Any = None, strategy_name: str = "", trigger_name_postfix: str = "") -> None:
        if not self.log_queue:
            return
        if isinstance(data, pd.DataFrame):
            if data.empty:
                payload = {"index": None, "values": {}}
            else:
                last = data.iloc[-1]
                payload = {
                    "index": last.name.isoformat() if hasattr(last.name, "isoformat") else str(last.name),
                    "values": last.to_dict(),
                }
        else:
            payload = data
        log_data = {
            "timestamp": datetime.now().isoformat(),
            "service_name": self.name,
            "trigger_name": self.name + ".trigger_" + trigger_name_postfix,
            "strategy_name": strategy_name,
            "payload": payload
        }
        self.log_queue.log(log_data)


class BaseDataPlugin(BaseServicePlugin, ABC):
    """Contract for Data stage plugins returning an OHLCV DataFrame (or None)."""

    @abstractmethod
    def run(self, data: Any = None) -> Optional[pd.DataFrame]:
        raise NotImplementedError


class BaseExecutionPlugin(BaseServicePlugin, ABC):
    """Contract for Execution stage plugins consuming merged signal DataFrames."""

    @abstractmethod
    def run(self, data: Optional[pd.DataFrame] = None) -> Any:
        raise NotImplementedError


class BaseLogPlugin(BaseServicePlugin, ABC):
    """Contract for Log stage plugins flushing events from self.log_queue."""

    @abstractmethod
    def run(self, data: Any = None) -> None:
        raise NotImplementedError