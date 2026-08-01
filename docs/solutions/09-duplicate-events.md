# Solución 09

Root cause: `duplicate_delivery_events` inserta segundo evento con igual idempotency key tras retry simulado. Alcance: mutaciones mientras está activo. Evidencia: vista `duplicate_event_candidates`, eventos de un delivery y payload `retry_after_timeout`. SQL: `SELECT * FROM duplicate_event_candidates;`. Clasificación: datos/idempotencia. Mitigación: deduplicar consumidor; prevención: constraint o almacenamiento de clave procesada.
