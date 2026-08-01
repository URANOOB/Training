# Solución 01

Root cause: `auth_expired_token` emite JWT ya vencidos. Alcance: sesiones nuevas; no es un warehouse ni dependencia. Evidencia: `/auth/me` 401, log/request ID y `authentication_failures_total`. SQL: `SELECT email,is_active,role FROM users WHERE email='support@noclab.local';`. Escalación: adjunta ID, hora y token redacted. Mitigación: desactivar escenario/rotar emisor. Prevención: alerta de expiración inválida.
