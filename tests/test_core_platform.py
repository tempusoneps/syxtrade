from datetime import datetime
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pytest

from core.log_queue import TempusOnePsLogQueue
from core.plugins.data import CsvReplayDataPlugin, DnseDataPlugin
from core.plugins.execution import BrokerSimulator, SimulatorExecutionPlugin
from core.plugins.log import ConsoleLogPlugin, RotatingFileLogPlugin, TelegramLogPlugin
from core.service.base_service import (
    BaseDataPlugin,
    BaseExecutionPlugin,
    BaseLogPlugin,
    BaseServicePlugin,
)
from core.service.base_signal import SignalConfig, TempusOnePsSignal
from core.service_loader import load_services
from core.utils import validate_pipeline_config
import lib.stockHistory as stock_history
from strategies.base.data.replay_ohcl_dnse import DataReplayServiceExample
from strategies.base.execution.simple_worker import BrokerSimulator as BaseBrokerSimulator


class _BadReturnSignal(BaseServicePlugin):
    def run(self, data):
        return data  # raw DataFrame violates signal contract


def test_log_queue_lifecycle():
    q = TempusOnePsLogQueue()
    id1 = q.log({"msg": "a"})
    id2 = q.log({"msg": "b"})
    assert len(q.get_all()) == 2
    assert q.mask_done(id1) is True
    assert q.mask_done("missing-id") is False
    q.clear_done()
    assert [item["ID"] for item in q.get_all()] == [id2]
    q.clear_all()
    assert q.get_all() == []


def test_validate_pipeline_config_rejects_invalid_schemas():
    with pytest.raises(ValueError, match="JSON object"):
        validate_pipeline_config([])

    with pytest.raises(ValueError, match="Invalid timezone"):
        validate_pipeline_config({"timezone": "Not/A_Zone", "pipeline": {"data": []}})

    with pytest.raises(ValueError, match="non-empty 'pipeline'"):
        validate_pipeline_config({"pipeline": {}})

    with pytest.raises(ValueError, match="Unknown pipeline stage"):
        validate_pipeline_config({"pipeline": {"unknown": []}})

    with pytest.raises(ValueError, match="missing required non-empty string field 'path'"):
        validate_pipeline_config(
            {"pipeline": {"data": [{"name": "x", "class": "Y", "enabled": True}]}}
        )

    # Disabled entries are allowed without path/class
    cfg = validate_pipeline_config(
        {"pipeline": {"data": [{"name": "disabled", "enabled": False}]}}
    )
    assert "pipeline" in cfg


def test_load_services_skips_disabled_and_loads_builtin_plugins():
    cfg = {
        "pipeline": {
            "log": [
                {
                    "name": "builtin.console",
                    "path": "core.plugins.log",
                    "class": "ConsoleLogPlugin",
                    "enabled": True,
                },
                {
                    "name": "builtin.disabled",
                    "path": "non.existent.module",
                    "class": "DoesNotExist",
                    "enabled": False,
                },
            ]
        }
    }
    services = load_services(cfg, TempusOnePsLogQueue())
    assert len(services["log"]) == 1
    assert isinstance(services["log"][0], ConsoleLogPlugin)


def test_signal_runner_raises_clear_error_on_invalid_return_schema():
    df = pd.DataFrame(
        {"Open": [1.0], "High": [1.0], "Low": [1.0], "Close": [1.0], "Volume": [1]},
        index=pd.DatetimeIndex([pd.Timestamp("2026-01-02 09:00:00")], name="Date"),
    )
    runner = TempusOnePsSignal([_BadReturnSignal("bad")], TempusOnePsLogQueue())
    with pytest.raises(TypeError, match="must return a dict"):
        runner.run(df)


