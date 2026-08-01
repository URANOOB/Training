# Investigación de incidentes

1. Confirma el síntoma y anota hora, usuario, warehouse, endpoint y HTTP.
2. Determina cuándo empezó con métricas, logs y la hora del ticket.
3. Acota alcance: todos/uno de los usuarios, warehouses, rutas o deliveries.
4. Reproduce con un request mínimo en Postman y conserva `X-Request-ID`.
5. Revisa respuesta de API, luego Loki por ID, `error_code` y campos de entidad.
6. Consulta PostgreSQL sin modificar datos; contrasta fuente operacional y vistas analíticas.
7. Examina Grafana: tasa de error, p95/p99, dependencias, cola y volumen.
8. Formula hipótesis, busca evidencia que la refute y verifica dependencias.
9. Mitiga solo cuando sea seguro y dentro de la autorización; si no, escala con evidencia.
10. Documenta resolución, impacto, cronología y prevención en el RCA.
