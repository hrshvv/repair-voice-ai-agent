from datetime import date, timedelta

from graph.workflow import build_call_graph
from models.schemas import CallState


def start_cli() -> None:
    """Run a single interactive simulated call through the LangGraph workflow."""
    print("Menu: Press 1 to confirm, 2 to cancel, 3 to reschedule (or 7 / no_answer).")
    key = input("Customer key press: ").strip() or "no_answer"
    reply = input("Customer free-text reply (Hindi/English): ").strip() if key in ("1", "3") else ""

    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    initial_state: CallState = {
        "visit_id": 1,
        "customer_id": 1,
        "customer_name": "Aarav Mehta",
        "phone": "+91-9810000001",
        "appliance": "AC",
        "scheduled_date": tomorrow,
        "original_slot": "09:00-11:00",
        "key_pressed": key,
        "customer_reply": reply,
        "transcript": [],
    }

    app = build_call_graph()
    result = app.invoke(initial_state)
    print("\nDecision:", result.get("decision"))
    print("Needs human:", result.get("needs_human"))
    print("Reason:", result.get("decision_reason"))


if __name__ == "__main__":
    start_cli()
