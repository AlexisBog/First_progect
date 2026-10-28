import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

# Логи завжди в корені проєкту, незалежно від cwd
LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

file_handler = RotatingFileHandler(
    LOG_DIR / "app.log",
    maxBytes=1_000_000,  # ~1 МБ
    backupCount=3,
    encoding="utf-8",
)

# У файл пишемо все (INFO і вище), у консоль — лише попередження та помилки,
# щоб службові повідомлення не заважали читати результат команд.
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.WARNING)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[file_handler, console_handler],
)

logger = logging.getLogger("ExpenseTracker")


def configure_logging(level: str = "INFO") -> None:
    """Застосовує рівень логування з конфігурації (.env / settings)."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(numeric_level)
    # file_handler вже отримує все від root/logger; оновлюємо і його
    file_handler.setLevel(numeric_level)
