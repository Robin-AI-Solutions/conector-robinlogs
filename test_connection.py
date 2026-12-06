"""Prueba de conexión estándar. Lee solo variables RUVIC_ROBINLOGS_*."""

from __future__ import annotations


def test_connection() -> tuple[bool, str]:
    try:
        from ruvic_robinlogs_connector import (
            RobinLogsAuthError,
            RobinLogsClient,
            RobinLogsConfigError,
            RobinLogsConnectionError,
            RobinLogsError,
        )

        try:
            client = RobinLogsClient()
            result = client.list_logs(limit=1)
        except RobinLogsConfigError as exc:
            return False, f"Configuración incompleta: {exc}"
        except RobinLogsAuthError as exc:
            return False, str(exc)
        except RobinLogsConnectionError as exc:
            return False, f"No se pudo conectar: {exc}"
        except RobinLogsError as exc:
            return False, f"Error de RobinLogs: {exc}"
        total = result["pagination"].get("total", "?")
        return True, f"Conexión exitosa con RobinLogs ({total} logs en el rango por defecto)."
    except Exception as exc:  # nunca lanza
        return False, f"Error inesperado: {type(exc).__name__}"


if __name__ == "__main__":
    ok, msg = test_connection()
    print(("OK: " if ok else "FALLO: ") + msg)
    raise SystemExit(0 if ok else 1)
