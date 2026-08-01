# Solución 10

Root cause: `stale_analytics_dashboard` evita refresh de `analytics_delivery_daily`. Alcance: reporting, no fuente operacional. Evidencia: `analytics_total` distinto a `total`, SQL de la vista materializada y API operacional correcta. SQL: `SELECT count(*) FROM deliveries; SELECT sum(deliveries) FROM analytics_delivery_daily;`. Clasificación: datos desactualizados. Mitigación: `REFRESH MATERIALIZED VIEW analytics_delivery_daily;`; prevención: monitor de freshness.
