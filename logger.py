"""
logger.py
=========
Centralized logging setup for Port Status Checker.

Every scan run is logged to a timestamped file inside the `logs/`
directory as well as (optionally) echoed to the console, giving users
a persistent audit trail of past scans.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime

from config import LOGS_DIR


def get_logger(name: str = "port_status_checker", console_level: int = logging.WARNING) -> logging.Logger:
    """
    Create and configure a logger that writes to both a log file and
    the console.

    Args:
        name: Logger name (usually the module name).
        console_level: Minimum level of messages shown on the console.
            File logging always captures INFO and above.

    Returns:
        A configured logging.Logger instance. Calling this function
        multiple times with the same name will not duplicate handlers.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        # Logger already configured (e.g. called again in the same run).
        return logger

    logger.setLevel(logging.DEBUG)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    log_filename = os.path.join(LOGS_DIR, f"scan_{timestamp}.log")

    file_formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console_formatter = logging.Formatter(fmt="%(levelname)s: %(message)s")

    file_handler = logging.FileHandler(log_filename, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(file_formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    console_handler.setFormatter(console_formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger
