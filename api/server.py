import sys
import os

# ── Path setup ──────────────────────────────────────────────────────────────
# Add api/ itself (so advisory_service.py is importable)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# Add src/ (so knowledge_graph, financial_calculator, rag_engine are importable)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

# ── Load .env file (GEMINI_API_KEY etc.) ────────────────────────────────────
try:
    from dotenv import load_dotenv
    _env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env")
    load_dotenv(dotenv_path=_env_path, override=False)
except ImportError:
    pass  # python-dotenv not installed; rely on system env vars

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
import traceback

app = FastAPI(
    title="AI-Driven Hyper-Local Business Advisory API",
    version="1.0.0"
)

# ── CORS ────────────────────────────────────────────────────────────────────
origins = [
    "http://localhost:5173",
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Global exception handler — returns full traceback as JSON ────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    tb = traceback.format_exc()
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc), "traceback": tb},
    )


# ── Models ───────────────────────────────────────────────────────────────────
class AdviceRequest(BaseModel):
    village: str
    investment: float
    category: str
    state: Optional[str] = None
    district: Optional[str] = None


# ── Routes ───────────────────────────────────────────────────────────────────
@app.get("/")
def home():
    return {"message": "AI Business Advisory API is running"}


@app.get("/api/health")
def health():
    gemini_key = os.environ.get("GEMINI_API_KEY", "")
    key_ok = gemini_key.startswith("AIza") if gemini_key else False
    return {
        "status": "ok",
        "gemini_key_set": bool(gemini_key),
        "gemini_key_valid_format": key_ok,
        "note": "" if key_ok else "GEMINI_API_KEY missing or wrong format (must start with AIza...)",
    }


@app.post("/api/advice")
def get_advice(req: AdviceRequest):
    """
    Main advisory endpoint.
    Accepts village, investment, category (+ optional state, district).
    Returns structured JSON for the React dashboard.
    """
    try:
        from advisory_service import run_advisory_json
        result = run_advisory_json(
            village_name=req.village,
            margin_capital=req.investment,
            category=req.category,
            state=req.state,
            district=req.district,
        )
        return result
    except Exception as exc:
        tb = traceback.format_exc()
        raise HTTPException(
            status_code=500,
            detail={"error": str(exc), "traceback": tb},
        )