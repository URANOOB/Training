# Postman troubleshooting

Si aparece 401, vuelve a ejecutar Login y confirma el environment activo. Si aparece 403, revisa rol y `X-Lab-Admin-Key`; no confundas ambos controles. Si hay 422, compara body con los campos requeridos. Guarda request, hora y `X-Request-ID` antes de repetir. La repetición de retries puede activar 429 cuando el escenario esté activo.
