# Solución 05

Root cause: `delivery_completion_500` simula fallo al procesar foto ausente en una delivery que la exige. Alcance: completions `photo_required=true` sin URL. Evidencia: 500 `PHOTO_PROCESSING_ERROR`, request ID, logs y tasa 5xx. SQL: `SELECT id,photo_required FROM deliveries WHERE photo_required AND status NOT IN ('delivered','cancelled','returned') LIMIT 20;`. Clasificación: backend. Mitigación: aportar proof válido o desactivar escenario; prevención: validación previa y manejo de error no-500.
