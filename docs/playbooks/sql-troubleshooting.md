# SQL troubleshooting

En Adminer usa `noc_reader`. Empieza por una consulta limitada, filtra por periodo UTC y contrasta `deliveries` (fuente operacional) contra `analytics_delivery_daily` (materializada). Revisa `duplicate_event_candidates`, `data_quality_issues` y `audit_logs.request_id` para correlación. No ejecutes DELETE, UPDATE ni DDL con el usuario de estudiante.
