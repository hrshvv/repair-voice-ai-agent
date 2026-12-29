# Voice AI Agent for Home Appliance Repair

A beginner-friendly, modular **LangGraph + LangChain + RAG** voice-agent simulation for confirming tomorrow's home appliance repair visits, collecting Hindi/English details into structured JSON, preventing technician double-booking in **PostgreSQL**, and logging transcripts/decisions in **MongoDB**.

## Architecture & Design
- **AI only where needed**: Gemini (`langchain-google-genai`) is used strictly for understanding Hindi/Hinglish/English free text and answering FAQs via RAG.
- **Deterministic Python rules**: Menu keys (`1`, `2`, `3`), conditional routing, waiting-list promotion, and technician slot booking use plain Python rules.
- **Flow Diagram**: See [docs/flow_diagram.md](docs/flow_diagram.md).
- **Integration Design (No Code)**: See [docs/integration_design.md](docs/integration_design.md).

## Why Two Databases?
| Database | What It Stores | Why It Belongs Here |
|---|---|---|
| **PostgreSQL** | `customers`, `technicians`, `visits`, `waiting_list`, `call_responses`, `final_schedule` | Enforces strict relationships and `UNIQUE (technician_id, scheduled_date, time_slot)` so a technician slot can **never** be booked twice. |
| **MongoDB** | `call_logs` (transcripts, extracted JSON, `needs_human`, `decision_reason`) | Stores flexible, variable-length call transcripts and evolving JSON logs cleanly. |

### Demo Queries
**PostgreSQL — Tomorrow's schedule by technician:**
```sql
SELECT t.name AS technician, fs.time_slot, c.name AS customer, v.appliance, fs.source
FROM final_schedule fs
JOIN technicians t ON fs.technician_id = t.technician_id
JOIN visits v ON fs.visit_id = v.visit_id
JOIN customers c ON v.customer_id = c.customer_id
WHERE fs.scheduled_date = CURRENT_DATE + INTERVAL '1 day'
ORDER BY t.name, fs.time_slot;
```

**MongoDB — Cases sent to a human:**
```javascript
db.call_logs.find(
  { needs_human: true },
  { visit_id: 1, customer_id: 1, decision_reason: 1, timestamp: 1, _id: 0 }
)
```

## Setup Steps (Windows)
1. Create and activate a virtual environment:
   ```cmd
   python -m venv .venv
   .venv\Scripts\activate.bat
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill in `GOOGLE_API_KEY`, `LANGCHAIN_API_KEY`, `POSTGRES_URL`, and `MONGO_URL`:
   ```cmd
   copy .env.example .env
   ```
3. Verify Gemini + LangSmith:
   ```cmd
   python check_setup.py
   ```
4. Seed mock data (10 visits, 3 technicians, 4 waiting-list customers):
   ```cmd
   python -m data.mock_seed
   ```

## Running the Project
- **Interactive single call:**
  ```cmd
  python main.py
  ```
- **Run all 8 required test cases + DB queries:**
  ```cmd
  python run_test_cases.py
  ```
- **Generate 1 failed LangSmith trace:**
  ```cmd
  python run_test_cases.py --fail-trace
  ```

## Fine-Tuning Samples
10 Hindi/Hinglish/English → `CustomerDetails` JSON examples are in [data/finetune_samples.jsonl](data/finetune_samples.jsonl).
