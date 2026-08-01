# Solución 02

Root cause: `role_permission_mismatch` bloquea completion de `support`. Alcance: support en completion, no lecturas ni engineer. Evidencia: 403 `ROLE_FORBIDDEN`, comparación de roles y audit/logs. SQL: `SELECT email,role,is_active FROM users WHERE email IN ('support@noclab.local','engineer@noclab.local');`. Clasificación: permisos/configuración. Mitigación: usar engineer autorizado; prevención: pruebas de matriz RBAC.
