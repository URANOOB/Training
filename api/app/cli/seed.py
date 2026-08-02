from datetime import datetime, timedelta, timezone
import random
from sqlalchemy import text
from app.config import get_settings
from app.db import Base, SessionLocal, engine
from app.models import (
    Delivery,
    DeliveryEvent,
    Driver,
    Package,
    Route,
    User,
    Warehouse,
)
from app.scenarios import bootstrap_scenarios
from app.security import hash_password


def main(reset: bool = False):
    rng = random.Random(get_settings().seed_value)
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        if reset:
            db.execute(
                text(
                    "TRUNCATE audit_logs, delivery_events, packages, deliveries, routes, drivers, users, warehouses, incidents, service_dependencies RESTART IDENTITY CASCADE"
                )
            )
            db.commit()
        if db.query(Delivery).count():
            print("Seed already exists; use --reset to replace it.")
            return
        now = datetime.now(timezone.utc)
        roles = [
            ("support@noclab.local", "support"),
            ("engineer@noclab.local", "engineer"),
            ("manager@noclab.local", "warehouse_manager"),
            ("driver0001@noclab.local", "driver"),
            ("admin@noclab.local", "admin"),
        ]
        users = [
            User(
                email=e,
                password_hash=hash_password("training123"),
                role=r,
                is_active=True,
            )
            for e, r in roles
        ]
        users += [
            User(
                email=f"support{i:02d}@noclab.local",
                password_hash=hash_password("training123"),
                role="support",
                is_active=i % 11 != 0,
            )
            for i in range(1, 16)
        ]
        db.add_all(users)
        db.flush()
        warehouses = [
            Warehouse(
                code=f"PF-0{i}",
                name=f"ParcelFlow Hub {i}",
                city=f"Synthetic City {i}",
                state="Training",
                timezone="America/Chicago",
                configuration={"address_validation": True, "proof_required": True},
            )
            for i in range(1, 6)
        ]
        db.add_all(warehouses)
        db.flush()
        drivers = []
        for i in range(150):
            u = users[3] if i == 0 else None
            drivers.append(
                Driver(
                    user_id=u.id if u else None,
                    warehouse_id=(i % 5) + 1,
                    external_code=f"DRV{i + 1:04d}",
                    status=(
                        "suspended"
                        if i == 7
                        else ("inactive" if i % 31 == 0 else "active")
                    ),
                    vehicle_type=("van" if i % 3 else "car"),
                    last_seen_at=now - timedelta(minutes=rng.randint(1, 800)),
                )
            )
        db.add_all(drivers)
        db.flush()
        routes = []
        for i in range(600):
            wd = (i % 5) + 1
            start = now - timedelta(days=i % 14, hours=rng.randint(1, 10))
            status = (
                "delayed"
                if i % 29 == 0
                else rng.choice(["planned", "assigned", "in_progress", "completed"])
            )
            routes.append(
                Route(
                    warehouse_id=wd,
                    driver_id=None if i % 97 == 0 else (i % 150) + 1,
                    route_date=start.date(),
                    status=status,
                    scheduled_start=start,
                    actual_start=start + timedelta(minutes=rng.randint(0, 55)),
                    completed_at=(
                        start + timedelta(hours=5) if status == "completed" else None
                    ),
                )
            )
        db.add_all(routes)
        db.flush()
        deliveries = []
        states = [
            "pending",
            "assigned",
            "out_for_delivery",
            "delivered",
            "failed",
            "cancelled",
            "returned",
        ]
        for i in range(10000):
            created = now - timedelta(
                days=i % 14, hours=rng.randint(0, 23), minutes=rng.randint(0, 59)
            )
            status = states[i % len(states)]
            route = (i % 600) + 1
            wh = (i % 5) + 1
            driver = None if i % 113 == 0 else (i % 150) + 1
            deliveries.append(
                Delivery(
                    route_id=route,
                    warehouse_id=wh,
                    driver_id=driver,
                    tracking_number=f"PF{202600000 + i:09d}",
                    recipient_name=f"Test Recipient {i:05d}",
                    address=f"{100 + i % 900} Synthetic Avenue, Training City",
                    latitude=None if i % 101 == 0 else 35.0 + (i % 90) / 100,
                    longitude=None if i % 101 == 0 else -96.0 - (i % 90) / 100,
                    status=status,
                    priority="express" if i % 12 == 0 else "standard",
                    photo_required=i % 5 == 0,
                    signature_required=i % 7 == 0,
                    attempted_at=(
                        created + timedelta(hours=2)
                        if status not in ("pending", "assigned")
                        else None
                    ),
                    completed_at=(
                        created + timedelta(hours=1 if i % 257 == 0 else 5)
                        if status == "delivered"
                        else None
                    ),
                    failure_reason=(
                        "recipient_unavailable" if status == "failed" else None
                    ),
                    created_at=created,
                )
            )
        db.add_all(deliveries)
        db.flush()
        packages = []
        events = []
        for i, d in enumerate(deliveries):
            packages.append(
                Package(
                    delivery_id=d.id,
                    barcode=f"PKG{i:08d}",
                    weight_kg=round(0.1 + rng.random() * 12, 2),
                    fragile=i % 17 == 0,
                    scanned_at=(
                        None if i % 89 == 0 else d.created_at + timedelta(minutes=10)
                    ),
                )
            )
            if i < 5000:
                packages.append(
                    Package(
                        delivery_id=d.id,
                        barcode=f"PKGX{i:08d}",
                        weight_kg=round(0.1 + rng.random() * 12, 2),
                        fragile=False,
                        scanned_at=d.created_at + timedelta(minutes=15),
                    )
                )
            for j in range(4 + (i % 2)):
                key = f"evt-{i}-{j if not (i % 211 == 0 and j == 3) else 2}"
                events.append(
                    DeliveryEvent(
                        delivery_id=d.id,
                        event_type=[
                            "created",
                            "assigned",
                            "attempted",
                            "completed",
                            "failed",
                        ][j % 5],
                        event_idempotency_key=key,
                        payload={"synthetic": True},
                        source="seed",
                        created_at=d.created_at + timedelta(minutes=j * 20),
                    )
                )
        db.add_all(packages)
        db.add_all(events)
        db.commit()
        bootstrap_scenarios(db)
        db.execute(text("REFRESH MATERIALIZED VIEW analytics_delivery_daily"))
        db.commit()
        print(
            f"Seeded {len(warehouses)} warehouses, {len(drivers)} drivers, {len(routes)} routes, {len(deliveries)} deliveries, {len(packages)} packages, {len(events)} events."
        )
    finally:
        db.close()


if __name__ == "__main__":
    import sys

    main("--reset" in sys.argv)
