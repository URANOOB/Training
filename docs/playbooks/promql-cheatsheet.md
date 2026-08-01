# PromQL rápido

```promql
sum(rate(http_requests_total[1m]))
sum by (status) (rate(http_requests_total[5m]))
100 * sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))
histogram_quantile(0.95, sum by (le,path) (rate(http_request_duration_seconds_bucket[5m])))
active_incidents
dependency_health
redis_queue_depth
increase(authentication_failures_total[15m])
```
