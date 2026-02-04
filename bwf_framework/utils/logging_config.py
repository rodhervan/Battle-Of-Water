"""
Logging configuration for BWF Framework.

Provides a unified logger that works with or without loguru installed.
"""

try:
    from loguru import logger
    LOGURU_AVAILABLE = True
except ImportError:
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='[%(levelname)s] %(asctime)s - %(name)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    logger = logging.getLogger("bwf_framework")
    LOGURU_AVAILABLE = False


def get_logger(name: str = None):
    """
    Get a logger instance.
    
    Args:
        name: Logger name (only used if loguru not available)
        
    Returns:
        Logger instance
    """
    if LOGURU_AVAILABLE:
        return logger
    else:
        return logging.getLogger(name or "bwf_framework")


def configure_logging(verbose: bool = False, log_file: str = None):
    """
    Configure logging for the framework.
    
    Args:
        verbose: Enable debug logging
        log_file: Path to log file (loguru only)
    """
    if LOGURU_AVAILABLE:
        if verbose:
            logger.level("DEBUG")
        if log_file:
            logger.add(log_file, rotation="100 MB")
    else:
        level = logging.DEBUG if verbose else logging.INFO
        logging.getLogger("bwf_framework").setLevel(level)
