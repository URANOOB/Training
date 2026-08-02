# ParcelFlow NOC Operations Training Lab

Un laboratorio local, educativo y completamente ficticio para practicar soporte de operaciones de última milla. ParcelFlow no es software de una empresa real y todos los nombres, direcciones, usuarios y datos son sintéticos.

No es un sistema de despacho real ni debe conectarse a datos, cuentas o credenciales de producción.

## Arquitectura

```mermaid
flowchart LR
  TG[Traffic Generator] --> API[FastAPI API]
  API --> PG[(PostgreSQL)]
  API --> R[(Redis)]
  PG --> MB[Metabase]
  API --> PT[Promtail]
  TG --> PT
  PT --> L[Loki]
  API --> P[Prometheus]
  P --> G[Grafana]
  L --> G
```

## Requisitos

- Docker Desktop en ejecución (Windows 11 con WSL2, Linux o macOS).
- Puertos libres: 3000, 3001, 3100, 5432, 6379, 8000, 8080 y 9090.
- PowerShell 7+ en Windows o Bash, `curl` y Docker Compose en Linux/macOS.

## Inicio rápido

Windows:

```powershell
./start-lab.ps1
```

Linux/macOS:

```bash
chmod +x start-lab.sh scripts/*.sh
./start-lab.sh
```

El arranque crea `.env` desde `.env.example` solo si no existe, construye los contenedores, crea el esquema y vistas, carga datos deterministas, prepara Metabase y ejecuta smoke tests. El uso normal es inferior a 6 GB de RAM; si Docker Desktop está muy limitado, asigne 4 GB o más a su VM.

## Servicios

| Servicio | URL / puerto |
|---|---|
| API y Swagger | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| Adminer | http://localhost:8080 |
| Metabase | http://localhost:3000 |
| Grafana | http://localhost:3001 |
| Prometheus | http://localhost:9090 |
| Loki | http://localhost:3100 |
| PostgreSQL | localhost:5432 |
| Redis | localhost:6379 |

## Credenciales exclusivamente locales

| Uso | Usuario | Contraseña |
|---|---|---|
| Support | support@noclab.local | training123 |
| Engineer | engineer@noclab.local | training123 |
| Warehouse manager | manager@noclab.local | training123 |
| Driver | driver0001@noclab.local | training123 |
| Admin | admin@noclab.local | training123 |
| Grafana | admin | noclabadmin |
| Metabase | admin@noclab.local | noclabadmin123 |
| PostgreSQL (solo lectura) | noc_reader | noc_reader_password |

Los roles `admin` y `warehouse_manager` pueden cambiar el estado de un conductor. Los roles autenticados pueden consultar el estado operativo; los escenarios permiten practicar denegaciones y errores de permisos. Los endpoints de escenarios requieren el header `X-Lab-Admin-Key: local-lab-admin-key` (o el valor de `.env`).

Adminer: seleccione PostgreSQL, servidor `postgres` si entra desde la red Docker (o `host.docker.internal`/`localhost` desde su host), base `noclab` y el usuario `noc_reader`. Ese usuario solo tiene `SELECT`.

## Comandos cotidianos

```powershell
# Escenario aleatorio (PowerShell)
./scripts/scenario.ps1 random
# Reiniciar datos deterministas
docker compose exec api python -m app.cli.seed --reset
# Pruebas, estilo y lint
docker compose exec api pytest -q
docker compose exec api ruff check .
docker compose exec api black --check .
# Detener sin perder datos
./stop-lab.ps1
```

```bash
./scripts/scenario.sh random
docker compose exec api python -m app.cli.seed --reset
docker compose exec api pytest -q
./stop-lab.sh
```

`reset-lab.ps1` y `reset-lab.sh` piden confirmación y eliminan únicamente los volúmenes `postgres_data` y `metabase_data` del proyecto antes de reconstruirlo. Para liberar puertos, pare procesos locales que los estén usando o cambie el mapeo de puertos en `docker-compose.yml` antes de iniciar.

## Escenarios y práctica

Ejecute `./scripts/scenario.ps1 list` para ver las claves y sus títulos, y `random` para recibir un ticket sin causa raíz. Los archivos en `docs/challenges/` usan el formato `NN-clave_del_escenario.md`, por lo que el texto después de `NN-` es exactamente la clave que debe usar para activarlo. Active uno de forma explícita con:

```powershell
./scripts/scenario.ps1 activate delivery_completion_500
./scripts/scenario.ps1 reset
```

Importe `postman/NOC-Lab.postman_collection.json` y `postman/NOC-Lab-Local.postman_environment.json` en Postman. Seleccione el ambiente, ejecute **Login (save token)** y siga [la guía de Postman](docs/postman-guide.md). Los retos viven en `docs/challenges/`; sus respuestas están separadas en `docs/solutions/`.

## Verificación y troubleshooting

Compruebe `docker compose ps`, abra `/health/ready` y ejecute `scripts/smoke-test.ps1` o `.sh`. Si el API no arranca, mire `docker compose logs api postgres redis`. Si Metabase tarda en inicializar, ejecute de nuevo `docker compose exec api python -m app.cli.configure_metabase`; es idempotente. Si Loki no muestra datos aún, espere aproximadamente 15 segundos y genere una petición en Swagger o Postman.

El tráfico sintético se puede pausar configurando `TRAFFIC_GENERATOR_ENABLED=false` en `.env` y recreando el servicio (`docker compose up -d --force-recreate traffic-generator`).

## Primera práctica recomendada

1. Ejecute un incidente aleatorio y lea el ticket.
2. Reproduzca el síntoma con la colección Postman y copie `X-Request-ID`.
3. Busque ese ID en Loki, consulte los registros relacionados en PostgreSQL y revise Grafana.
4. Determine inicio, alcance, prioridad y dependencia afectada.
5. Redacte una escalación usando `docs/playbooks/escalation-template.md`.
6. Compare la investigación con la solución solo al final.
