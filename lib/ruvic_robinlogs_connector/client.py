"""Cliente de lectura/escritura sobre la API HTTP de RobinLogs."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterator

import requests

from .config import RobinLogsConfig
from .exceptions import (
    RobinLogsAuthError,
    RobinLogsConnectionError,
    RobinLogsError,
)

EVAL_TYPE = "evaluation"
SCHEMA_VERSION = "1.0"


def flatten_log(raw: dict[str, Any]) -> dict[str, Any]:
    """Aplana un log almacenado: type/category/subcategory/data quedan al tope.

    RobinLogs guarda type, category, subcategory y data dentro de ``metadata``.
    """
    meta = raw.get("metadata") or {}
    flat = {
        "id": raw.get("id") or raw.get("_id") or raw.get("logId"),
        "timestamp": raw.get("timestamp"),
        "level": raw.get("level"),
        "agent_id": raw.get("agentId"),
        "message": raw.get("message"),
        "type": meta.get("type") or raw.get("type"),
        "category": meta.get("category") or raw.get("category"),
        "subcategory": meta.get("subcategory") or raw.get("subcategory"),
        "data": meta.get("data") or raw.get("data") or {},
    }
    return flat


class RobinLogsClient:
    def __init__(
        self,
        config: RobinLogsConfig | None = None,
        session: requests.Session | None = None,
    ) -> None:
        self.config = config or RobinLogsConfig.from_env()
        self._session = session or requests.Session()

    # ---- HTTP -----------------------------------------------------------
    def _request(self, method: str, path: str = "", **kwargs: Any) -> dict[str, Any]:
        url = self.config.base_url + path
        try:
            resp = self._session.request(
                method,
                url,
                headers=self.config.headers(),
                timeout=self.config.timeout,
                **kwargs,
            )
        except requests.Timeout as exc:
            raise RobinLogsConnectionError(
                f"Timeout contactando RobinLogs ({self.config.timeout}s)."
            ) from exc
        except requests.RequestException as exc:
            raise RobinLogsConnectionError(
                f"No se pudo conectar a RobinLogs: {type(exc).__name__}."
            ) from exc
        if resp.status_code in (401, 403):
            raise RobinLogsAuthError(
                "Credencial inválida o sin permisos (HTTP "
                f"{resp.status_code}). Revisa API key / JWT."
            )
        if resp.status_code >= 500:
            raise RobinLogsConnectionError(
                f"RobinLogs respondió HTTP {resp.status_code}."
            )
        if resp.status_code >= 400:
            raise RobinLogsError(f"RobinLogs rechazó la petición: HTTP {resp.status_code}.")
        try:
            return resp.json()
        except ValueError as exc:
            raise RobinLogsError("Respuesta de RobinLogs no es JSON.") from exc

    # ---- Lectura --------------------------------------------------------
    def list_logs(
        self,
        *,
        type: str | None = None,
        category: str | None = None,
        subcategory: str | None = None,
        level: str | None = None,
        search: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        page: int = 1,
        limit: int = 100,
    ) -> dict[str, Any]:
        """Una página de logs. Devuelve {"data": [...planos], "pagination": {...}}."""
        params = {
            "type": type,
            "category": category,
            "subcategory": subcategory,
            "level": level,
            "search": search,
            "startDate": start_date,
            "endDate": end_date,
            "page": page,
            "limit": limit,
        }
        body = self._request("GET", "", params={k: v for k, v in params.items() if v})
        return {
            "data": [flatten_log(r) for r in body.get("data") or []],
            "pagination": body.get("pagination") or {},
        }

    def iter_logs(self, *, max_pages: int = 20, **filters: Any) -> Iterator[dict[str, Any]]:
        page = 1
        while page <= max_pages:
            result = self.list_logs(page=page, **filters)
            yield from result["data"]
            pages = int(result["pagination"].get("pages") or 0)
            if page >= pages:
                return
            page += 1

    def evaluation_cases(
        self,
        *,
        run_id: str | None = None,
        component: str | None = None,
        pending_only: bool = False,
        start_date: str | None = None,
        end_date: str | None = None,
        max_pages: int = 20,
    ) -> list[dict[str, Any]]:
        """Casos de evaluación (``case_result``) con su ``data`` aplanada.

        ``run_id`` se filtra en el cliente (el servidor solo busca por mensaje).
        Con ``pending_only`` quedan los casos sin veredicto: ningún registro del
        mismo (run_id, case_id) trae ``evaluator``.
        """
        cases = []
        for log in self.iter_logs(
            type=EVAL_TYPE,
            category=component,
            subcategory="case_result",
            start_date=start_date,
            end_date=end_date,
            max_pages=max_pages,
        ):
            data = log["data"] if isinstance(log["data"], dict) else {}
            if run_id and data.get("run_id") != run_id:
                continue
            cases.append({**data, "log_id": log["id"], "logged_at": log["timestamp"]})
        if not pending_only:
            return cases
        judged = {(c.get("run_id"), c.get("case_id")) for c in cases if c.get("evaluator")}
        seen: set[tuple[Any, Any]] = set()
        pending = []
        for c in cases:
            key = (c.get("run_id"), c.get("case_id"))
            if key in judged or key in seen:
                continue
            seen.add(key)
            pending.append(c)
        return pending

    def run_summary(self, run_id: str, **filters: Any) -> dict[str, Any] | None:
        for log in self.iter_logs(
            type=EVAL_TYPE, subcategory="run_summary", **filters
        ):
            data = log["data"] if isinstance(log["data"], dict) else {}
            if data.get("run_id") == run_id:
                return data
        return None

    # ---- Escritura ------------------------------------------------------
    def submit_verdict(
        self,
        case: dict[str, Any],
        *,
        score: float,
        passed: bool,
        evaluator: str,
        reasoning: str | None = None,
        scores: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Registra el veredicto como nuevo ``case_result`` (mismo run_id y case_id)."""
        if not 0.0 <= float(score) <= 1.0:
            raise RobinLogsError("score debe estar entre 0.0 y 1.0.")
        if not case.get("run_id") or not case.get("case_id"):
            raise RobinLogsError("El caso debe traer run_id y case_id.")
        data = {k: v for k, v in case.items() if k not in ("log_id", "logged_at")}
        data.update(
            schema_version=SCHEMA_VERSION,
            score=float(score),
            passed=bool(passed),
            evaluator=evaluator,
        )
        if reasoning:
            data["reasoning"] = reasoning
        if scores:
            data["scores"] = scores  # detalle por evaluador: {nombre: {score, passed, status, note}}
        payload = {
            "type": EVAL_TYPE,
            "category": case.get("component") or "unknown",
            "subcategory": "case_result",
            "level": "info" if passed else "warning",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": data,
        }
        return self._request("POST", "", json=payload)
