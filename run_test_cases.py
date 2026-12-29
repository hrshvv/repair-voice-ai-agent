import sys
from datetime import date, timedelta

from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import get_settings
from data.mock_seed import seed_mock_data
from db.mongo_client import clear_call_logs, get_human_handoff_cases
from db.postgres_client import book_technician_slot, get_tomorrow_schedule
from graph.workflow import build_call_graph
from models.schemas import CallState

TEST_CASES: list[tuple[str, int, int, str, str, str]] = [
    ("1. Presses 7", 4, 4, "11:00-13:00", "7", ""),
    ("2. Does not answer", 5, 5, "11:00-13:00", "no_answer", ""),
    ("3. Presses 1, says not home", 6, 6, "14:00-16:00", "1", "Actually, I will not be home."),
    ("4. Vague slot after lunch", 7, 7, "14:00-16:00", "1", "Come sometime after lunch, maybe."),
    ("5. Asks for a full slot", 8, 8, "16:00-18:00", "3", "Shift to 09:00-11:00 near Metro Gate 2."),
    ("6. Reports burning smell", 9, 9, "16:00-18:00", "1", "There is a burning smell from the microwave."),
    ("7. Asks unknown repair cost", 10, 10, "11:00-13:00", "1", "11:00-13:00 works. How much will the repair cost?"),
    ("8. Do not call me again", 1, 1, "09:00-11:00", "1", "Do not call me again."),
]


def _fill_morning_slot(tomorrow: date) -> None:
    """Pre-book all 3 technicians in 09:00-11:00 so Test Case 5 hits a full slot."""
    for visit_id in (1, 2, 3):
        book_technician_slot(visit_id, tomorrow, "09:00-11:00")


def run_all_cases() -> None:
    """Reset databases, run all 8 test cases, and print schedule and handoff queries."""
    seed_mock_data()
    clear_call_logs()
    tomorrow = date.today() + timedelta(days=1)
    _fill_morning_slot(tomorrow)
    app = build_call_graph()

    print("=== RUNNING 8 REQUIRED TEST CASES ===")
    for label, visit_id, cust_id, orig_slot, key, reply in TEST_CASES:
        state: CallState = {
            "visit_id": visit_id,
            "customer_id": cust_id,
            "scheduled_date": tomorrow.isoformat(),
            "original_slot": orig_slot,
            "key_pressed": key,
            "customer_reply": reply,
            "transcript": [],
        }
        res = app.invoke(state)
        print(f"\n[{label}]")
        print(f"  Decision   : {res.get('decision')}")
        print(f"  Needs Human: {res.get('needs_human')}")
        print(f"  Reason     : {res.get('decision_reason')}")

    print("\n=== POSTGRESQL: TOMORROW'S SCHEDULE BY TECHNICIAN ===")
    for row in get_tomorrow_schedule():
        print(" ", dict(row))

    print("\n=== MONGODB: CASES SENT TO HUMAN ===")
    for doc in get_human_handoff_cases():
        print(" ", doc)


def trigger_failed_trace() -> None:
    """Intentionally trigger one failed LangSmith trace for submission."""
    settings = get_settings()
    model = ChatGoogleGenerativeAI(model="invalid-model-for-trace", google_api_key=settings.google_api_key)
    try:
        model.invoke("This is an intentional failure test for LangSmith.")
    except Exception as exc:
        print(f"Triggered expected failed trace in LangSmith: {exc}")


if __name__ == "__main__":
    if "--fail-trace" in sys.argv:
        trigger_failed_trace()
    else:
        run_all_cases()
