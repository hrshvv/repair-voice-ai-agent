from typing import Any

from db.postgres_client import save_call_response
from models.schemas import CallState

MENU_PROMPT = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."

KEY_RESPONSES: dict[str, tuple[str, str]] = {
    "1": ("confirmed", "Thank you for confirming tomorrow's visit."),
    "2": ("cancelled", "Your visit has been cancelled."),
    "3": ("rescheduled", "Sure, let us find a new time slot for you."),
    "no_answer": ("no_answer", "No answer from customer."),
}


def run_calling_agent(state: CallState) -> dict[str, Any]:
    """Process the customer's menu key press and save it to PostgreSQL."""
    key = state.get("key_pressed", "").strip() or "no_answer"
    call_status, reply = KEY_RESPONSES.get(
        key,
        ("invalid_key", f"Invalid key '{key}'. A human agent will follow up."),
    )

    transcript = list(state.get("transcript", []))
    transcript.append({"speaker": "agent", "text": MENU_PROMPT})
    transcript.append({"speaker": "customer", "text": key})
    transcript.append({"speaker": "agent", "text": reply})

    save_call_response(state["visit_id"], key, call_status)
    return {
        "key_pressed": key,
        "call_status": call_status,
        "transcript": transcript,
    }
