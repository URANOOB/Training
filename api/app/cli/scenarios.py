import sys
from app.db import SessionLocal
from app.scenarios import SCENARIOS, random_ticket, set_active


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else "list"
    key = sys.argv[2] if len(sys.argv) > 2 else None
    db = SessionLocal()
    try:
        if command == "list" or command == "status":
            for x in db.query(
                __import__("app.models", fromlist=["Incident"]).Incident
            ).order_by(
                __import__("app.models", fromlist=["Incident"]).Incident.scenario_key
            ):
                print(
                    f"{x.scenario_key} — {x.title}: "
                    f"{'ACTIVE' if x.is_active else 'inactive'}"
                )
        elif command in ("activate", "deactivate") and key:
            print(
                f"{key}: {'ACTIVE' if set_active(db, key, command == 'activate').is_active else 'inactive'}"
            )
        elif command == "reset":
            for k in SCENARIOS:
                set_active(db, k, False)
            print("All scenarios reset.")
        elif command == "random":
            t = random_ticket(db)
            print(
                f"Ticket: {t['ticket']}\nPriority: {t['priority']}\nReported by: {t['reported_by']}\nDescription:\n{t['description']}"
            )
        else:
            raise SystemExit(
                "Usage: scenarios [list|status|random|reset|activate KEY|deactivate KEY]"
            )
    finally:
        db.close()


if __name__ == "__main__":
    main()
