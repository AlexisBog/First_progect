import os
import configparser
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def load_env(env_path: str = None) -> None:
    path = Path(env_path) if env_path else PROJECT_ROOT / ".env"
    if not path.exists():
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip())


def load_config(config_path: str = None) -> configparser.ConfigParser:
    path = Path(config_path) if config_path else PROJECT_ROOT / "config.ini"
    config = configparser.ConfigParser()
    config.read(path, encoding="utf-8")
    return config


def get_settings() -> dict:
    load_env()
    config = load_config()

    return {
        "debug": os.getenv("DEBUG", "false").lower() == "true",
        "log_level": os.getenv("LOG_LEVEL", "INFO"),
        "base_currency": os.getenv("BASE_CURRENCY", "UAH"),
        "exchange_api_key": os.getenv("EXCHANGE_API_KEY", ""),

        "export_dir": str(_resolve_path(config.get("storage", "export_dir", fallback="exports/"))),
        "db_file": str(_resolve_path(config.get("storage", "db_file", fallback="expense_tracker.db"))),
        "app_name": config.get("app", "name", fallback="Expense Tracker"),
        "app_version": config.get("app", "version", fallback="0.3.0"),
        "warn_budget_pct": config.getfloat("limits", "warn_budget_pct", fallback=80.0),
    }
