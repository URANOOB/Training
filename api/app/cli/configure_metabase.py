"""Idempotent local Metabase bootstrap for the NOC training lab."""

import json
import os
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen


BASE = "http://metabase:3000/api"
COLLECTION_NAME = "NOC Operations Lab"
DATABASE_NAME = "ParcelFlow Operational Data"


def call(
    path: str, method: str = "GET", body: dict | None = None, token: str | None = None
) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["X-Metabase-Session"] = token
    request = Request(
        BASE + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers=headers,
        method=method,
    )
    return json.loads(urlopen(request, timeout=15).read() or b"{}")


def records(value: dict | list[dict]) -> list[dict]:
    if isinstance(value, list):
        return value
    return value.get("data", [])


def native_card(
    name: str, query: str, database_id: int, collection_id: int, token: str
) -> int:
    existing = records(call("/card?f=all", token=token))
    for card in existing:
        if card.get("name") == name and card.get("collection_id") == collection_id:
            return int(card["id"])
    payload = {
        "name": name,
        "collection_id": collection_id,
        "display": "scalar",
        "visualization_settings": {},
        "dataset_query": {
            "database": database_id,
            "type": "native",
            "native": {"query": query, "template-tags": {}},
            "parameters": [],
        },
    }
    return int(call("/card", "POST", payload, token)["id"])


def dashboard(name: str, collection_id: int, card_ids: list[int], token: str) -> None:
    dashboards = records(call("/dashboard", token=token))
    for item in dashboards:
        if item.get("name") == name and item.get("collection_id") == collection_id:
            dashboard_id = int(item["id"])
            break
    else:
        created = call(
            "/dashboard", "POST", {"name": name, "collection_id": collection_id}, token
        )
        dashboard_id = int(created["id"])
    cards = [
        {
            "id": -(index + 1),
            "card_id": card_id,
            "col": index % 3 * 8,
            "row": index // 3 * 6,
            "size_x": 8,
            "size_y": 6,
            "parameter_mappings": [],
            "visualization_settings": {},
        }
        for index, card_id in enumerate(card_ids)
    ]
    call(f"/dashboard/{dashboard_id}/cards", "PUT", {"cards": cards}, token)


