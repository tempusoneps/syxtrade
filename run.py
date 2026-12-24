import argparse
import signal
import sys
import traceback

from core.utils import DEFAULT_TIMEZONE, load_config, now_tz
from core.service_loader import load_services
from core.scheduler import Scheduler
from core.log_queue import TempusOnePsLogQueue
from core.service.base_signal import TempusOnePsSignal


def _flush_logs(services, log_queue):
    for se in services.get("log", []):
        try:
            se.run()
        except Exception:
            traceback.print_exc(file=sys.stderr)


def _teardown_all(tops, services):
    try:
        tops.teardown()
    except Exception:
        traceback.print_exc(file=sys.stderr)
    for group in services.values():
        for s in group:
            try:
                s.teardown()
            except Exception:
                traceback.print_exc(file=sys.stderr)


def execute_pipeline_tick(services, tops, log_queue, strategy_name="", timezone=DEFAULT_TIMEZONE):
    try:
        # 1. DATA
        df = None
        for se in services.get("data", []):
            df = se.run()

        if df is None or (hasattr(df, "empty") and df.empty):
            return False  # báo scheduler dừng loop (data exhausted) ở interval mode

        # 2. SIGNALS — dùng pool đã có sẵn
        signals_output = tops.run(df)

        # 3. EXECUTION
        for se in services.get("execution", []):
            se.run(signals_output)

        return True
    except Exception as exc:
        traceback.print_exc(file=sys.stderr)
        log_queue.log({
            "timestamp": now_tz(timezone).isoformat(),
            "service_name": "pipeline",
            "trigger_name": "pipeline.trigger_error",
            "strategy_name": strategy_name,
            "payload": str(exc),
        })
        return None
    finally:
        # 4. LOG — luôn flush kể cả khi tick lỗi để nhận alert
        _flush_logs(services, log_queue)
        # 5. clear log queue
        log_queue.clear_all()


def main():
    parser = argparse.ArgumentParser(description="TempusOne Pipeline Runner")
    parser.add_argument(
        "-s", "--strategy",
        type=str,
        required=False,
        help="Strategy name to run",
        default=""
    )
    args = parser.parse_args()

    log_queue = TempusOnePsLogQueue()
    config = load_config(args, log_queue)
    services = load_services(config, log_queue)
    timezone = config.get("timezone", DEFAULT_TIMEZONE)

    signal_services = services.get("signals", [])
    tops = TempusOnePsSignal(signal_services, log_queue)

    try:
        # Setup phase
        for group in services.values():
            for s in group:
                s.setup()
        tops.setup()

        def run_pipeline():
            return execute_pipeline_tick(
                services,
                tops,
                log_queue,
                strategy_name=args.strategy,
                timezone=timezone,
            )

        cron_expr = config.get("cron")
        interval = config.get("interval", None)
        scheduler = Scheduler(
            interval=interval,
            cron_expr=cron_expr,
            callback=run_pipeline,
            timezone=timezone,
        )

        def _handle_stop(signum, frame):
            scheduler.stop()

        signal.signal(signal.SIGTERM, _handle_stop)
        signal.signal(signal.SIGINT, _handle_stop)

        scheduler.start()
    finally:
        # Finish phase — luôn chạy kể cả khi lỗi hoặc nhận SIGTERM/SIGINT
        _teardown_all(tops, services)


if __name__ == "__main__":
    main()
