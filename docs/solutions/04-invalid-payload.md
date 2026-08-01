# Solución 04

Root cause: `invalid_delivery_payload` rechaza completion de prioridad express. Alcance: express completion. Evidencia: 422 `INVALID_DELIVERY_PAYLOAD`, body sanitizado, flags de delivery. SQL: `SELECT id,priority,photo_required,signature_required FROM deliveries WHERE id=:id;`. Clasificación: contrato/configuración. Mitigación: enrutar o corregir schema; prevención: contract tests de mobile/API.
