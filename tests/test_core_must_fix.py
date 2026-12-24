import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import requests

from core.log_queue import TempusOnePsLogQueue
from core.scheduler import Scheduler
from core.service.base_service import BaseServicePlugin
from core.service.base_signal import TempusOnePsSignal
from core.utils import DEFAULT_TIMEZONE, load_config, now_tz
import lib.stockHistory as stock_history
import lib.telegram_api as telegram_api
import run as run_module
from scripts.validate_config import get_config_path, validate_config
from strategies.base.data.vn30f1m_dnse import DataServiceDNSE
from strategies.base.log.storage_file import ExampleLogFileService
from strategies.vnps.log.to_file import LogFileService


class _DummySignalPlugin(BaseServicePlugin):
    def __init__(self, name, col_name, value):
        super().__init__(name)
        self.col_name = col_name
        self.value = value

    def run(self, data):
        data[self.col_name] = self.value
        return {
            "data": data[[self.col_name]],
            "meta_data": {"service_name": self.name},
        }


def _load_run_cron_module():
    spec = importlib.util.spec_from_file_location("run_cron", Path("run-cron.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_run_cron_arg_parser_supports_strategy_and_mod_alias():
    mod = _load_run_cron_module()
    args_short = mod.build_arg_parser().parse_args(["-s", "base"])
    args_long = mod.build_arg_parser().parse_args(["--strategy", "base"])
    args_alias = mod.build_arg_parser().parse_args(["--mod", "base"])

    assert args_short.strategy == "base"
    assert args_long.strategy == "base"
    assert args_alias.strategy == "base"

    cfg = load_config(args_short, TempusOnePsLogQueue())
    assert "pipeline" in cfg


def test_validate_config_uses_strategies_directory():
    cfg_path = get_config_path("base")
    assert cfg_path.as_posix().endswith("strategies/base/config/config.json")
    assert validate_config(cfg_path) is True


def test_scheduler_survives_callback_exception_and_stops_cleanly():
    calls = []

    def flaky_callback():
        calls.append(len(calls) + 1)
        if len(calls) == 1:
            raise RuntimeError("transient network error")
        return False

    scheduler = Scheduler(interval=0.01, callback=flaky_callback, mode="dev")
    scheduler.start()
    assert calls == [1, 2]
    assert scheduler.timezone == DEFAULT_TIMEZONE


def test_pipeline_tick_flushes_error_log_and_clears_queue():
    flushed = []

    class FailingData(BaseServicePlugin):
        def run(self, data=None):
            raise RuntimeError("DNSE timeout")

    class CaptureLog(BaseServicePlugin):
        def run(self, data=None):
            flushed.extend(self.log_queue.get_all())

    log_queue = TempusOnePsLogQueue()
    services = {
        "data": [FailingData("data", log_queue=log_queue)],
        "signals": [],
        "execution": [],
        "log": [CaptureLog("log", log_queue=log_queue)],
    }
    tops = TempusOnePsSignal([], log_queue)

    result = run_module.execute_pipeline_tick(services, tops, log_queue, strategy_name="test")
    assert result is None
    assert len(flushed) == 1
    assert flushed[0]["log_data"]["trigger_name"] == "pipeline.trigger_error"
    assert "DNSE timeout" in flushed[0]["log_data"]["payload"]
    assert log_queue.get_all() == []


def test_now_tz_returns_vietnam_timezone():
    dt = now_tz()
    assert dt.tzinfo is not None
    assert dt.utcoffset().total_seconds() == 7 * 3600


def test_stock_history_raises_on_http_error_and_converts_utc_to_vn_time(monkeypatch):
    def fake_timeout(params):
        raise requests.exceptions.Timeout("timed out")

    monkeypatch.setattr(stock_history, "get_data_from_dnse", fake_timeout)
    with pytest.raises(RuntimeError, match="Request to DNSE failed"):
        stock_history.get_vn30f1m_ohcl_history_data(broker="DNSE")

    monkeypatch.setattr(
        stock_history,
        "get_data_from_dnse",
        lambda params: SimpleNamespace(status_code=502, json=lambda: {}),
    )
    with pytest.raises(RuntimeError, match="HTTP 502"):
        stock_history.get_vn30f1m_ohcl_history_data(broker="DNSE")

    # 2026-01-02 02:00:00 UTC == 2026-01-02 09:00:00 Asia/Ho_Chi_Minh
    utc_ts = 1767319200
    payload = {
        "t": [utc_ts],
        "o": [1300.0],
        "h": [1305.0],
        "l": [1299.0],
        "c": [1302.5],
        "v": [100],
    }
    monkeypatch.setattr(
        stock_history,
        "get_data_from_dnse",
        lambda params: SimpleNamespace(status_code=200, json=lambda: payload),
    )
    df = stock_history.get_vn30f1m_ohcl_history_data(broker="DNSE")
    assert len(df) == 1
    assert df.index[0] == pd.Timestamp("2026-01-02 09:00:00")
    assert df.index.tz is None


def test_base_dnse_data_service_retries_on_error(monkeypatch):
    attempts = {"count": 0}
    sample_df = pd.DataFrame(
        {"Open": [1.0], "High": [1.0], "Low": [1.0], "Close": [1.0], "Volume": [1]},
        index=pd.DatetimeIndex([pd.Timestamp("2026-01-02 09:00:00")], name="Date"),
    )

    def flaky_fetch(**kwargs):
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise RuntimeError("HTTP 502")
        return sample_df

    monkeypatch.setattr("strategies.base.data.vn30f1m_dnse.get_vn30f1m_ohcl_history_data", flaky_fetch)
    monkeypatch.setattr("strategies.base.data.vn30f1m_dnse.time.sleep", lambda _: None)

    svc = DataServiceDNSE("dnse", log_queue=TempusOnePsLogQueue())
    df = svc.get_stock_data()
    assert attempts["count"] == 3
    assert len(df) == 1


def test_telegram_api_uses_post_json_timeout_and_env(monkeypatch):
    captured = {}

    class DummyResp:
        def raise_for_status(self):
            captured["checked"] = True

    def fake_post(url, json=None, timeout=None):
        captured["url"] = url
        captured["json"] = json
        captured["timeout"] = timeout
        return DummyResp()

    monkeypatch.setenv("TELEGRAM_BOT_ID", "123")
    monkeypatch.setenv("TELEGRAM_BOT_KEY", "secret")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "456")
    monkeypatch.setattr(telegram_api.requests, "post", fake_post)

    msg = "Error & alert #1 100%"
    telegram_api.send_telegram_message(msg, timeout=7)

    assert captured["url"] == "https://api.telegram.org/bot123:secret/sendMessage"
    assert captured["json"] == {"chat_id": "456", "text": msg}
    assert captured["timeout"] == 7
    assert captured["checked"] is True


@pytest.mark.parametrize("cls", [ExampleLogFileService, LogFileService])
def test_file_log_services_rotate_and_serialize_numpy_types(tmp_path, cls):
    log_queue = TempusOnePsLogQueue()
    log_path = tmp_path / "test.log"
    svc = cls("file_log", config={"log_path": str(log_path)}, log_queue=log_queue)
    svc.setup()
    try:
        log_queue.log({
            "price": np.float64(1350.5),
            "ts": pd.Timestamp("2026-01-02 09:05:00"),
        })
        svc.run()
    finally:
        svc.teardown()

    lines = log_path.read_text(encoding="utf-8").splitlines()
    last_record = json.loads(lines[-1])
    assert last_record["log_data"]["price"] == 1350.5
    assert "2026-01-02" in last_record["log_data"]["ts"]


def test_signal_runner_single_in_process_and_multi_spawn():
    df = pd.DataFrame(
        {"Open": [10.0, 11.0], "High": [12.0, 13.0], "Low": [9.0, 10.0], "Close": [11.0, 12.0], "Volume": [100, 200]},
        index=pd.DatetimeIndex(
            [pd.Timestamp("2026-01-02 09:00:00"), pd.Timestamp("2026-01-02 09:05:00")],
            name="Date",
        ),
    )

    # Single signal runs in-process without spawning mp.Pool
    s1 = _DummySignalPlugin("s1", "sig_a", 1)
    single_runner = TempusOnePsSignal([s1], TempusOnePsLogQueue())
    single_runner.setup()
    assert single_runner._pool is None
    out_single = single_runner.run(df)
    single_runner.teardown()
    assert list(out_single["sig_a"]) == [1, 1]

    # Multiple signals use spawn pool and merge columns
    s2 = _DummySignalPlugin("s2", "sig_b", 2)
    multi_runner = TempusOnePsSignal([s1, s2], TempusOnePsLogQueue())
    multi_runner.setup()
    try:
        assert multi_runner._pool is not None
        out_multi = multi_runner.run(df)
    finally:
        multi_runner.teardown()
    assert list(out_multi["sig_a"]) == [1, 1]
    assert list(out_multi["sig_b"]) == [2, 2]
