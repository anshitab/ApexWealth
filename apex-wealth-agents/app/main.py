from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi import Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any
import os, importlib, httpx

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from orchestrator import chat as chat_fn
try:
    from enhanced_orchestrator import process_historical_query  # optional, not required for /chat
except Exception:
    process_historical_query = None

app = FastAPI(title="Apex Advisor")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# Serve minimal static UI (resolve absolute path)
BASE_DIR = os.path.dirname(__file__)
STATIC_DIR = os.path.join(BASE_DIR, "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

class ChatReq(BaseModel):
    session_id: str
    message: str
    context: List[Dict[str, str]] = []

class CategorizeReq(BaseModel):
    user_id: str
    tx_ids: List[str] = []

@app.get("/")
def root():
    return RedirectResponse(url="/landing")

@app.get("/ui")
def ui():
    index_path = os.path.join(STATIC_DIR, "index.html")
    return FileResponse(index_path)

@app.get("/landing")
def landing():
    landing_path = os.path.join(STATIC_DIR, "landing.html")
    return FileResponse(landing_path)

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/chat")
def chat_api(req: ChatReq):
    try:
        response = chat_fn(req.message, req.context)
        if isinstance(response, dict):
            return response
        return {"answer": str(response), "status": "success", "type": "text"}
    except Exception as e:
        return {"answer": f"I apologize, but I encountered an error: {str(e)}", "status": "error", "type": "error"}

@app.get("/selftest")
def selftest():
    out = {}
    out["csv_exists"] = os.path.exists("data/transactions.csv")
    for m in ["run_expense_categorizer","run_budget_monitor","run_cashflow_predictor","llm.llm_client","llm.schemas","app.tools.categorize","app.tools.budget"]:
        try:
            importlib.import_module(m)
            out[f"import:{m}"] = True
        except Exception as e:
            out[f"import:{m}"] = f"ERR: {e}"
    prov = os.getenv("LLM_PROVIDER","openrouter")
    out["LLM_PROVIDER"] = prov
    if prov == "openrouter":
        out["OPENROUTER_KEY_set"] = bool(os.getenv("OPENROUTER_API_KEY"))
    if prov == "gemini":
        out["GEMINI_KEY_set"] = bool(os.getenv("GEMINI_API_KEY"))
    try:
        from run_budget_monitor import run as rb
        out["budget_smoke"] = rb()
    except Exception as e:
        out["budget_smoke"] = f"ERR: {e}"
    return out


# Flowise-compatible endpoints (minimal)
@app.post("/tools/categorize_txn")
def categorize_txn(req: CategorizeReq):
    from run_expense_categorizer import run as run_cat
    # For demo, ignore tx_ids and run on current CSV
    return run_cat(transactions_path="data/transactions.csv", use_llm=True)

@app.get("/reports/spend_mtd")
def spend_mtd(user_id: str = Query(...)):
    from app.tools.budget import run as budget_run
    return budget_run()

@app.get("/budgets")
def budgets(user_id: str = Query(...)):
    from app.tools.budget import DEFAULT_LIMITS
    return DEFAULT_LIMITS

@app.get("/series/daily_net_flow")
def daily_net_flow(user_id: str = Query(...), window: int = Query(365)):
    # Simple placeholder: return empty series for now (Flowise template stub)
    return []

@app.post("/models/forecast")
def forecast(series: Any):
    from run_cashflow_predictor import run as run_forecast
    return run_forecast()

@app.post("/tools/query_csv")
def http_query_csv(payload: Dict[str, Any]):
    from app.tools.csv_tools import query_csv
    sql = str(payload.get("sql") or "").strip()
    limit = int(payload.get("limit") or 1000)
    return query_csv(sql=sql, limit=limit)

@app.get("/tools/spend_aggregate")
def http_spend_aggregate(month: str | None = Query(None), group_by: str = Query("category")):
    from app.tools.csv_tools import spend_aggregate
    return spend_aggregate(month=month, group_by=group_by)

@app.get("/tools/top_merchants")
def http_top_merchants(month: str | None = Query(None), n: int = Query(10)):
    from app.tools.csv_tools import top_merchants
    return top_merchants(month=month, n=n)

@app.get("/tools/describe_csv")
def http_describe_csv():
    from app.tools.csv_tools import describe_csv
    return describe_csv()

@app.post("/historical/analyze")
def historical_analysis(req: ChatReq):
    """Dedicated endpoint for historical analysis with charts"""
    try:
        response = process_historical_query(req.message, req.context)
        return response
    except Exception as e:
        return {
            "answer": f"Error in historical analysis: {str(e)}",
            "status": "error",
            "type": "error"
        }

@app.get("/historical/years")
def get_available_years():
    """Get list of available years in the dataset"""
    try:
        from app.tools.enhanced_csv_tools import get_available_years
        years = get_available_years()
        return {"years": years, "status": "success"}
    except Exception as e:
        return {"error": str(e), "status": "error"}

@app.get("/historical/year/{year}")
def get_year_data(year: int):
    """Get data for a specific year"""
    try:
        from app.tools.enhanced_csv_tools import extract_year_data
        data = extract_year_data(year)
        return data
    except Exception as e:
        return {"error": str(e), "status": "error"}

@app.get("/historical/range/{start_year}/{end_year}")
def get_year_range_data(start_year: int, end_year: int):
    """Get data for a range of years"""
    try:
        from app.tools.enhanced_csv_tools import extract_year_range_data
        data = extract_year_range_data(start_year, end_year)
        return data
    except Exception as e:
        return {"error": str(e), "status": "error"}

