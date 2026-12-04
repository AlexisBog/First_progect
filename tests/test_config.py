import configparser
import os

import pytest

from expense_tracker import config


@pytest.fixture
def clean_environ(monkeypatch):
    """Порожнє оточення: load_env() не залишає змінних після тесту."""
    monkeypatch.setattr(os, "environ", {})


# ---------- load_env ----------

def test_load_env_sets_variables(tmp_path, clean_environ):
    env_file = tmp_path / ".env"
    env_file.write_text("LOG_LEVEL=DEBUG\nBASE_CURRENCY=USD\n", encoding="utf-8")

    config.load_env(str(env_file))

    assert os.environ["LOG_LEVEL"] == "DEBUG"
    assert os.environ["BASE_CURRENCY"] == "USD"


def test_load_env_ignores_comments_blank_lines_and_lines_without_equals(tmp_path, clean_environ):
    env_file = tmp_path / ".env"
    env_file.write_text("# коментар\n\nJUST_TEXT\nKEY=value\n", encoding="utf-8")

    config.load_env(str(env_file))

    assert os.environ["KEY"] == "value"
    assert "JUST_TEXT" not in os.environ
    assert not any(name.startswith("#") for name in os.environ)


def test_load_env_strips_spaces_around_key_and_value(tmp_path, clean_environ):
    env_file = tmp_path / ".env"
    env_file.write_text("  KEY  =  value  \n", encoding="utf-8")

    config.load_env(str(env_file))

    assert os.environ["KEY"] == "value"


def test_load_env_keeps_value_with_equals_sign(tmp_path, clean_environ):
    env_file = tmp_path / ".env"
    env_file.write_text("TOKEN=abc=def\n", encoding="utf-8")

    config.load_env(str(env_file))

    assert os.environ["TOKEN"] == "abc=def"


def test_load_env_does_not_override_existing_variable(tmp_path, clean_environ):
    os.environ["LOG_LEVEL"] = "ERROR"
    env_file = tmp_path / ".env"
    env_file.write_text("LOG_LEVEL=DEBUG\n", encoding="utf-8")

    config.load_env(str(env_file))

    assert os.environ["LOG_LEVEL"] == "ERROR"


def test_load_env_missing_file_does_nothing(tmp_path, clean_environ):
    before = dict(os.environ)
    config.load_env(str(tmp_path / "missing.env"))
    assert os.environ == before


# ---------- load_config ----------

def test_load_config_reads_ini_file(tmp_path):
    ini = tmp_path / "config.ini"
    ini.write_text("[app]\nname = Demo\n", encoding="utf-8")

    parser = config.load_config(str(ini))

    assert parser.get("app", "name") == "Demo"


def test_load_config_missing_file_gives_empty_parser(tmp_path):
    parser = config.load_config(str(tmp_path / "missing.ini"))
    assert parser.sections() == []


# ---------- _resolve_path ----------

def test_resolve_path_relative_is_attached_to_project_root():
    assert config._resolve_path("exports/") == config.PROJECT_ROOT / "exports"


def test_resolve_path_absolute_stays_unchanged(tmp_path):
    assert config._resolve_path(str(tmp_path)) == tmp_path


# ---------- get_settings ----------

@pytest.fixture
def isolated_settings(monkeypatch, clean_environ):
    """get_settings() без читання справжніх .env та config.ini."""
    monkeypatch.setattr(config, "load_env", lambda: None)
    monkeypatch.setattr(config, "load_config", lambda: configparser.ConfigParser())


def test_get_settings_defaults(isolated_settings):
    settings = config.get_settings()

    assert settings["debug"] is False
    assert settings["log_level"] == "INFO"
    assert settings["base_currency"] == "UAH"
    assert settings["exchange_api_key"] == ""
    assert settings["app_name"] == "Expense Tracker"
    assert settings["app_version"] == "0.3.0"
    assert settings["warn_budget_pct"] == 80.0
    assert settings["export_dir"] == str(config.PROJECT_ROOT / "exports")
    assert settings["db_file"] == str(config.PROJECT_ROOT / "expense_tracker.db")


@pytest.mark.parametrize("raw, expected", [("true", True), ("TRUE", True), ("false", False), ("1", False)])
def test_get_settings_debug_flag(isolated_settings, raw, expected):
    os.environ["DEBUG"] = raw
    assert config.get_settings()["debug"] is expected


def test_get_settings_env_overrides_currency_and_log_level(isolated_settings):
    os.environ["BASE_CURRENCY"] = "EUR"
    os.environ["LOG_LEVEL"] = "WARNING"

    settings = config.get_settings()

    assert settings["base_currency"] == "EUR"
    assert settings["log_level"] == "WARNING"


def test_get_settings_reads_values_from_ini(monkeypatch, clean_environ):
    parser = configparser.ConfigParser()
    parser.read_string("[app]\nname = Demo\nversion = 9.9\n[limits]\nwarn_budget_pct = 55.5\n")
    monkeypatch.setattr(config, "load_env", lambda: None)
    monkeypatch.setattr(config, "load_config", lambda: parser)

    settings = config.get_settings()

    assert settings["app_name"] == "Demo"
    assert settings["app_version"] == "9.9"
    assert settings["warn_budget_pct"] == 55.5
