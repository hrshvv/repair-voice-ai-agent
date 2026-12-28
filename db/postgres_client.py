from datetime import date, timedelta
from pathlib import Path
from typing import Any

import psycopg2
from psycopg2.extras import RealDictCursor

from config.settings import get_settings

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_pg_connection():
    """Open and return a PostgreSQL connection using configured settings."""
    url = get_settings().postgres_url
    if not url:
        raise ValueError("Missing POSTGRES_URL in .env file.")
    return psycopg2.connect(url)


def init_schema() -> None:
    """Create database tables from schema.sql if they do not exist."""
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)


def save_call_response(visit_id: int, key_pressed: str, call_status: str) -> None:
    """Record a customer's menu key press or no-answer status."""
    sql = (
        "INSERT INTO call_responses (visit_id, key_pressed, call_status) "
        "VALUES (%s, %s, %s)"
    )
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (visit_id, key_pressed, call_status))


def mark_visit_status(visit_id: int, status: str) -> None:
    """Update the status column of a visit."""
    sql = "UPDATE visits SET status = %s WHERE visit_id = %s"
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (status, visit_id))


def mark_do_not_call(customer_id: int) -> None:
    """Flag a customer so they are never called again."""
    sql = "UPDATE customers SET do_not_call = TRUE WHERE customer_id = %s"
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (customer_id,))


def book_technician_slot(
    visit_id: int,
    scheduled_date: date,
    time_slot: str,
    source: str = "original",
) -> int | None:
    """Assign an available technician to the slot, returning technician_id or None if full."""
    find_sql = (
        "SELECT technician_id FROM technicians "
        "WHERE technician_id NOT IN ("
        "  SELECT technician_id FROM final_schedule "
        "  WHERE scheduled_date = %s AND time_slot = %s"
        ") ORDER BY technician_id LIMIT 1"
    )
    insert_sql = (
        "INSERT INTO final_schedule (visit_id, technician_id, scheduled_date, time_slot, source) "
        "VALUES (%s, %s, %s, %s, %s)"
    )
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(find_sql, (scheduled_date, time_slot))
            row = cur.fetchone()
            if not row:
                return None
            tech_id = int(row[0])
            try:
                cur.execute(insert_sql, (visit_id, tech_id, scheduled_date, time_slot, source))
                return tech_id
            except psycopg2.errors.UniqueViolation:
                conn.rollback()
                return None


def promote_waitlist_customer(scheduled_date: date, time_slot: str) -> dict[str, Any] | None:
    """Promote the highest-priority waiting customer into a freed slot."""
    pick_sql = (
        "SELECT w.waitlist_id, w.customer_id, c.name, w.appliance "
        "FROM waiting_list w JOIN customers c ON w.customer_id = c.customer_id "
        "WHERE w.status = 'waiting' ORDER BY w.priority_order LIMIT 1"
    )
    with get_pg_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(pick_sql)
            waiter = cur.fetchone()
            if not waiter:
                return None
            cur.execute(
                "INSERT INTO visits (customer_id, appliance, scheduled_date, original_slot, status) "
                "VALUES (%s, %s, %s, %s, 'confirmed_waitlist') RETURNING visit_id",
                (waiter["customer_id"], waiter["appliance"], scheduled_date, time_slot),
            )
            new_visit_id = int(cur.fetchone()["visit_id"])
            cur.execute(
                "UPDATE waiting_list SET status = 'scheduled' WHERE waitlist_id = %s",
                (waiter["waitlist_id"],),
            )
    tech_id = book_technician_slot(new_visit_id, scheduled_date, time_slot, source="waitlist")
    if tech_id is None:
        return None
    return {"customer_name": waiter["name"], "visit_id": new_visit_id, "technician_id": tech_id}


def get_tomorrow_schedule() -> list[dict[str, Any]]:
    """Return tomorrow's confirmed schedule ordered by technician and time slot."""
    tomorrow = date.today() + timedelta(days=1)
    sql = (
        "SELECT t.name AS technician, fs.time_slot, c.name AS customer, v.appliance, fs.source "
        "FROM final_schedule fs "
        "JOIN technicians t ON fs.technician_id = t.technician_id "
        "JOIN visits v ON fs.visit_id = v.visit_id "
        "JOIN customers c ON v.customer_id = c.customer_id "
        "WHERE fs.scheduled_date = %s "
        "ORDER BY t.name, fs.time_slot"
    )
    with get_pg_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, (tomorrow,))
            return [dict(row) for row in cur.fetchall()]
