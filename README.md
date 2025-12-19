## Apex Advisor

A Gemini-like personal finance advisor with three agents:
- Expense Categorization
- Budget Monitoring
- Cash Flow Prediction

### Setup

```
pip install -r requirements.txt
```

### Run the Web UI (FreeLLM by default)

1. Set env vars (Windows PowerShell):
```
setx LLM_PROVIDER freellm
setx LLM_MODEL freellm-default
```
2. Start server:
```
venv\Scripts\python.exe -m uvicorn --app-dir apex-wealth-agents app.main:app --reload --port 8000
```
3. Open `http://localhost:8000/ui`.

### Run the Interactive CLI

```
venv\Scripts\python.exe apex-wealth-agents\run_cli.py
```
Type your question (e.g., "What’s my budget status?") and the orchestrator will plan tool calls.

FOR DEMO:- https://drive.google.com/file/d/1-Nb0roSk6hvqh7DNKYt1wIhuTw2n0H6a/view?usp=sharing
check this video and experience the wonders your personal finance agent can do!!


