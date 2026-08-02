from contextlib import asynccontextmanager
from datetime import datetime, timezone
import json
import time
import uuid
import redis
from fastapi import Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_redoc_html
from fastapi.responses import HTMLResponse, JSONResponse, Response
from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
)
from pydantic import BaseModel, Field
from sqlalchemy import func, text
from sqlalchemy.orm import Session
from .config import get_settings
from .db import get_db
from .models import (
    AuditLog,
    Delivery,
    DeliveryEvent,
    Driver,
    Incident,
    Route,
    ServiceDependency,
    User,
    Warehouse,
)
from .scenarios import SCENARIOS, active, random_ticket, set_active
from .security import (
    ApiError,
    current_user,
    issue_token,
    require_roles,
    verify_password,
)

REQ = Counter("http_requests_total", "HTTP requests", ["method", "path", "status"])
DUR = Histogram("http_request_duration_seconds", "HTTP duration", ["method", "path"])
ERR = Counter("http_errors_total", "HTTP errors", ["code"])
ACTIVE = Gauge("active_incidents", "Active lab incidents")
COMPLETED = Counter("deliveries_completed_total", "Completed deliveries")
FAILED = Counter("deliveries_failed_total", "Failed deliveries")
RETRIES = Counter("delivery_retry_total", "Delivery retries")
AUTHFAIL = Counter("authentication_failures_total", "Authentication failures")
DEP = Gauge("dependency_health", "Dependency health", ["name"])
QDEPTH = Gauge("redis_queue_depth", "Redis queue depth")
DBTIME = Histogram("database_query_duration_seconds", "Database query duration")


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="ParcelFlow NOC Training Lab",
    version="1.0.0",
    lifespan=lifespan,
    redoc_url=None,
)


@app.get("/redoc", include_in_schema=False)
async def redoc_html() -> HTMLResponse:
    return get_redoc_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - ReDoc",
        redoc_js_url="https://cdn.jsdelivr.net/npm/redoc@2.5.0/bundles/redoc.standalone.js",
    )


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request.state.request_id = request_id
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except ApiError as exc:
        response = error_response(request, exc)
    except Exception:
        ERR.labels("INTERNAL_ERROR").inc()
        response = error_response(
            request,
            ApiError(500, "INTERNAL_ERROR", "An unexpected internal error occurred"),
        )
    duration = time.perf_counter() - start
    path = request.url.path
    response.headers["X-Request-ID"] = request_id
    REQ.labels(request.method, path, str(response.status_code)).inc()
    DUR.labels(request.method, path).observe(duration)
    error_code = None
    if response.status_code >= 400:
        error_code = "HTTP_" + str(response.status_code)
    print(
        json.dumps(
            {
                "event": "http_request",
                "method": request.method,
                "path": path,
                "status_code": response.status_code,
                "duration_ms": round(duration * 1000, 2),
                "request_id": request_id,
                "user_id": getattr(request.state, "user_id", None),
                "warehouse_id": request.path_params.get("warehouse_id"),
                "driver_id": request.path_params.get("driver_id"),
                "delivery_id": request.path_params.get("delivery_id"),
                "error_code": error_code,
            }
        ),
        flush=True,
    )
    return response


def error_response(request: Request, exc: ApiError):
    ERR.labels(exc.code).inc()
    return JSONResponse(
        status_code=exc.status,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "request_id": getattr(request.state, "request_id", str(uuid.uuid4())),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "details": exc.details,
            }
        },
    )


@app.exception_handler(ApiError)
async def api_error(request: Request, exc: ApiError):
    return error_response(request, exc)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return error_response(
        request,
        ApiError(
            422,
            "VALIDATION_ERROR",
            "Request payload is invalid",
            {"fields": exc.errors()},
        ),
    )


@app.exception_handler(Exception)
async def generic_error(request: Request, exc: Exception):
    return error_response(
        request,
        ApiError(500, "INTERNAL_ERROR", "An unexpected internal error occurred"),
    )


class Login(BaseModel):
    email: str
    password: str


class DriverStatus(BaseModel):
    status: str = Field(pattern="^(active|inactive|suspended|onboarding)$")


class Attempt(BaseModel):
    latitude: float | None = None
    longitude: float | None = None


class Complete(Attempt):
    photo_url: str | None = None
    signature_name: str | None = None


class Fail(BaseModel):
    reason: str = Field(min_length=3, max_length=100)


def dump(obj):
    return {
        c.name: (
            getattr(obj, c.name).isoformat()
            if isinstance(getattr(obj, c.name), datetime)
            else getattr(obj, c.name)
        )
        for c in obj.__table__.columns
    }


def delivery_or_404(db, id):
    d = db.get(Delivery, id)
    if not d:
        raise ApiError(404, "DELIVERY_NOT_FOUND", "Delivery was not found")
    return d


