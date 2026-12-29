# Integration Design: Voice AI Agent + Existing Booking Platform

## 1. High-Level Architecture
The Voice AI Agent runs as a standalone microservice beside the existing Booking Platform. The Booking Platform remains the **source of truth** for customers, technicians, and bookings, while the Voice AI service handles outbound confirmation calls, Hindi/English detail extraction, and schedule recommendations.

```text
[Existing Booking Platform] ──(1. Trigger Calls API)──▶ [Voice AI Service (LangGraph)]
         ▲                                                         │
         │                                           (2. Outbound Call / ASR / TTS)
         │                                                         ▼
         └───(4. Schedule & Handoff Webhook)──── [Telephony Provider (Twilio/Exotel)]
```

## 2. REST APIs (Booking Platform ↔ Voice AI)
- **`POST /api/v1/campaigns/confirm-tomorrow`** (Booking Platform → Voice AI): Sends tomorrow's pending `visit_id` list, customer phone numbers (excluding `do_not_call = true`), and available technician slots.
- **`GET /api/v1/slots/availability?date=YYYY-MM-DD`** (Voice AI → Booking Platform): Checks real-time slot capacity before confirming a reschedule.
- **`POST /api/v1/visits/{visit_id}/confirm-or-reschedule`** (Voice AI → Booking Platform): Books the assigned `technician_id` and `time_slot` using an `Idempotency-Key` header so retries never duplicate a booking.
- **`POST /api/v1/handoffs`** (Voice AI → CRM / Support Queue): Creates a human-agent ticket with the transcript, extracted JSON, and one-line `decision_reason`.

## 3. Webhooks (Event-Driven Callbacks)
- **Telephony Status Webhook (`POST /webhooks/telephony/status`)**: Twilio/Exotel sends `ringing`, `completed`, `no-answer`, or `failed` events plus DTMF key presses (`1`, `2`, `3`) and speech transcripts to the Voice AI service.
- **Schedule Update Webhook (`POST /webhooks/voice-agent/decision`)**: Voice AI notifies the Booking Platform whenever a visit is confirmed, cancelled (triggering waiting-list promotion), or marked `do_not_call`. All webhook payloads are signed with HMAC-SHA256.

## 4. Database Tables & Ownership
- **PostgreSQL (Transactional State)**: `customers` (includes `do_not_call` flag), `technicians`, `visits`, `waiting_list`, `call_responses`, and `final_schedule` with `UNIQUE (technician_id, scheduled_date, time_slot)` to prevent double-booking at the database level.
- **MongoDB (Audit & AI Logs)**: `call_logs` storing variable-length transcripts, extracted JSON, FAQ hits/misses, and decision reasons for debugging and model improvement.

## 5. Failure Handling & Reliability
- **Telephony / Network Failures**: Retry `no-answer` or transient `5xx` errors up to 2 times with exponential backoff (e.g., 15 min, 45 min), then route to `human_handoff`.
- **AI / RAG Failures**: If Gemini times out, returns invalid JSON, or cannot find an FAQ answer, fail safe by setting `needs_human = True`—never guess prices or drop a customer.
- **Idempotency & Dead-Letter Queue (DLQ)**: Every webhook and booking write carries a unique `visit_id + call_attempt_id` key. Events that fail after max retries land in a DLQ for manual replay.
- **Concurrency Guard**: PostgreSQL's `UNIQUE` constraint + row-level transactions ensure two simultaneous calls cannot book the same technician slot.
