# Guía de Postman

Importa primero el Environment y después la Collection. Selecciona **NOC Lab Local** y ejecuta `Authentication / Login (save token)`; su test guarda `access_token` como `{{token}}` y verifica el header `X-Request-ID`.

- **Params:** usa, por ejemplo, `warehouse_id`, `status` y `limit` en las listas. Postman los muestra en la pestaña Params y los convierte en query string.
- **Authorization:** las consultas operativas usan `Authorization: Bearer {{token}}`. Los escenarios no usan ese token: requieren `X-Lab-Admin-Key: {{labAdminKey}}`.
- **Body:** los POST/PATCH usan JSON y `Content-Type: application/json`. Prueba un body vacío en Complete para observar `422`.
- **Tests:** cada respuesta puede verificarse con `pm.response.to.have.status(200)` y `pm.response.headers.has('X-Request-ID')`. Los errores tienen `error.code`, `error.message`, `error.request_id`, `error.timestamp` y `error.details`.
- **Seguimiento:** añade `X-Request-ID: postman-investigation-001`, reproduce el caso y en Grafana Explore consulta `{container=~".*api.*"} |= "postman-investigation-001"`. Conserva el mismo valor en la escalación.

Activa casos desde `Incident Scenarios`, repite el request operativo y reinicia escenarios al terminar. Los ejemplos 401, 404 y 422 son seguros siempre; para 429, 500 y 503 sigue la descripción del request y activa el escenario asociado.
