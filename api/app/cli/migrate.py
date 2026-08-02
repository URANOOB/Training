from sqlalchemy import text
from app.db import Base, engine
from app import models  # noqa: F401

VIEWS = """
CREATE OR REPLACE VIEW delivery_operational_summary AS SELECT warehouse_id,status,count(*) deliveries FROM deliveries GROUP BY warehouse_id,status;
CREATE OR REPLACE VIEW warehouse_daily_performance AS SELECT warehouse_id,created_at::date AS report_date,count(*) deliveries,count(*) FILTER (WHERE status='delivered') delivered,count(*) FILTER (WHERE status='failed') failed FROM deliveries GROUP BY warehouse_id,created_at::date;
CREATE OR REPLACE VIEW driver_daily_performance AS SELECT driver_id,created_at::date AS report_date,count(*) deliveries,count(*) FILTER (WHERE status='delivered') delivered FROM deliveries WHERE driver_id IS NOT NULL GROUP BY driver_id,created_at::date;
CREATE OR REPLACE VIEW delivery_failure_summary AS SELECT warehouse_id,failure_reason,count(*) failures FROM deliveries WHERE status='failed' GROUP BY warehouse_id,failure_reason;
CREATE OR REPLACE VIEW route_delay_summary AS SELECT warehouse_id,route_date,count(*) delayed_routes FROM routes WHERE status='delayed' GROUP BY warehouse_id,route_date;
CREATE OR REPLACE VIEW duplicate_event_candidates AS SELECT event_idempotency_key,count(*) occurrences FROM delivery_events GROUP BY event_idempotency_key HAVING count(*)>1;
CREATE OR REPLACE VIEW data_quality_issues AS SELECT 'missing_gps' issue,count(*) records FROM deliveries WHERE latitude IS NULL OR longitude IS NULL UNION ALL SELECT 'unscanned_packages',count(*) FROM packages WHERE scanned_at IS NULL UNION ALL SELECT 'routes_without_driver',count(*) FROM routes WHERE driver_id IS NULL;
DROP MATERIALIZED VIEW IF EXISTS analytics_delivery_daily;
CREATE MATERIALIZED VIEW analytics_delivery_daily AS SELECT created_at::date AS report_date,warehouse_id,status,count(*) deliveries FROM deliveries GROUP BY created_at::date,warehouse_id,status;
GRANT USAGE ON SCHEMA public TO noc_reader; GRANT SELECT ON ALL TABLES IN SCHEMA public TO noc_reader; GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO noc_reader;
"""


def main():
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        for statement in VIEWS.split(";"):
            if statement.strip():
                conn.execute(text(statement))
    print("Schema, views, indexes, and read-only grants are ready.")


if __name__ == "__main__":
    main()
