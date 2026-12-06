import logging


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """Logger del conector. Nunca registra credenciales."""
    logger = logging.getLogger("ruvic_robinlogs_connector")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s")
        )
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger
