# SQL cheatsheet

```sql
SELECT * FROM deliveries WHERE status = 'failed' ORDER BY created_at DESC LIMIT 20;
SELECT warehouse_id, count(*) FROM deliveries GROUP BY warehouse_id;
SELECT d.id, w.code FROM deliveries d JOIN warehouses w ON w.id=d.warehouse_id;
SELECT status, count(*) FROM deliveries GROUP BY status HAVING count(*) > 100;
SELECT date_trunc('day', created_at), avg(completed_at-created_at) FROM deliveries GROUP BY 1;
WITH failed AS (SELECT * FROM deliveries WHERE status='failed') SELECT * FROM failed;
```

Use siempre fechas con zona horaria y `LIMIT` durante la exploración inicial.
