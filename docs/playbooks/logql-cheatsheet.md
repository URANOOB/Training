# LogQL rápido

```logql
{container=~".*api.*"}
{container=~".*api.*"} |= "postman-investigation-001"
{container=~".*api.*"} |= "\"status_code\": 500"
{container=~".*api.*"} |= "\"warehouse_id\": 2"
{container=~".*api.*"} |= "\"delivery_id\": 42"
{container=~".*api.*"} | json | duration_ms > 1000
sum by (container) (count_over_time({container=~".*api.*"} |= "INTERNAL_ERROR" [5m]))
```

Los logs JSON contienen method, path, status_code, duration_ms y request_id. Nunca busques ni compartas tokens o contraseñas.
