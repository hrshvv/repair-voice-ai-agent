# LangGraph Agent Flow Diagram

```mermaid
flowchart TD
    START([START]) --> CALL[calling_node\nMenu: 1 Confirm, 2 Cancel, 3 Reschedule\nSaves response to PostgreSQL]
    CALL -->|key is 1 or 3| DETAIL[detail_node\nExtracts Hindi/English JSON\nRuns RAG on FAQ/Price List]
    CALL -->|key is 2, invalid, or no_answer| DECIDE[decision_node\nPython rules: safety, waitlist,\nslot booking, MongoDB logging]
    DETAIL --> DECIDE
    DECIDE -->|needs_human = False| END_OK([END])
    DECIDE -->|needs_human = True| HANDOFF[human_handoff_node\nCreates operator ticket]
    HANDOFF --> END_OK
```

## Conditional Routing Rules
1. **After `calling_node`**: Only keys `1` (confirm) and `3` (reschedule) proceed to `detail_node`. Key `2`, invalid keys (like `7`), and `no_answer` skip directly to `decision_node`.
2. **After `decision_node`**: Any urgent safety hazard (e.g., burning smell), opt-out (`do_not_call`), unknown FAQ answer, ambiguous slot, full slot, or invalid/no-answer call sets `needs_human = True` and routes to `human_handoff_node`.
