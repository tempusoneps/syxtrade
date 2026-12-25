import json
import logging
from logging.handlers import TimedRotatingFileHandler
import os
from pathlib import Path
import time
from typing import Any, Optional

from dotenv import load_dotenv
import pymysql

from core.forfun import banner
from core.service.base_service import BaseLogPlugin
from lib.telegram_api import send_telegram_message


class ConsoleLogPlugin(BaseLogPlugin):
    """Built-in stdout logger."""

    def setup(self) -> None:
        print(banner)
        print("[SYSTEM] 🚀 Starting TempusOne Engine...\n")

    def run(self, data: Any = None) -> None:
        if not self.log_queue:
            return
        for log in self.log_queue.get_all():
            print(log)


class RotatingFileLogPlugin(BaseLogPlugin):
    """Built-in JSON-lines rotating file logger writing to logs/."""

    def __init__(self, name: str, config: Optional[dict[str, Any]] = None, log_queue: Any = None, mode: str = "live"):
        super().__init__(name, config=config, log_queue=log_queue, mode=mode)
        self._logger: Optional[logging.Logger] = None
        self._handler: Optional[TimedRotatingFileHandler] = None

    def setup(self) -> None:
        project_root = Path(__file__).resolve().parents[2]
        safe_name = self.name.replace("/", "_").replace(".", "_")
        default_path = project_root / "logs" / f"{safe_name}.log"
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

        logger_name = f"syxtrade.builtin.filelog.{self.name}.{id(self)}"
        self._logger = logging.getLogger(logger_name)
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False
        self._logger.addHandler(self._handler)

        if not file_is_existed:
            self._logger.info(banner)
            self._logger.info("[SYSTEM] 🚀 Starting TempusOne Engine...")

    def run(self, data: Any = None) -> None:
        if not self._logger or not self.log_queue:
            return
        for log in self.log_queue.get_all():
            self._logger.info(json.dumps(log, ensure_ascii=False, default=str))

    def teardown(self) -> None:
        if self._logger and self._handler:
            self._logger.removeHandler(self._handler)
            self._handler.close()
            self._handler = None
            self._logger = None


class TelegramLogPlugin(BaseLogPlugin):
    """Built-in Telegram alert logger filtering by trigger_name keywords."""

    def run(self, data: Any = None) -> None:
        if not self.log_queue:
            return
        logs = self.log_queue.get_all()
        if not logs:
            return

        keywords = tuple(self.config.get("triggers", ("around", "error")))
        timeout = float(self.config.get("timeout", 5))
        messages = []
        for log in logs:
            log_content = log.get("log_data", {})
            if not isinstance(log_content, dict):
                continue
            trigger_name = str(log_content.get("trigger_name", ""))
            if any(k in trigger_name for k in keywords):
                messages.append(str(log_content.get("payload", "")))

        for idx, message in enumerate(messages):
            send_telegram_message(message, timeout=timeout)
            if idx < len(messages) - 1:
                time.sleep(1)


class MySqlLogPlugin(BaseLogPlugin):
    """Built-in MySQL log sink using .env credentials."""

    def __init__(self, name: str, config: Optional[dict[str, Any]] = None, log_queue: Any = None, mode: str = "live"):
        super().__init__(name, config=config, log_queue=log_queue, mode=mode)
        load_dotenv()
        self.connection = None
        self.table_name = str(self.config.get("table_name", "syxtrade_logs"))
        self.db_host = os.environ.get("DB_HOST", "localhost")
        self.db_user = os.environ.get("DB_USER", "root")
        self.db_password = os.environ.get("DB_PASSWORD", "")
        self.db_name = os.environ.get("DB_NAME", "tempusone")
        self.db_port = int(os.environ.get("DB_PORT", 3306))

    def setup(self) -> None:
        self.connection = pymysql.connect(
            host=self.db_host,
            user=self.db_user,
            password=self.db_password,
            database=self.db_name,
            port=self.db_port,
            cursorclass=pymysql.cursors.DictCursor,
        )
        create_sql = f"""
        CREATE TABLE IF NOT EXISTS `{self.table_name}` (
            log_id VARCHAR(255) PRIMARY KEY,
            status INT,
            log_data TEXT
        )
        """
        with self.connection.cursor() as cursor:
            cursor.execute(create_sql)
        self.connection.commit()

    def run(self, data: Any = None) -> None:
        if not self.connection or not self.log_queue:
            return
        logs = self.log_queue.get_all()
        if not logs:
            return
        insert_sql = f"""
        INSERT INTO `{self.table_name}` (log_id, status, log_data)
        VALUES (%s, %s, %s)
        """
        rows = [
            (
                log["ID"],
                log["status"],
                json.dumps(log["log_data"], ensure_ascii=False, default=str),
            )
            for log in logs
        ]
        with self.connection.cursor() as cursor:
            cursor.executemany(insert_sql, rows)
        self.connection.commit()

    def teardown(self) -> None:
        if self.connection:
            self.connection.close()
            self.connection = None
