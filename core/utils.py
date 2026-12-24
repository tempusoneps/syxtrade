from datetime import datetime
import json
import os
from zoneinfo import ZoneInfo

DEFAULT_TIMEZONE = "Asia/Ho_Chi_Minh"


def now_tz(tz_name: str = DEFAULT_TIMEZONE) -> datetime:
    """Return current timezone-aware datetime in the configured timezone."""
    return datetime.now(ZoneInfo(tz_name))


def load_config(args, log_queue):
    module = args.strategy
    current_folder = os.path.dirname(os.path.abspath(__file__))
    if module == "":
        cfg_file_path = os.path.dirname(current_folder) + "/config/config.json"
    else:
        cfg_file_path = os.path.dirname(current_folder) + "/strategies/" + module + "/config/config.json"
    is_file = os.path.isfile(cfg_file_path)
    if not is_file:
        raise FileNotFoundError(f"Could not find the config file: {cfg_file_path}")
    log_queue.log({"config_file": cfg_file_path})
    with open(cfg_file_path, "r") as f:
        return json.load(f)
