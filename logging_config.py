"""
Centralized Logging Configuration
Provides structured logging for the SHIELD questionnaire system
"""
import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional

# Base configuration
LOG_LEVEL = logging.INFO
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

# Log directory
LOG_DIR = Path(__file__).parent / 'logs'
LOG_DIR.mkdir(exist_ok=True)


def setup_logger(
    name: str,
    level: int = LOG_LEVEL,
    log_file: Optional[str] = None,
    console: bool = True
) -> logging.Logger:
    """
    Setup a logger with both file and console handlers
    
    Args:
        name: Logger name
        level: Logging level
        log_file: Optional log file name (stored in logs/)
        console: Whether to add console handler
        
    Returns:
        Configured logger
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter(LOG_FORMAT, LOG_DATE_FORMAT)
    
    # Console handler
    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # File handler
    if log_file:
        file_path = LOG_DIR / log_file
        file_handler = RotatingFileHandler(
            file_path,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str = "shield_questionnaire") -> logging.Logger:
    """Get the main application logger"""
    return setup_logger(name, log_file="shield_questionnaire.log")


def get_module_logger(module_name: str) -> logging.Logger:
    """Get a module-specific logger"""
    return setup_logger(f"shield_questionnaire.{module_name}", log_file="shield_questionnaire.log")


class RequestLogger:
    """Logger specifically for HTTP requests"""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
    
    def log_request(self, method: str, path: str, client: str):
        """Log an incoming request"""
        self.logger.info(f"→ {method} {path} from {client}")
    
    def log_response(self, method: str, path: str, status: int, duration: float):
        """Log a response"""
        self.logger.info(f"← {method} {path} {status} ({duration:.3f}s)")
    
    def log_error(self, method: str, path: str, error: Exception):
        """Log an error"""
        self.logger.error(f"✗ {method} {path} - {type(error).__name__}: {str(error)}")
