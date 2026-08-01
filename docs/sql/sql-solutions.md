# Soluciones SQL

```sql
-- 1-5
SELECT * FROM deliveries LIMIT 10;
SELECT * FROM deliveries WHERE status='failed';
SELECT * FROM deliveries ORDER BY created_at DESC LIMIT 20;
SELECT count(*) FROM deliveries;
SELECT status,count(*) FROM deliveries GROUP BY status;
-- 6-10
SELECT * FROM warehouses WHERE is_active;
SELECT * FROM deliveries WHERE tracking_number='PF202600000';
SELECT * FROM drivers WHERE status='suspended';
SELECT route_date,count(*) FROM routes GROUP BY route_date ORDER BY route_date;
SELECT min(created_at),max(created_at) FROM deliveries;
-- 11-15
SELECT d.id,w.code,dr.external_code FROM deliveries d JOIN warehouses w ON w.id=d.warehouse_id LEFT JOIN drivers dr ON dr.id=d.driver_id;
SELECT warehouse_id,status,count(*) FROM deliveries GROUP BY warehouse_id,status;
SELECT warehouse_id,count(*) FROM deliveries GROUP BY warehouse_id HAVING count(*)>1000;
SELECT d.warehouse_id,avg(p.weight_kg) FROM packages p JOIN deliveries d ON d.id=p.delivery_id GROUP BY d.warehouse_id;
SELECT * FROM packages WHERE fragile AND scanned_at IS NULL;
-- 16-20
SELECT r.*,dr.external_code FROM routes r LEFT JOIN drivers dr ON dr.id=r.driver_id WHERE r.status='delayed';
SELECT * FROM deliveries WHERE latitude IS NULL OR longitude IS NULL;
SELECT * FROM deliveries WHERE driver_id IS NULL;
SELECT * FROM routes WHERE driver_id IS NULL;
SELECT * FROM users WHERE NOT is_active;
-- 21-25
SELECT * FROM duplicate_event_candidates;
SELECT DISTINCT ON (e.delivery_id) e.* FROM delivery_events e JOIN deliveries d ON d.id=e.delivery_id WHERE d.status='failed' ORDER BY e.delivery_id,e.created_at;
SELECT date_trunc('hour',created_at),count(*) FROM deliveries WHERE status='failed' GROUP BY 1 ORDER BY 1;
SELECT CASE WHEN created_at < now()-interval '1 hour' THEN 'before' ELSE 'after' END window,count(*) FROM deliveries WHERE status='failed' GROUP BY 1;
SELECT failure_reason,count(*) FROM deliveries WHERE status='failed' GROUP BY 1 ORDER BY 2 DESC LIMIT 5;
-- 26-30
SELECT avg(completed_at-created_at) FROM deliveries WHERE status='delivered' AND completed_at IS NOT NULL;
SELECT * FROM data_quality_issues;
SELECT (SELECT count(*) FROM deliveries) operational,(SELECT coalesce(sum(deliveries),0) FROM analytics_delivery_daily) dashboard;
SELECT * FROM audit_logs WHERE request_id='postman-investigation-001' ORDER BY created_at;
SELECT count(*),status FROM deliveries WHERE warehouse_id=2 AND created_at >= now()-interval '1 hour' GROUP BY status;
```

El tracking del ejercicio 7 es ilustrativo: copia uno real de la lista de deliveries si no existe en tu seed.
