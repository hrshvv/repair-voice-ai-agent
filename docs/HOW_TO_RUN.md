# How to Start & Run the Project (Windows)

Follow these steps in order to set up and run the Voice AI Agent on Windows.

## 1. Prerequisites
- **Python 3.11+** installed and added to `PATH`
- **Google AI Studio API key** (`GOOGLE_API_KEY`) from [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
- **LangSmith API key** (`LANGCHAIN_API_KEY`) from [smith.langchain.com](https://smith.langchain.com)
- **PostgreSQL** connection string (`POSTGRES_URL`, e.g. Neon free tier or local Postgres)
- **MongoDB** connection string (`MONGO_URL`, e.g. MongoDB Atlas free tier or local MongoDB)

## 2. First-Time Setup
Open **Command Prompt (`cmd.exe`)** in the project folder and run:

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
copy .env.example .env
```

*(If you are using **PowerShell** instead of Command Prompt, use `.venv\Scripts\Activate.ps1` and `Copy-Item .env.example .env`.)*

Open `.env` in your editor and fill in your real keys and database URLs:
- `GOOGLE_API_KEY=...`
- `LANGCHAIN_API_KEY=...`
- `LANGCHAIN_ENDPOINT=https://aws.api.smith.langchain.com` *(only if your LangSmith URL is `aws.smith.langchain.com`; use `https://eu.api.smith.langchain.com` for EU, or omit for default US)*
- `POSTGRES_URL=...`
- `MONGO_URL=...`

## 3. Verify Connections & Seed Mock Data
1. Check Gemini + LangSmith:
   ```cmd
   python check_setup.py
   ```
   Expected: `Model reply: ... Connection successful!`

2. Create database tables and load 10 visits, 3 technicians, and 4 waiting-list customers:
   ```cmd
   python -m data.mock_seed
   ```
   Expected: `PostgreSQL seeded: 3 technicians, 10 visits, 4 waiting-list customers.`

## 4. Run the Project
- **Interactive single call (text simulation):**
  ```cmd
  python main.py
  ```
  Enter a menu key (`1`, `2`, `3`, `7`, or `no_answer`) and a Hindi/English reply when prompted. If your landmark or time slot is missing (or an FAQ was answered), it will prompt once for a follow-up, then print the FAQ answer, pretty-printed JSON, decision, and reason.

- **Run all 8 assignment test cases + database queries:**
  ```cmd
  python run_test_cases.py
  ```
  This resets the mock data, runs all 8 cases, and prints tomorrow's PostgreSQL schedule and MongoDB human-handoff cases.

- **Generate 1 intentional failed LangSmith trace (for submission):**
  ```cmd
  python run_test_cases.py --fail-trace
  ```
