from datetime import date, datetime, timezone
from typing import Any

from db.mongo_client import save_call_log
from db.postgres_client import (
    book_technician_slot,
    mark_do_not_call,
    mark_visit_status,
    promote_waitlist_customer,
)
from models.schemas import CallState


def _handle_cancellation(state: CallState, scheduled_date: date, slot: str) -> dict[str, Any]:
    """Cancel the visit and promote the next waiting-list customer into the freed slot."""
    mark_visit_status(state["visit_id"], "cancelled")
    promoted = promote_waitlist_customer(scheduled_date, slot)
    if promoted:
        reason = (
            f"Visit cancelled; promoted waitlist customer {promoted['customer_name']} "
            f"to slot {slot} with technician #{promoted['technician_id']}."
        )
    else:
        reason = f"Visit cancelled for slot {slot}; no waiting-list customers available."
    return {
        "decision": "cancelled_and_waitlist_filled" if promoted else "cancelled",
        "needs_human": False,
        "decision_reason": reason,
    }


def _handle_booking(state: CallState, scheduled_date: date, slot: str) -> dict[str, Any]:
    """Attempt to assign a technician for the requested slot without double-booking."""
    tech_id = book_technician_slot(state["visit_id"], scheduled_date, slot)
    if tech_id is None:
        return {
            "decision": "human_handoff",
            "needs_human": True,
            "decision_reason": f"Requested slot {slot} is full across all 3 technicians.",
        }
    mark_visit_status(state["visit_id"], "scheduled")
    return {
        "decision": "scheduled",
        "needs_human": False,
        "assigned_technician_id": tech_id,
        "assigned_slot": slot,
        "decision_reason": f"Confirmed visit booked with technician #{tech_id} for {slot}.",
    }


def _evaluate_rules(state: CallState) -> dict[str, Any]:
    """Apply deterministic scheduling and safety rules to choose the next action."""
    call_status = state.get("call_status", "")
    details = state.get("extracted_details") or {}
    scheduled_date = date.fromisoformat(state["scheduled_date"])
    original_slot = state["original_slot"]

    if call_status in ("invalid_key", "no_answer"):
        return {
            "decision": "retry_later" if call_status == "no_answer" else "human_handoff",
            "needs_human": True,
            "decision_reason": f"Call ended with status '{call_status}'; needs human follow-up.",
        }
    if state.get("needs_human"):
        return {
            "decision": "human_handoff",
            "needs_human": True,
            "decision_reason": state.get("decision_reason", "Detail agent flagged for human review."),
        }
    if details.get("do_not_call") or details.get("intent") == "do_not_call":
        mark_do_not_call(state["customer_id"])
        mark_visit_status(state["visit_id"], "cancelled")
        return {
            "decision": "do_not_call",
            "needs_human": True,
            "decision_reason": "Customer requested Do Not Call; opted out and flagged for confirmation.",
        }
    if details.get("is_urgent_safety_issue"):
        return {
            "decision": "human_handoff",
            "needs_human": True,
            "decision_reason": "Urgent safety hazard reported (e.g. burning smell); escalated immediately.",
        }
    if call_status == "cancelled" or details.get("intent") == "cancel":
        return _handle_cancellation(state, scheduled_date, original_slot)
    if details.get("customer_question") and not state.get("faq_answer"):
        return {
            "decision": "human_handoff",
            "needs_human": True,
            "decision_reason": "Customer asked a question not covered in FAQ/price list.",
        }
    if details.get("is_slot_ambiguous"):
        return {
            "decision": "human_handoff",
            "needs_human": True,
            "decision_reason": "Preferred time slot is ambiguous; needs human confirmation.",
        }

    chosen_slot = details.get("preferred_slot") or original_slot
    return _handle_booking(state, scheduled_date, chosen_slot)


def run_decision_agent(state: CallState) -> dict[str, Any]:
    """Run scheduling rules and log the transcript, JSON, and decision to MongoDB."""
    try:
        outcome = _evaluate_rules(state)
    except Exception as exc:
        outcome = {
            "decision": "human_handoff",
            "needs_human": True,
            "decision_reason": f"Decision error (escalated safely): {exc}",
        }

    log_doc = {
        "visit_id": state["visit_id"],
        "customer_id": state["customer_id"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "transcript": state.get("transcript", []),
        "extracted_json": state.get("extracted_details"),
        "decision": outcome["decision"],
        "needs_human": outcome["needs_human"],
        "decision_reason": outcome["decision_reason"],
    }
    save_call_log(log_doc)
    return outcome


def run_human_handoff(state: CallState) -> dict[str, Any]:
    """Format a human-operator handoff summary when escalation is required."""
    msg = f"[HUMAN HANDOFF] Visit #{state['visit_id']}: {state.get('decision_reason', '')}"
    transcript = list(state.get("transcript", []))
    transcript.append({"speaker": "system", "text": msg})
    return {"transcript": transcript}
