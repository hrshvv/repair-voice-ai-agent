from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import get_settings
from models.schemas import CallState, CustomerDetails
from prompts.templates import DETAIL_SYSTEM_PROMPT
from rag.faq_rag import answer_faq_question


def extract_customer_details(reply_text: str) -> CustomerDetails:
    """Parse Hindi, Hinglish, or English customer text into a CustomerDetails model."""
    settings = get_settings()
    model = ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.google_api_key,
    )
    structured_model = model.with_structured_output(CustomerDetails, method="json_schema")
    messages = [
        SystemMessage(content=DETAIL_SYSTEM_PROMPT),
        HumanMessage(content=reply_text),
    ]
    result = structured_model.invoke(messages)
    if not isinstance(result, CustomerDetails):
        raise ValueError("Model did not return a valid CustomerDetails object.")
    return result


def _maybe_ask_followup(
    state: CallState,
    details: CustomerDetails,
    reply_text: str,
    faq_answer: str | None,
    transcript: list[dict[str, str]],
) -> tuple[CustomerDetails, str | None]:
    """Ask one interactive follow-up if landmark/slot is missing or an FAQ was answered."""
    needs_info = not details.address_landmark or not details.preferred_slot
    skip = details.is_urgent_safety_issue or details.do_not_call or details.intent == "cancel"
    if not state.get("interactive") or skip or (not needs_info and not faq_answer):
        return details, faq_answer

    if faq_answer:
        print(f"\nAgent: {faq_answer}")
    prompt = "Please share any missing details (landmark / preferred slot) or ask a follow-up: "
    followup = input(f"Agent: {prompt}\nCustomer: ").strip()
    if not followup:
        return details, faq_answer

    transcript.append({"speaker": "agent", "text": prompt})
    transcript.append({"speaker": "customer", "text": followup})
    updated = extract_customer_details(f"{reply_text}\nFollow-up: {followup}")
    new_faq = answer_faq_question(updated.customer_question) if updated.customer_question else faq_answer
    if new_faq and new_faq != faq_answer:
        transcript.append({"speaker": "agent", "text": new_faq})
    return updated, new_faq


def run_detail_agent(state: CallState) -> dict[str, Any]:
    """Collect and structure customer details, and answer any FAQ question via RAG."""
    reply_text = state.get("customer_reply", "").strip()
    transcript = list(state.get("transcript", []))
    prompt_msg = "Please share the appliance problem, nearby landmark, and preferred time slot."
    transcript.append({"speaker": "agent", "text": prompt_msg})
    transcript.append({"speaker": "customer", "text": reply_text})

    if not reply_text:
        return {
            "transcript": transcript,
            "extracted_details": None,
            "needs_human": True,
            "decision_reason": "Customer provided an empty reply during detail collection.",
        }

    try:
        details = extract_customer_details(reply_text)
        faq_answer = answer_faq_question(details.customer_question) if details.customer_question else None
        if faq_answer:
            transcript.append({"speaker": "agent", "text": faq_answer})
        details, faq_answer = _maybe_ask_followup(state, details, reply_text, faq_answer, transcript)
    except Exception as exc:
        return {
            "transcript": transcript,
            "extracted_details": None,
            "needs_human": True,
            "decision_reason": f"Could not parse customer reply safely: {exc}",
        }

    return {
        "transcript": transcript,
        "extracted_details": details.model_dump(),
        "faq_answer": faq_answer,
    }


if __name__ == "__main__":
    samples = [
        "AC thanda nahi kar raha, near Shiv Mandir, 09:00-11:00 slot.",
        "Actually, I will not be home tomorrow.",
        "Come sometime after lunch, maybe.",
        "Washing machine se jalne ki badboo aa rahi hai.",
        "How much will the repair cost?",
    ]
    for text in samples:
        print(f"Input: {text}")
        print(extract_customer_details(text).model_dump_json(indent=2), "\n")
