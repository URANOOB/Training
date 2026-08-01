# Solución 03

Root cause: `driver_account_suspended` bloquea solo `driver0001`. Alcance: un usuario/driver. Evidencia: 403 `DRIVER_SUSPENDED`, `drivers.status`, otros logins correctos. SQL: `SELECT d.external_code,d.status,u.is_active FROM drivers d JOIN users u ON u.id=d.user_id WHERE u.email='driver0001@noclab.local';`. Clasificación: datos/estado de cuenta. Mitigación: validar suspensión y restaurar con autorización; prevención: reconciliación de estados.
