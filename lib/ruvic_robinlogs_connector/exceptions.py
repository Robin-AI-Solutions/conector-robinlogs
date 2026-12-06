class RobinLogsError(Exception):
    """Error base del conector."""


class RobinLogsConfigError(RobinLogsError):
    """Falta configuración (URL o credencial)."""


class RobinLogsAuthError(RobinLogsError):
    """Credencial inválida o sin permisos (HTTP 401/403)."""


class RobinLogsConnectionError(RobinLogsError):
    """No se pudo contactar el servidor (red, timeout, 5xx)."""
