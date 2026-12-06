# conector-robinlogs

Conector Ruvic para [RobinLogs](https://github.com/Dfsantana1/robinlogs): lectura de logs y
veredictos de evaluación. Complementa a `robin-logger` (que **escribe** los logs).

```bash
pip install "git+https://github.com/Robin-AI-Solutions/conector-robinlogs.git#subdirectory=lib"
export RUVIC_ROBINLOGS_URL=https://logs.robin-ai.xyz/api/logs
export RUVIC_ROBINLOGS_API_KEY=rk_...     # o RUVIC_ROBINLOGS_JWT
python test_connection.py
```

Entregables: `lib/`, `manifest.json`, `SKILL.md`, `test_connection.py`, `docs/assets/icon.svg`.
Falta (opcional): `docs/index.html` (guía para el portal).

## Notas
- El servidor guarda `type/category/subcategory/data` dentro de `metadata`; el cliente los aplana.
- `search` del servidor solo filtra por `message`; `run_id` se filtra en el cliente.
- Estructura de logs de evaluación: ver la skill `robin-logger` de OpenHands.

## Pruebas
```bash
pip install -e lib pytest && pytest tests
```
