import sys
import time
import traceback
from croniter import croniter

from core.utils import DEFAULT_TIMEZONE, now_tz


class Scheduler:
    def __init__(
        self,
        interval=None,
        cron_expr=None,
        callback=None,
        mode='live',
        timezone=DEFAULT_TIMEZONE,
    ):
        self.interval = interval
        self.cron_expr = cron_expr
        self.callback = callback
        self.mode = mode
        self.timezone = timezone or DEFAULT_TIMEZONE
        self.cron_job = None
        self._stop_requested = False

    def stop(self):
        self._stop_requested = True

    def _sleep_interruptible(self, seconds):
        deadline = time.monotonic() + seconds
        while not self._stop_requested:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(0.5, remaining))

    def _run_callback(self):
        try:
            return self.callback()
        except Exception:
            traceback.print_exc(file=sys.stderr)
            return None

    def start(self):
        self._stop_requested = False
        try:
            if self.cron_expr:
                base = now_tz(self.timezone)
                itr = croniter(self.cron_expr, base)
                next_run = itr.get_next(type(base))
                while not self._stop_requested:
                    now = now_tz(self.timezone)
                    if now >= next_run:
                        self._run_callback()
                        next_run = itr.get_next(type(base))
                    time.sleep(0.5)
            elif self.interval:
                while not self._stop_requested:
                    result = self._run_callback()
                    # dev mode: chạy nhanh nhất có thể, dừng khi data source báo hết
                    if result is False:
                        break
                    if self.mode == 'live':
                        self._sleep_interruptible(self.interval)
        except KeyboardInterrupt:
            self._stop_requested = True

