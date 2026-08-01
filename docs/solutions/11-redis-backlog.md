# Solución 11

Root cause: `redis_queue_backlog` representa worker lento y cola pendiente. Alcance: handoff/retry de deliveries, no autenticación. Evidencia: `redis_queue_depth`, pending count y logs. SQL: `SELECT status,count(*) FROM deliveries GROUP BY status;`. Clasificación: dependencia/cola. Mitigación: pausar generación o escalar worker; prevención: alertas por backlog y capacidad.
