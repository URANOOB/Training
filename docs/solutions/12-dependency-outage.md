# Solución 12

Root cause: `partial_dependency_outage` marca address-validation DOWN y bloquea completions. Alcance: operaciones que validan dirección; GET sigue sano. Evidencia: `/health/dependencies`, 503 `DEPENDENCY_UNAVAILABLE`, request ID y `dependency_health`. SQL: `SELECT name,status,latency_ms FROM service_dependencies;`. Clasificación: dependencia. Mitigación: failover/bypass autorizado; prevención: circuit breaker y health checks por operación.
