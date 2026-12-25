from datetime import datetime
import json
import os
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_TIMEZONE = "Asia/Ho_Chi_Minh"
VALID_PIPELINE_STAGES = ("data", "signals", "execution", "log")


def now_tz(tz_name: str = DEFAULT_TIMEZONE) -> datetime:
    """Return current timezone-aware datetime in the configured timezone."""
    return datetime.now(ZoneInfo(tz_name))


def validate_pipeline_config(config: Any) -> dict[str, Any]:
    """Validate basic pipeline config schema and raise ValueError with clear guidance."""
    if not isinstance(config, dict):
        raise ValueError("Config must be a JSON object.")

    tz_name = config.get("timezone", DEFAULT_TIMEZONE)
    if tz_name is not None:
        if not isinstance(tz_name, str) or not tz_name.strip():
            raise ValueError("Config 'timezone' must be a non-empty IANA timezone string.")
        try:
            ZoneInfo(tz_name)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Invalid timezone '{tz_name}' in config.") from exc

    pipeline = config.get("pipeline")
    if not isinstance(pipeline, dict) or not pipeline:
        raise ValueError("Config must contain a non-empty 'pipeline' object.")

    for stage, entries in pipeline.items():
        if stage not in VALID_PIPELINE_STAGES:
            raise ValueError(
                f"Unknown pipeline stage '{stage}'. Valid stages: {', '.join(VALID_PIPELINE_STAGES)}."
            )
        if not isinstance(entries, list):
            raise ValueError(f"Pipeline stage '{stage}' must be a list of service entries.")
        for idx, service in enumerate(entries):
            if not isinstance(service, dict):
                raise ValueError(f"Pipeline stage '{stage}[{idx}]' must be an object.")
            if not service.get("enabled", True):
                continue
            for field in ("name", "path", "class"):
                val = service.get(field)
                if not isinstance(val, str) or not val.strip():
                    raise ValueError(
                        f"Pipeline stage '{stage}[{idx}]' is missing required non-empty string field '{field}'."
                    )

    return config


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
        config = json.load(f)
    return validate_pipeline_config(config)
