# Solución 08

Root cause: `retry_storm_rate_limit` simula contador Redis saturado. Alcance: endpoint retry, no consultas. Evidencia: 429 `RATE_LIMITED`, `redis_queue_depth`, logs de traffic generator. SQL: `SELECT action,count(*) FROM audit_logs WHERE action='retry' GROUP BY action;`. Clasificación: rate limiting/cliente. Mitigación: backoff y detener reintentos; prevención: jitter y circuit breaker.
