# Solución 06

Root cause: `warehouse_configuration_missing` afecta warehouse 2/PF-02. Alcance: deliveries del hub, otros hubs sanos. Evidencia: 503, `/warehouses/2/health`, `warehouses.configuration` y comparación con PF-01. SQL: `SELECT code,configuration FROM warehouses WHERE id IN (1,2);`. Clasificación: configuración. Mitigación: restaurar configuración; prevención: validación de config al desplegar.
