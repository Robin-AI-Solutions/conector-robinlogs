"""Configuración leída EXCLUSIVAMENTE de variables de entorno RUVIC_ROBINLOGS_*."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from .exceptions import RobinLogsConfigError

PREFIX = "RUVIC_ROBINLOGS_"


@dataclass
class RobinLogsConfig:
    base_url: str
    api_key: str | None = field(default=None, repr=False)
    jwt: str | None = field(default=None, repr=False)
    timeout: float = 15.0

    @classmethod
    def from_env(cls) -> "RobinLogsConfig":
        base_url = os.environ.get(f"{PREFIX}URL", "").strip().rstrip("/")
        api_key = os.environ.get(f"{PREFIX}API_KEY", "").strip() or None
        jwt = os.environ.get(f"{PREFIX}JWT", "").strip() or None
        try:
            timeout = float(os.environ.get(f"{PREFIX}TIMEOUT", "15") or "15")
        except ValueError:
            timeout = 15.0
        if not base_url:
            raise RobinLogsConfigError(
                f"Falta {PREFIX}URL (ej. https://logs.robin-ai.xyz/api/logs)."
            )
        if not api_key and not jwt:
            raise RobinLogsConfigError(
                f"Falta credencial: define {PREFIX}API_KEY o {PREFIX}JWT."
            )
        return cls(base_url=base_url, api_key=api_key, jwt=jwt, timeout=timeout)

    def headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.jwt:  # el JWT gana sobre la API key, igual que robin-logger
            headers["Authorization"] = f"Bearer {self.jwt}"
        elif self.api_key:
            headers["X-API-Key"] = self.api_key
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers
