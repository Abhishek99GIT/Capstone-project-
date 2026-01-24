"""
Logging configuration for AutoGenPub+ backend
Provides structured logging with rotation
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from app.core.config import settings


def setup_logging():
    """
    Configure logging with both console and file handlers
    Creates rotating log files with size limits
    """
    
    # Create logs directory if it doesn't exist
    os.makedirs(settings.LOG_DIR, exist_ok=True)
    
    # Get root logger
    logger = logging.getLogger("autogenpub")
    logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper()))
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger
    
    # Console handler with UTF-8 encoding for Windows
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # Set UTF-8 encoding to handle emoji characters on Windows
    if hasattr(console_handler.stream, 'reconfigure'):
        console_handler.stream.reconfigure(encoding='utf-8', errors='replace')
    
    console_format = logging.Formatter(
        '%(levelname)s - %(name)s - %(message)s'
    )
    console_handler.setFormatter(console_format)
    
    # File handler with rotation (5MB max, 5 backups)
    log_file = os.path.join(settings.LOG_DIR, "autogenpub.log")
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,  # 5MB
        backupCount=5
    )
    file_handler.setLevel(logging.DEBUG)
    file_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    file_handler.setFormatter(file_format)
    
    # Add handlers
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a specific module
    
    Args:
        name: Module name (usually __name__)
    
    Returns:
        Logger instance
    """
    return logging.getLogger(f"autogenpub.{name}")
