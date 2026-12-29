from typing import Any, Literal, Optional
from typing_extensions import TypedDict

from pydantic import BaseModel, Field


class CustomerDetails(BaseModel):
    """Structured extraction from a customer's Hindi or English reply."""

    intent: Literal["confirm", "cancel", "reschedule", "do_not_call", "unclear"] = Field(
        description="Customer's true intent from their text reply."
    )
    appliance_type: Optional[str] = Field(
        default=None,
        description="Appliance mentioned, e.g. AC, Washing Machine, Refrigerator, Microwave.",
    )
    problem_description: Optional[str] = Field(
        default=None,
        description="Short English summary of the appliance issue.",
    )
    is_urgent_safety_issue: bool = Field(
        default=False,
        description="True if burning smell, smoke, sparks, shock, or gas leak is mentioned.",
    )
    address_landmark: Optional[str] = Field(
        default=None,
        description="Address or nearby landmark mentioned by the customer.",
    )
    preferred_slot: Optional[Literal["09:00-11:00", "11:00-13:00", "14:00-16:00", "16:00-18:00"]] = Field(
        default=None,
        description="Exact normalized slot if clearly stated; otherwise null.",
    )
    is_slot_ambiguous: bool = Field(
        default=False,
        description="True if the time preference is vague, e.g. 'after lunch, maybe' or 'anytime'.",
    )
    customer_question: Optional[str] = Field(
        default=None,
        description="Any question the customer asked, e.g. about repair cost or warranty.",
    )
    do_not_call: bool = Field(
        default=False,
        description="True if the customer asks not to be called again.",
    )


class CallState(TypedDict, total=False):
    """Shared LangGraph state passed across all nodes for one customer call."""

    visit_id: int
    customer_id: int
    customer_name: str
    phone: str
    appliance: str
    scheduled_date: str
    original_slot: str
    key_pressed: str
    call_status: str
    customer_reply: str
    transcript: list[dict[str, str]]
    extracted_details: Optional[dict[str, Any]]
    faq_answer: Optional[str]
    needs_human: bool
    decision: str
    decision_reason: str
    assigned_technician_id: Optional[int]
    assigned_slot: Optional[str]
    interactive: bool