def scenario_guard(db: Session, delivery: Delivery | None = None):
    if active(db, "database_lock_latency"):
        time.sleep(1.2)
        raise ApiError(504, "DATABASE_TIMEOUT", "Database query timed out")
    if (
        delivery
        and active(db, "warehouse_configuration_missing")
        and delivery.warehouse_id == 2
    ):
        raise ApiError(
            503,
            "WAREHOUSE_CONFIGURATION_MISSING",
            "Warehouse configuration is unavailable",
        )


@app.get("/health/live")
def live():
    return {"status": "live"}


@app.get("/health/ready")
def ready(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ready"}


@app.get("/health/dependencies")
def dependencies(db: Session = Depends(get_db)):
    items = db.query(ServiceDependency).all()
    for x in items:
        DEP.labels(x.name).set(1 if x.status == "UP" else 0)
    return {"dependencies": [dump(x) for x in items]}


@app.get("/metrics")
def metrics(db: Session = Depends(get_db)):
    started = time.perf_counter()
    dependencies = db.query(ServiceDependency).all()
    DBTIME.observe(time.perf_counter() - started)
    for dependency in dependencies:
        DEP.labels(dependency.name).set(1 if dependency.status == "UP" else 0)
    active_count = db.query(Incident).filter_by(is_active=True).count()
    ACTIVE.set(active_count)
    if active(db, "redis_queue_backlog"):
        QDEPTH.set(250)
    else:
        try:
            QDEPTH.set(
                int(
                    redis.from_url(get_settings().redis_url).get("lab:retry:rate-limit")
                    or 0
                )
            )
        except redis.RedisError:
            QDEPTH.set(0)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/api/v1/auth/login")
def login(payload: Login, db: Session = Depends(get_db)):
    user = (
        db.query(User).filter(func.lower(User.email) == payload.email.lower()).first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        AUTHFAIL.inc()
        raise ApiError(401, "INVALID_CREDENTIALS", "Invalid email or password")
    if not user.is_active:
        raise ApiError(403, "USER_DISABLED", "User is disabled")
    if (
        active(db, "driver_account_suspended")
        and user.email == "driver0001@noclab.local"
    ):
        raise ApiError(403, "DRIVER_SUSPENDED", "Driver account is suspended")
    return {
        "access_token": issue_token(user, expired=active(db, "auth_expired_token")),
        "token_type": "bearer",
        "user": dump(user),
    }


@app.get("/api/v1/auth/me")
def me(user: User = Depends(current_user)):
    return dump(user)


@app.get("/api/v1/warehouses")
def warehouses(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return [dump(x) for x in db.query(Warehouse).order_by(Warehouse.code)]


@app.get("/api/v1/warehouses/{warehouse_id}")
def warehouse(
    warehouse_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    x = db.get(Warehouse, warehouse_id)
    if not x:
        raise ApiError(404, "WAREHOUSE_NOT_FOUND", "Warehouse was not found")
    return dump(x)


@app.get("/api/v1/warehouses/{warehouse_id}/health")
def warehouse_health(
    warehouse_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    x = db.get(Warehouse, warehouse_id)
    if not x:
        raise ApiError(404, "WAREHOUSE_NOT_FOUND", "Warehouse was not found")
    return {
        "warehouse_id": warehouse_id,
        "status": (
            "degraded"
            if active(db, "warehouse_configuration_missing") and warehouse_id == 2
            else "healthy"
        ),
    }


@app.get("/api/v1/drivers")
def drivers(
    warehouse_id: int | None = None,
    status: str | None = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    q = db.query(Driver)
    q = q.filter_by(warehouse_id=warehouse_id) if warehouse_id else q
    q = q.filter_by(status=status) if status else q
    return [dump(x) for x in q.limit(min(limit, 200))]


@app.get("/api/v1/drivers/{driver_id}")
def driver(
    driver_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    x = db.get(Driver, driver_id)
    if not x:
        raise ApiError(404, "DRIVER_NOT_FOUND", "Driver was not found")
    return dump(x)


@app.patch("/api/v1/drivers/{driver_id}/status")
def patch_driver(
    driver_id: int,
    payload: DriverStatus,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "warehouse_manager")),
):
    x = db.get(Driver, driver_id)
    if not x:
        raise ApiError(404, "DRIVER_NOT_FOUND", "Driver was not found")
    x.status = payload.status
    db.commit()
    return dump(x)


@app.get("/api/v1/routes")
def routes(
    route_date: str | None = None,
    warehouse_id: int | None = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    q = db.query(Route)
    q = q.filter_by(warehouse_id=warehouse_id) if warehouse_id else q
    q = q.filter_by(route_date=route_date) if route_date else q
    return [dump(x) for x in q.order_by(Route.route_date.desc()).limit(min(limit, 200))]


@app.get("/api/v1/routes/{route_id}")
def route(
    route_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    x = db.get(Route, route_id)
    if not x:
        raise ApiError(404, "ROUTE_NOT_FOUND", "Route was not found")
    return dump(x)


@app.get("/api/v1/routes/{route_id}/deliveries")
def route_deliveries(
    route_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return [dump(x) for x in db.query(Delivery).filter_by(route_id=route_id).limit(500)]


@app.get("/api/v1/deliveries")
def deliveries(
    status: str | None = None,
    warehouse_id: int | None = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    q = db.query(Delivery)
    q = q.filter_by(status=status) if status else q
    q = q.filter_by(warehouse_id=warehouse_id) if warehouse_id else q
    return [dump(x) for x in q.order_by(Delivery.id).limit(min(limit, 200))]


@app.get("/api/v1/deliveries/tracking/{tracking_number}")
def tracking(
    tracking_number: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    x = db.query(Delivery).filter_by(tracking_number=tracking_number).first()
    if not x:
        raise ApiError(404, "DELIVERY_NOT_FOUND", "Delivery was not found")
    scenario_guard(db, x)
    return dump(x)


@app.get("/api/v1/deliveries/{delivery_id}")
def delivery(
    delivery_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    x = delivery_or_404(db, delivery_id)
    scenario_guard(db, x)
    return dump(x)


@app.get("/api/v1/deliveries/{delivery_id}/events")
def events(
    delivery_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    delivery_or_404(db, delivery_id)
    return [
        dump(x)
        for x in db.query(DeliveryEvent)
        .filter_by(delivery_id=delivery_id)
        .order_by(DeliveryEvent.created_at)
    ]


def event(db, d, kind, request):
    key = str(uuid.uuid4())
    db.add(
        DeliveryEvent(
            delivery_id=d.id,
            event_type=kind,
            event_idempotency_key=key,
            payload={},
            source="api",
        )
    )
    if active(db, "duplicate_delivery_events"):
        db.add(
            DeliveryEvent(
                delivery_id=d.id,
                event_type=kind,
                event_idempotency_key=key,
                payload={"retry_after_timeout": True},
                source="api-retry",
            )
        )
    db.add(
        AuditLog(
            user_id=getattr(request.state, "user_id", None),
            action=kind,
            entity_type="delivery",
            entity_id=str(d.id),
            payload={},
            request_id=request.state.request_id,
        )
    )


@app.post("/api/v1/deliveries/{delivery_id}/attempt")
def attempt(
    delivery_id: int,
    payload: Attempt,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    d = delivery_or_404(db, delivery_id)
    if d.status not in ("assigned", "out_for_delivery", "pending"):
        raise ApiError(
            409,
            "INVALID_DELIVERY_STATE",
            "Delivery cannot be attempted in its current state",
        )
    d.status = "out_for_delivery"
    d.attempted_at = datetime.now(timezone.utc)
    event(db, d, "attempted", request)
    db.commit()
    return dump(d)


@app.post("/api/v1/deliveries/{delivery_id}/complete")
def complete(
    delivery_id: int,
    payload: Complete,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    d = delivery_or_404(db, delivery_id)
    scenario_guard(db, d)
    if active(db, "role_permission_mismatch") and user.role == "support":
        raise ApiError(403, "ROLE_FORBIDDEN", "Your role does not allow completion")
    if active(db, "partial_dependency_outage"):
        raise ApiError(
            503,
            "DEPENDENCY_UNAVAILABLE",
            "Address validation dependency is unavailable",
        )
    if d.status in ("delivered", "cancelled", "returned"):
        raise ApiError(
            409,
            "INVALID_DELIVERY_STATE",
            "Delivery cannot be completed in its current state",
        )
    if (
        active(db, "delivery_completion_500")
        and d.photo_required
        and not payload.photo_url
    ):
        raise ApiError(500, "PHOTO_PROCESSING_ERROR", "Completion processing failed")
    if active(db, "invalid_delivery_payload") and d.priority == "express":
        raise ApiError(
            422,
            "INVALID_DELIVERY_PAYLOAD",
            "Express delivery proof is rejected by validation",
        )
    if (
        (d.photo_required and not payload.photo_url)
        or (d.signature_required and not payload.signature_name)
        or (not payload.latitude or not payload.longitude)
    ):
        raise ApiError(
            422,
            "INVALID_DELIVERY_PAYLOAD",
            "Required proof, signature, or GPS is missing",
        )
    d.status = "delivered"
    d.completed_at = datetime.now(timezone.utc)
    event(db, d, "completed", request)
    db.commit()
    COMPLETED.inc()
    return dump(d)


@app.post("/api/v1/deliveries/{delivery_id}/fail")
def fail(
    delivery_id: int,
    payload: Fail,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    d = delivery_or_404(db, delivery_id)
    if d.status in ("delivered", "cancelled", "returned"):
        raise ApiError(
            409,
            "INVALID_DELIVERY_STATE",
            "Delivery cannot be failed in its current state",
        )
    d.status = "failed"
    d.failure_reason = payload.reason
    event(db, d, "failed", request)
    db.commit()
    FAILED.inc()
    return dump(d)


@app.post("/api/v1/deliveries/{delivery_id}/retry")
def retry(
    delivery_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    d = delivery_or_404(db, delivery_id)
    if active(db, "retry_storm_rate_limit"):
        try:
            client = redis.from_url(get_settings().redis_url)
            depth = client.incr("lab:retry:rate-limit")
            client.expire("lab:retry:rate-limit", 60)
            QDEPTH.set(depth)
        except redis.RedisError:
            pass
        raise ApiError(429, "RATE_LIMITED", "Retry limit exceeded; try later")
    if d.status != "failed":
        raise ApiError(
            409, "INVALID_DELIVERY_STATE", "Only failed deliveries can be retried"
        )
    d.status = "assigned"
    d.failure_reason = None
    event(db, d, "retry", request)
    db.commit()
    RETRIES.inc()
    return dump(d)


@app.get("/api/v1/analytics/summary")
def summary(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.query(Delivery.status, func.count()).group_by(Delivery.status).all()
    if not active(db, "stale_analytics_dashboard"):
        db.execute(text("REFRESH MATERIALIZED VIEW analytics_delivery_daily"))
        db.commit()
    dashboard_total = db.execute(
        text("SELECT COALESCE(sum(deliveries), 0) FROM analytics_delivery_daily")
    ).scalar_one()
    return {
        "by_status": dict(rows),
        "total": db.query(Delivery).count(),
        "analytics_total": dashboard_total,
        "freshness": "stale" if active(db, "stale_analytics_dashboard") else "current",
    }


@app.get("/api/v1/analytics/warehouses")
def analytics_warehouses(
    db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return [
        dict(x._mapping)
        for x in db.execute(
            text(
                "SELECT warehouse_id, count(*) deliveries, count(*) FILTER (WHERE status='failed') failed FROM deliveries GROUP BY warehouse_id ORDER BY warehouse_id"
            )
        )
    ]


@app.get("/api/v1/analytics/errors")
def analytics_errors(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return [
        dict(x._mapping)
        for x in db.execute(
            text(
                "SELECT action, count(*) AS count FROM audit_logs GROUP BY action ORDER BY count DESC"
            )
        )
    ]


@app.get("/api/v1/analytics/latency")
def analytics_latency(
    db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return {"note": "Use Prometheus histogram_quantile for live latency analysis."}


def admin_key(x_lab_admin_key: str | None = Header(default=None)):
    if x_lab_admin_key != get_settings().lab_admin_key:
        raise ApiError(403, "ADMIN_KEY_INVALID", "Valid X-Lab-Admin-Key is required")


@app.get("/api/v1/lab/scenarios")
def scenario_list(db: Session = Depends(get_db), _: None = Depends(admin_key)):
    return [dump(x) for x in db.query(Incident).order_by(Incident.scenario_key)]


@app.post("/api/v1/lab/scenarios/{scenario_key}/activate")
def activate(
    scenario_key: str, db: Session = Depends(get_db), _: None = Depends(admin_key)
):
    try:
        result = set_active(db, scenario_key, True)
        ACTIVE.set(db.query(Incident).filter_by(is_active=True).count())
        if scenario_key == "redis_queue_backlog":
            QDEPTH.set(250)
        return dump(result)
    except KeyError:
        raise ApiError(404, "SCENARIO_NOT_FOUND", "Scenario was not found")


@app.post("/api/v1/lab/scenarios/{scenario_key}/deactivate")
def deactivate(
    scenario_key: str, db: Session = Depends(get_db), _: None = Depends(admin_key)
):
    try:
        result = set_active(db, scenario_key, False)
        ACTIVE.set(db.query(Incident).filter_by(is_active=True).count())
        if scenario_key == "redis_queue_backlog":
            QDEPTH.set(0)
        return dump(result)
    except KeyError:
        raise ApiError(404, "SCENARIO_NOT_FOUND", "Scenario was not found")


@app.post("/api/v1/lab/scenarios/random")
def random_scenario(db: Session = Depends(get_db), _: None = Depends(admin_key)):
    result = random_ticket(db)
    ACTIVE.set(db.query(Incident).filter_by(is_active=True).count())
    return result


@app.post("/api/v1/lab/scenarios/reset")
def reset_scenarios(db: Session = Depends(get_db), _: None = Depends(admin_key)):
    for key in SCENARIOS:
        set_active(db, key, False)
    ACTIVE.set(0)
    QDEPTH.set(0)
    return {"status": "reset"}
