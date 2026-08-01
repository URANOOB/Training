# Solución 07

Root cause: `database_lock_latency` introduce espera y 504 en lookups. Alcance: endpoints protegidos por el guard, no necesariamente todo el stack. Evidencia: Prometheus p95/p99, Loki `duration_ms`, 504 `DATABASE_TIMEOUT`. SQL útil: `SELECT now(),count(*) FROM deliveries;` para comprobar disponibilidad. Clasificación: latencia/infraestructura simulada. Mitigación: desactivar escenario; prevención: alertas de pool/latencia y timeouts diferenciados.
