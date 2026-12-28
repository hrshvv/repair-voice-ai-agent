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
    except Exception as exc:
        return {
            "transcript": transcript,
            "extracted_details": None,
            "needs_human": True,
            "decision_reason": f"Could not parse customer reply safely: {exc}",
        }

    faq_answer = answer_faq_question(details.customer_question) if details.customer_question else None
    if faq_answer:
        transcript.append({"speaker": "agent", "text": faq_answer})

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