def test_stock_history_ticker_rollover_before_after_third_thursday_and_year_end(monkeypatch):
    vn_tz = ZoneInfo("Asia/Ho_Chi_Minh")

    class _FakeDatetime(datetime):
        _fixed = datetime(2026, 3, 10, 10, 0, tzinfo=vn_tz)

        @classmethod
        def now(cls, tz=None):
            return cls._fixed

    monkeypatch.setattr(stock_history, "datetime", _FakeDatetime)
    # Before 14th -> current month (2026-03)
    assert stock_history.get_this_month_ticker() == "VN30F2603"
    assert stock_history.get_new_vn30f1m_ticker() == "41I1G3000"

    # After 3rd Thursday in Dec 2026 (Dec 17 is 3rd Thursday; Dec 20 rolls to Jan 2027)
    _FakeDatetime._fixed = datetime(2026, 12, 20, 10, 0, tzinfo=vn_tz)
    assert stock_history.get_this_month_ticker() == "VN30F2701"
    assert stock_history.get_new_vn30f1m_ticker() == "41I1H1000"


def test_builtin_plugins_end_to_end(tmp_path, monkeypatch):
    # 1. CsvReplayDataPlugin
    csv_file = tmp_path / "sample.csv"
    pd.DataFrame(
        {
            "Date": ["2026-01-02 09:00:00", "2026-01-02 09:05:00", "2026-01-02 09:10:00"],
            "Open": [1300.0, 1301.0, 1302.0],
            "High": [1302.0, 1303.0, 1304.0],
            "Low": [1299.0, 1300.0, 1301.0],
            "Close": [1301.0, 1302.0, 1303.0],
            "Volume": [10, 20, 30],
        }
    ).to_csv(csv_file, index=False)

    log_queue = TempusOnePsLogQueue()
    data_plugin = CsvReplayDataPlugin(
        "csv",
        config={"csv_path": str(csv_file), "window_size": 2},
        log_queue=log_queue,
    )
    assert isinstance(data_plugin, BaseDataPlugin)
    data_plugin.setup()
    chunk = data_plugin.run()
    assert chunk is not None and len(chunk) == 2
    assert data_plugin.run() is None  # exhausted

    # 2. SimulatorExecutionPlugin + BrokerSimulator.set_symbol fix
    exec_plugin = SimulatorExecutionPlugin(
        "sim",
        config={"signal_column": "my_sig"},
        log_queue=log_queue,
    )
    assert isinstance(exec_plugin, BaseExecutionPlugin)
    exec_plugin.broker.set_symbol("VN30F1M")
    assert exec_plugin.broker.symbol == "VN30F1M"
    assert exec_plugin.broker.qty == 0

    chunk = chunk.copy()
    chunk["my_sig"] = SignalConfig.BUY_SIGNAL
    out = exec_plugin.run(chunk)
    assert out["order_side"] == "NB"
    assert exec_plugin.broker.is_long_open is True

    chunk["my_sig"] = SignalConfig.CLOSE_SIGNAL
    exec_plugin.run(chunk)
    assert exec_plugin.broker.has_opened_deal() is False

    # 3. RotatingFileLogPlugin
    log_path = tmp_path / "builtin.log"
    file_log = RotatingFileLogPlugin(
        "file",
        config={"log_path": str(log_path)},
        log_queue=log_queue,
    )
    assert isinstance(file_log, BaseLogPlugin)
    file_log.setup()
    try:
        log_queue.log({"val": np.float64(42.5)})
        file_log.run()
    finally:
        file_log.teardown()
    last = json.loads(log_path.read_text(encoding="utf-8").splitlines()[-1])
    assert last["log_data"]["val"] == 42.5

    # 4. TelegramLogPlugin filters triggers
    sent = []
    monkeypatch.setattr("core.plugins.log.send_telegram_message", lambda msg, timeout=5: sent.append(msg))
    tg_queue = TempusOnePsLogQueue()
    tg_queue.log({"trigger_name": "exec.trigger_before", "payload": "ignored"})
    tg_queue.log({"trigger_name": "exec.trigger_error", "payload": "alert!"})
    TelegramLogPlugin("tg", log_queue=tg_queue).run()
    assert sent == ["alert!"]


