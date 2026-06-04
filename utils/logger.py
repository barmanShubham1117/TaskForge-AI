"""
Shared logging module for consistent service-level logs.
Creates daily log files in the logs/ directory.
"""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional


class DailyLogger:
    """Logger that creates daily log files with consistent formatting."""

    _instance: Optional["DailyLogger"] = None
    _loggers: dict = {}

    def __new__(cls):
        """Ensure singleton pattern for the logger."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize the logger with the repository root logs directory."""
        root_dir = Path(__file__).resolve().parents[1]
        self.logs_dir = root_dir / "logs"
        self.logs_dir.mkdir(exist_ok=True)

    def get_logger(self, name: str) -> logging.Logger:
        """
        Get or create a logger for a specific module/service.
        
        Args:
            name: Logger name (typically module name)
            
        Returns:
            logging.Logger configured with daily log file
        """
        if name in self._loggers:
            return self._loggers[name]

        logger = logging.getLogger(name)
        logger.setLevel(logging.DEBUG)

        # Avoid adding duplicate handlers
        if logger.handlers:
            return logger

        # Create daily log file
        today = datetime.now().strftime("%Y-%m-%d")
        log_file = self.logs_dir / f"TaskForgeAI {today}.log"

        # File handler with detailed formatting
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)

        # Console handler with concise formatting
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        # Formatters
        detailed_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        concise_formatter = logging.Formatter(
            "%(levelname)s: %(message)s"
        )

        file_handler.setFormatter(detailed_formatter)
        console_handler.setFormatter(concise_formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

        self._loggers[name] = logger
        return logger


def get_logger(name: str) -> logging.Logger:
    """
    Convenience function to get a logger.
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        logging.Logger configured with daily log file
    """
    daily_logger = DailyLogger()
    return daily_logger.get_logger(name)