def main() -> None:
    for _ in range(45):
        try:
            properties = call("/session/properties")
            break
        except Exception:
            time.sleep(2)
    else:
        raise SystemExit("Metabase did not become ready")

    if properties.get("setup-token"):
        try:
            call(
                "/setup",
                "POST",
                {
                    "token": properties["setup-token"],
                    "user": {
                        "first_name": "NOC",
                        "last_name": "Admin",
                        "email": os.getenv(
                            "METABASE_ADMIN_EMAIL", "admin@noclab.local"
                        ),
                        "password": os.getenv(
                            "METABASE_ADMIN_PASSWORD", "noclabadmin123"
                        ),
                    },
                    "prefs": {"site_name": "NOC Operations Lab"},
                    "database": {
                        "engine": "postgres",
                        "name": DATABASE_NAME,
                        "details": {
                            "host": "postgres",
                            "port": 5432,
                            "dbname": os.getenv("POSTGRES_DB", "noclab"),
                            "user": os.getenv("POSTGRES_USER", "noc_app"),
                            "password": os.getenv(
                                "POSTGRES_PASSWORD", "noc_app_password"
                            ),
                            "ssl": False,
                        },
                    },
                },
            )
        except HTTPError as exc:
            if exc.code != 403:
                raise

    token = call(
        "/session",
        "POST",
        {
            "username": os.getenv("METABASE_ADMIN_EMAIL", "admin@noclab.local"),
            "password": os.getenv("METABASE_ADMIN_PASSWORD", "noclabadmin123"),
        },
    )["id"]
    collection = next(
        (
            item
            for item in records(call("/collection", token=token))
            if item["name"] == COLLECTION_NAME
        ),
        None,
    )
    if not collection:
        collection = call(
            "/collection", "POST", {"name": COLLECTION_NAME, "color": "#509EE3"}, token
        )
    database = next(
        (
            item
            for item in records(call("/database", token=token))
            if item["name"] == DATABASE_NAME
        ),
        None,
    )
    if not database:
        database = call(
            "/database",
            "POST",
            {
                "name": DATABASE_NAME,
                "engine": "postgres",
                "details": {
                    "host": "postgres",
                    "port": 5432,
                    "dbname": os.getenv("POSTGRES_DB", "noclab"),
                    "user": os.getenv("POSTGRES_USER", "noc_app"),
                    "password": os.getenv("POSTGRES_PASSWORD", "noc_app_password"),
                    "ssl": False,
                },
                "is_full_sync": True,
                "is_on_demand": False,
                "auto_run_queries": True,
            },
            token,
        )

    operations = [
        ("Total deliveries", "SELECT count(*) AS total_deliveries FROM deliveries"),
        (
            "Delivered",
            "SELECT count(*) AS delivered FROM deliveries WHERE status='delivered'",
        ),
        ("Failed", "SELECT count(*) AS failed FROM deliveries WHERE status='failed'"),
        (
            "Pending",
            "SELECT count(*) AS pending FROM deliveries WHERE status='pending'",
        ),
        (
            "Deliveries by warehouse",
            "SELECT w.code,count(*) AS deliveries FROM deliveries d JOIN warehouses w ON w.id=d.warehouse_id GROUP BY w.code ORDER BY deliveries DESC",
        ),
        (
            "Deliveries by status",
            "SELECT status,count(*) AS deliveries FROM deliveries GROUP BY status ORDER BY deliveries DESC",
        ),
        (
            "Delivery trend by day",
            "SELECT created_at::date AS report_date,count(*) AS deliveries FROM deliveries GROUP BY report_date ORDER BY report_date",
        ),
        (
            "Top failure reasons",
            "SELECT failure_reason,count(*) AS failures FROM deliveries WHERE status='failed' GROUP BY failure_reason ORDER BY failures DESC",
        ),
        (
            "Delayed routes",
            "SELECT route_date,count(*) AS delayed_routes FROM routes WHERE status='delayed' GROUP BY route_date ORDER BY route_date",
        ),
    ]
    quality = [
        (
            "Deliveries without driver",
            "SELECT count(*) AS deliveries_without_driver FROM deliveries WHERE driver_id IS NULL",
        ),
        (
            "Deliveries without GPS",
            "SELECT count(*) AS deliveries_without_gps FROM deliveries WHERE latitude IS NULL OR longitude IS NULL",
        ),
        (
            "Duplicate events",
            "SELECT event_idempotency_key,count(*) AS occurrences FROM delivery_events GROUP BY event_idempotency_key HAVING count(*)>1",
        ),
        (
            "Invalid timestamps",
            "SELECT count(*) AS invalid_timestamps FROM deliveries WHERE completed_at < attempted_at",
        ),
        (
            "Packages without scans",
            "SELECT count(*) AS packages_without_scans FROM packages WHERE scanned_at IS NULL",
        ),
        (
            "Routes without driver",
            "SELECT count(*) AS routes_without_driver FROM routes WHERE driver_id IS NULL",
        ),
        (
            "Analytics freshness",
            "SELECT (SELECT count(*) FROM deliveries) AS operational_total,(SELECT coalesce(sum(deliveries),0) FROM analytics_delivery_daily) AS analytics_total",
        ),
    ]
    operation_cards = [
        native_card(name, query, database["id"], collection["id"], token)
        for name, query in operations
    ]
    quality_cards = [
        native_card(name, query, database["id"], collection["id"], token)
        for name, query in quality
    ]
    dashboard("Delivery Operations", collection["id"], operation_cards, token)
    dashboard("Data Quality", collection["id"], quality_cards, token)
    print("Metabase database, collection, questions, and dashboards are configured.")


if __name__ == "__main__":
    main()
