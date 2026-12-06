"""Conector RobinLogs: consulta de logs y veredictos de evaluación."""

from .client import RobinLogsClient
from .config import RobinLogsConfig
from .exceptions import (
    RobinLogsAuthError,
    RobinLogsConfigError,
    RobinLogsConnectionError,
    RobinLogsError,
)

__all__ = [
    "RobinLogsClient",
    "RobinLogsConfig",
    "RobinLogsError",
    "RobinLogsAuthError",
    "RobinLogsConfigError",
    "RobinLogsConnectionError",
]
__version__ = "1.0.0"
