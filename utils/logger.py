import logging
from typing import Optional


LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"


def configure_logger(name: str = "multi_agent_system", level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(level)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(LOG_FORMAT))
        logger.addHandler(handler)

    logger.propagate = False
    return logger


def log_agent_step(logger: logging.Logger, agent: str, action: str, detail: str, level: int = logging.INFO) -> None:
    logger.log(level, "[%s] %s | %s", agent, action, detail)


def log_retry(logger: logging.Logger, agent: str, action: str, attempt: int, max_attempts: int, error: Optional[str]) -> None:
    message = f"attempt {attempt}/{max_attempts}"
    if error:
        message = f"{message} failed with error: {error}"
    log_agent_step(logger, agent, action, message, level=logging.WARNING)

