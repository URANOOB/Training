# Códigos HTTP del laboratorio

| Código | Significado local | Acción NOC |
|---|---|---|
| 200/201 | Operación correcta/creada | Validar payload y request ID. |
| 400 | Request semánticamente incorrecto | Corregir input o contrato. |
| 401 | Sin autenticación/token inválido o expirado | Revisar Bearer y vencimiento. |
| 403 | Usuario autenticado sin permiso | Revisar rol, estado y admin key. |
| 404 | Recurso inexistente | Confirmar ID/tracking y alcance. |
| 409 | Transición de estado incompatible | Revisar historial de la delivery. |
| 422 | Validación de body falló | Revisar GPS, foto, firma y schema. |
| 429 | Límite de retries | Reducir reintentos y revisar Redis. |
| 500 | Falla controlada de backend | Capturar request ID y escalar. |
| 502/503 | Dependencia/configuración no disponible | Revisar health y dependencia. |
| 504 | Timeout | Correlacionar latencia, pool y DB. |
