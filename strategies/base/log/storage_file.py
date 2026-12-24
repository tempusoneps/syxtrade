import json
import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

from core.service.base_service import BaseServicePlugin
from core.forfun import banner


class ExampleLogFileService(BaseServicePlugin):
    def __init__(self, name, config=None, log_queue=None, mode='live'):
        self._logger = None
        self._handler = None
        super().__init__(name, config=config, log_queue=log_queue, mode=mode)

    def setup(self):
        project_root = Path(__file__).resolve().parents[3]
        default_path = project_root / "logs" / "example.log"
        log_path = Path(self.config.get("log_path", default_path))
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_is_existed = log_path.is_file()

        backup_count = int(self.config.get("backup_count", 14))
        self._handler = TimedRotatingFileHandler(
            log_path,
            when="midnight",
            interval=1,
            backupCount=backup_count,
            encoding="utf-8",
        )
        self._handler.setFormatter(logging.Formatter("%(message)s"))

        logger_name = f"syxtrade.filelog.{self.name}.{id(self)}"
        self._logger = logging.getLogger(logger_name)
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False
        self._logger.addHandler(self._handler)

        if not file_is_existed:
            self._logger.info(banner)
            self._logger.info("[SYSTEM] 🚀 Starting TempusOne Engine...")

    def run(self, data=None):
        """Ghi toàn bộ log trong log_queue vào file có rotation."""
        if not self._logger:
            return
        for log in self.log_queue.get_all():
            self._logger.info(json.dumps(log, ensure_ascii=False, default=str))

    def teardown(self):
        if self._logger and self._handler:
            self._logger.removeHandler(self._handler)
            self._handler.close()
            self._handler = None
            self._logger = None
