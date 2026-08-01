from datetime import datetime, timezone
import random
from sqlalchemy.orm import Session
from .models import Delivery, Incident, ServiceDependency

SCENARIOS = {
    "auth_expired_token": (
        "Expired authentication tokens",
        "Support users report unexpected 401 responses.",
        {},
    ),
    "role_permission_mismatch": (
        "Role permission mismatch",
        "Authenticated users cannot complete deliveries.",
        {},
    ),
    "driver_account_suspended": (
        "Suspended driver account",
        "One driver cannot access the mobile workflow.",
        {},
    ),
    "invalid_delivery_payload": (
        "Invalid delivery payload",
        "Completion validation rejects incomplete proof.",
        {},
    ),
    "delivery_completion_500": (
        "Completion error",
        "Some photo-required delivery completions fail.",
        {},
    ),
    "warehouse_configuration_missing": (
        "Warehouse configuration missing",
        "A warehouse delivery workflow is unavailable.",
        {"warehouse_code": "PF-02"},
    ),
    "database_lock_latency": (
        "Database lock latency",
        "Operations report slow and timed-out requests.",
        {},
    ),
    "retry_storm_rate_limit": (
        "Retry storm",
        "Clients report intermittent rate limiting.",
        {},
    ),
    "duplicate_delivery_events": (
        "Duplicate delivery events",
        "Event history may contain repeated updates.",
        {},
    ),
    "stale_analytics_dashboard": (
        "Stale analytics",
        "Dashboard values differ from operational data.",
        {},
    ),
    "redis_queue_backlog": (
        "Redis queue backlog",
        "Pending deliveries are not advancing normally.",
        {},
    ),
    "partial_dependency_outage": (
        "Address validation outage",
        "Address-dependent operations are failing.",
        {},
    ),
}


def bootstrap_scenarios(db: Session):
    for key, (title, description, config) in SCENARIOS.items():
        if not db.query(Incident).filter_by(scenario_key=key).first():
            db.add(
                Incident(
                    scenario_key=key,
                    title=title,
                    description=description,
                    configuration=config,
                )
            )
    if not db.query(ServiceDependency).filter_by(name="address-validation").first():
        db.add(ServiceDependency(name="address-validation", status="UP", latency_ms=25))
    db.commit()


def active(db: Session, key: str) -> bool:
    item = db.query(Incident).filter_by(scenario_key=key, is_active=True).first()
    return item is not None


def set_active(db: Session, key: str, value: bool):
    item = db.query(Incident).filter_by(scenario_key=key).first()
    if not item:
        raise KeyError(key)
    item.is_active = value
    item.activated_at = datetime.now(timezone.utc) if value else item.activated_at
    item.deactivated_at = datetime.now(timezone.utc) if not value else None
    if key == "partial_dependency_outage":
        dep = db.query(ServiceDependency).filter_by(name="address-validation").one()
        dep.status = "DOWN" if value else "UP"
    if key == "stale_analytics_dashboard" and value:
        db.add(
            Delivery(
                route_id=1,
                warehouse_id=1,
                driver_id=1,
                tracking_number=f"STALE-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}",
                recipient_name="Synthetic Analytics Record",
                address="1 Training Avenue",
                latitude=35.0,
                longitude=-96.0,
                status="pending",
                priority="standard",
                photo_required=False,
                signature_required=False,
            )
        )
    db.commit()
    return item


def random_ticket(db: Session):
    key = random.choice(list(SCENARIOS))
    set_active(db, key, True)
    reports = [
        "Drivers report delivery updates are not completing.",
        "The warehouse team reports an intermittent operations problem.",
        "Support reports an increase in failed workflow requests.",
    ]
    return {
        "ticket": f"INC-{datetime.now().year}-{random.randint(1000, 9999)}",
        "priority": "P2",
        "reported_by": "ParcelFlow Operations",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "description": f'"{random.choice(reports)} Please investigate."',
    }
