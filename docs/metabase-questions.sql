# Consultas portables para Metabase

Ejecuta estas preguntas nativas dentro de la colección **NOC Operations Lab**. La inicialización conecta la base y crea la colección; estas consultas son idempotentes y evitan depender de APIs no estables de Metabase.

```sql
SELECT count(*) AS total_deliveries FROM deliveries;
SELECT status,count(*) FROM deliveries GROUP BY status ORDER BY count(*) DESC;
SELECT w.code,d.status,count(*) FROM deliveries d JOIN warehouses w ON w.id=d.warehouse_id GROUP BY w.code,d.status;
SELECT created_at::date,count(*) FROM deliveries GROUP BY 1 ORDER BY 1;
SELECT * FROM delivery_failure_summary ORDER BY failures DESC;
SELECT * FROM route_delay_summary ORDER BY route_date DESC;
SELECT * FROM data_quality_issues;
SELECT (SELECT count(*) FROM deliveries) operational_total,(SELECT COALESCE(sum(deliveries),0) FROM analytics_delivery_daily) analytics_total;
```