def test_builtin_dnse_data_plugin_retries(monkeypatch):
    sample_df = pd.DataFrame(
        {"Open": [1.0], "High": [1.0], "Low": [1.0], "Close": [1.0], "Volume": [1]},
        index=pd.DatetimeIndex([pd.Timestamp("2026-01-02 09:00:00")], name="Date"),
    )
    calls = {"n": 0}

    def flaky(**kwargs):
        calls["n"] += 1
        if calls["n"] < 2:
            raise RuntimeError("transient")
        return sample_df

    monkeypatch.setattr("core.plugins.data.get_vn30f1m_ohcl_history_data", flaky)
    monkeypatch.setattr("core.plugins.data.time.sleep", lambda _: None)

    plugin = DnseDataPlugin("dnse", config={"retries": 3, "retry_delay": 0}, log_queue=TempusOnePsLogQueue())
    df = plugin.run()
    assert calls["n"] == 2
    assert df is not None and len(df) == 1


def test_strategies_base_bugfixes():
    # Bugfix #14a: BrokerSimulator.set_symbol assigns self.symbol (not self.qty)
    sim = BaseBrokerSimulator()
    sim.set_symbol("VN30F1M")
    assert sim.symbol == "VN30F1M"
    assert sim.qty == 0

    # Bugfix #14b: DataReplayServiceExample.run returns None instead of calling exit()
    replay = DataReplayServiceExample("replay", log_queue=TempusOnePsLogQueue())
    replay.df = pd.DataFrame(
        {"Close": [1.0, 2.0]},
        index=pd.DatetimeIndex([pd.Timestamp("2026-01-02 09:00:00"), pd.Timestamp("2026-01-02 09:05:00")]),
    )
    replay.to_row = 2
    assert replay.run() is None


def test_vnps_live_worker_uses_vnbrokers_and_reads_credentials(tmp_path, monkeypatch):
    from vnbrokers.entrade import Broker as EntradeBroker
    from strategies.vnps.execution.live_worker import DnseWorkerExecutionService

    # Avoid reading any real local .env file during unit tests
    monkeypatch.setattr("strategies.vnps.execution.live_worker.load_dotenv", lambda: False)
    for key in (
        "ENTRADE_INVESTOR_ID",
        "ENTRADE_INVESTOR_ACCOUNT_ID",
        "ENTRADE_BEARER_TOKEN",
        "ENTRADE_TOKEN_FILE",
        "ENTRADE_BANK_MARGIN_PORTFOLIO_ID",
    ):
        monkeypatch.delenv(key, raising=False)

    # 1. Token loaded from ENTRADE_TOKEN_FILE + env credentials
    token_path = tmp_path / "entrade_token.txt"
    token_path.write_text("  jwt-token-from-file \n", encoding="utf-8")
    monkeypatch.setenv("ENTRADE_INVESTOR_ID", "00010011111")
    monkeypatch.setenv("ENTRADE_INVESTOR_ACCOUNT_ID", "00010011112")
    monkeypatch.setenv("ENTRADE_TOKEN_FILE", str(token_path))
    monkeypatch.setenv("ENTRADE_BANK_MARGIN_PORTFOLIO_ID", "456")

    worker = DnseWorkerExecutionService("vnps.live_worker", log_queue=TempusOnePsLogQueue())
    broker = worker._create_broker("VN30F2612")
    assert isinstance(broker, EntradeBroker)
    assert broker.symbol == "VN30F2612"
    assert broker.investorId == "00010011111"
    assert broker.investorAccountId == "00010011112"
    assert broker.bearer_token == "jwt-token-from-file"
    assert broker.bankMarginPortfolioId == 456

    # 2. Missing credentials triggers error log cleanly without crashing on None broker
    monkeypatch.delenv("ENTRADE_TOKEN_FILE", raising=False)
    log_queue = TempusOnePsLogQueue()
    worker_missing = DnseWorkerExecutionService("vnps.live_worker", log_queue=log_queue)
    df = pd.DataFrame(
        {"Close": [1300.0]},
        index=pd.DatetimeIndex([pd.Timestamp("2026-01-02 09:05:00")], name="Date"),
    )
    worker_missing.run(df)
    error_events = [e["log_data"] for e in log_queue.get_all() if e["log_data"]["trigger_name"].endswith("trigger_error")]
    assert len(error_events) == 2
    assert "Missing Entrade broker configuration" in error_events[0]["payload"]
    assert error_events[1]["payload"]["symbol"] is None
