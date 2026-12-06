---
name: robinlogs
description: >
  Consulta logs de la laguna de datos RobinLogs y trabaja con los logs de
  evaluación (type="evaluation"): listar casos, ver pendientes por evaluar y
  registrar el veredicto (score, passed) como agente evaluador. Úsalo cuando el
  usuario pida revisar logs, monitoreo, resultados de evaluación o evaluar una corrida.
triggers:
- robinlogs
- logs de evaluación
- logs de evaluacion
- evaluador
- evaluar corrida
- consultar logs
---

# Conector RobinLogs

Librería `ruvic-robinlogs-connector` (preinstalada cuando el conector `robinlogs`
está configurado). Si no lo está:
`pip install git+https://github.com/Robin-AI-Solutions/conector-robinlogs.git#subdirectory=lib`

## Regla crítica de credenciales

| Variable | Contenido |
|---|---|
| `RUVIC_ROBINLOGS_URL` | Endpoint, ej. `https://logs.robin-ai.xyz/api/logs` |
| `RUVIC_ROBINLOGS_API_KEY` | API key (modo API key) |
| `RUVIC_ROBINLOGS_JWT` | JWT (modo JWT; gana sobre la API key) |

El código generado NUNCA hardcodea credenciales; siempre las lee de estas
variables (lo hace `RobinLogsClient()` solo). Si no existen, el conector no está
configurado: no generes código que lo use; indica al usuario que lo configure en
Settings → Conectores. NUNCA uses nombres con alias (`_DEFAULT_`, `_PRODUCCION_`, etc.)
salvo en la sección autogenerada «Variables en tu entorno» al final de este skill.

## Conexión (siempre igual)

```python
from ruvic_robinlogs_connector import RobinLogsClient

client = RobinLogsClient()  # lee RUVIC_ROBINLOGS_*
```

## Listar logs

```python
page = client.list_logs(type="monitoring", level="error",
                        start_date="2026-12-01T00:00:00Z", limit=50)
for log in page["data"]:
    print(log["timestamp"], log["category"], log["subcategory"], log["data"])
```

Cada log viene aplanado: `id, timestamp, level, type, category, subcategory, data`.
`iter_logs(**filtros)` recorre todas las páginas.

## Logs de evaluación

Los proyectos que usan `robin-logger` registran `type="evaluation"`,
`subcategory="case_result"` con `data` = `run_id, case_id, component, input,
output, expected, context, metrics, score, passed, evaluator`.

```python
# Casos de una corrida
cases = client.evaluation_cases(run_id="2026-12-06T10:00:00Z-abc123")

# Solo los que aún no tienen veredicto
pending = client.evaluation_cases(component="rag_answer", pending_only=True)

# Resumen de la corrida (si existe)
summary = client.run_summary("2026-12-06T10:00:00Z-abc123")
```

## Registrar el veredicto (agente evaluador)

Juzga cada caso con `input`, `output`, `context` y `expected`, y registra:

```python
for case in pending:
    client.submit_verdict(
        case,
        score=0.8,            # 0.0 a 1.0
        passed=True,
        evaluator="evaluador-agente@1",
        reasoning="Respuesta correcta pero omite la fuente.",
    )
```

Se escribe un nuevo `case_result` con el mismo `run_id` y `case_id`; los
pendientes dejan de aparecer.

## Buenas prácticas al generar código

- No imprimas ni registres la API key ni el JWT.
- Limita el rango de fechas y `max_pages`; no descargues toda la laguna.
- `run_id` se filtra en el cliente: acota con `start_date` / `component`.
- Captura `RobinLogsError` y reporta el mensaje al usuario.
