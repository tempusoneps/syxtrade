import argparse
import sys
import traceback

from core.utils import DEFAULT_TIMEZONE, load_config, now_tz
from core.service_loader import load_services
from core.log_queue import TempusOnePsLogQueue
from core.service.base_signal import TempusOnePsSignal


def build_arg_parser():
    parser = argparse.ArgumentParser(description="TempusOne Pipeline Runner (one-shot)")
    parser.add_argument(
        "-s", "--strategy", "--mod",
        dest="strategy",
        type=str,
        required=False,
        help="Strategy name to run",
        default=""
    )
    return parser


def main(argv=None):
    args = build_arg_parser().parse_args(argv)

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

        # Pipeline flow (one-shot)
        try:
            # 1. DATA
            df = None
            for se in services.get("data", []):
                df = se.run()

            if df is not None and not (hasattr(df, "empty") and df.empty):
                # 2. SIGNALS
                signals_output = tops.run(df)

                # 3. EXECUTION
                for se in services.get("execution", []):
                    se.run(signals_output)
        except Exception as exc:
            traceback.print_exc(file=sys.stderr)
            log_queue.log({
                "timestamp": now_tz(timezone).isoformat(),
                "service_name": "pipeline",
                "trigger_name": "pipeline.trigger_error",
                "strategy_name": args.strategy,
                "payload": str(exc),
            })
        finally:
            # 4. LOG
            for se in services.get("log", []):
                try:
                    se.run()
                except Exception:
                    traceback.print_exc(file=sys.stderr)
            # 5. clear log queue
            log_queue.clear_all()
    finally:
        # Finish phase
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


if __name__ == "__main__":
    main()
