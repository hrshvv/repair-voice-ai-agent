from datetime import date, timedelta

from db.mongo_client import get_human_handoff_cases
from db.postgres_client import get_pg_connection, get_tomorrow_schedule, init_schema

TECHNICIANS = [
    ("Rajesh Kumar", "AC & Refrigerator"),
    ("Suresh Verma", "Washing Machine & Microwave"),
    ("Amit Sharma", "All Appliances"),
]

CUSTOMERS_AND_VISITS = [
    ("Aarav Mehta", "+91-9810000001", "AC", "09:00-11:00"),
    ("Priya Nair", "+91-9810000002", "Washing Machine", "09:00-11:00"),
    ("Rohan Das", "+91-9810000003", "Refrigerator", "09:00-11:00"),
    ("Neha Gupta", "+91-9810000004", "Microwave", "11:00-13:00"),
    ("Vikram Singh", "+91-9810000005", "AC", "11:00-13:00"),
    ("Ananya Joshi", "+91-9810000006", "Washing Machine", "14:00-16:00"),
    ("Kabir Malhotra", "+91-9810000007", "Refrigerator", "14:00-16:00"),
    ("Meera Iyer", "+91-9810000008", "AC", "16:00-18:00"),
    ("Siddharth Rao", "+91-9810000009", "Microwave", "16:00-18:00"),
    ("Pooja Kulkarni", "+91-9810000010", "Washing Machine", "11:00-13:00"),
]

WAITLIST = [
    ("Karan Patel", "+91-9810000011", "AC", "09:00-11:00", 1),
    ("Divya Sharma", "+91-9810000012", "Refrigerator", "11:00-13:00", 2),
    ("Arjun Reddy", "+91-9810000013", "Washing Machine", "14:00-16:00", 3),
    ("Sneha Kapoor", "+91-9810000014", "Microwave", "16:00-18:00", 4),
]


def seed_mock_data() -> None:
    """Reset tables and insert 3 technicians, 10 visits for tomorrow, and 4 waitlist entries."""
    init_schema()
    tomorrow = date.today() + timedelta(days=1)

    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "TRUNCATE final_schedule, call_responses, waiting_list, visits, "
                "technicians, customers RESTART IDENTITY CASCADE"
            )
            for name, specialty in TECHNICIANS:
                cur.execute(
                    "INSERT INTO technicians (name, specialty) VALUES (%s, %s)",
                    (name, specialty),
                )
            for name, phone, appliance, slot in CUSTOMERS_AND_VISITS:
                cur.execute(
                    "INSERT INTO customers (name, phone) VALUES (%s, %s) RETURNING customer_id",
                    (name, phone),
                )
                cust_id = cur.fetchone()[0]
                cur.execute(
                    "INSERT INTO visits (customer_id, appliance, scheduled_date, original_slot) "
                    "VALUES (%s, %s, %s, %s)",
                    (cust_id, appliance, tomorrow, slot),
                )
            for name, phone, appliance, slot, priority in WAITLIST:
                cur.execute(
                    "INSERT INTO customers (name, phone) VALUES (%s, %s) RETURNING customer_id",
                    (name, phone),
                )
                cust_id = cur.fetchone()[0]
                cur.execute(
                    "INSERT INTO waiting_list (customer_id, appliance, preferred_slot, priority_order) "
                    "VALUES (%s, %s, %s, %s)",
                    (cust_id, appliance, slot, priority),
                )


if __name__ == "__main__":
    try:
        seed_mock_data()
        print("PostgreSQL seeded: 3 technicians, 10 visits, 4 waiting-list customers.")
        print("Tomorrow schedule rows:", len(get_tomorrow_schedule()))
        print("MongoDB human handoffs:", len(get_human_handoff_cases()))
    except Exception as exc:
        print(f"Database check failed: {exc}")
        raise SystemExit(1)
