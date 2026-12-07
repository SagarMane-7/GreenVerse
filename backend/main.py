"""
GreenVerse Backend â€” FastAPI Application
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import auth, credits, audit, projects, payments, blockchain, farms, currency, methodologies, retirements, rewards, sandbox
from dotenv import load_dotenv
load_dotenv()
import os

app = FastAPI(
    title="GreenVerse: AI-based Digital Carbon Credit Verification and Validation System",
    description="AI-based Digital Carbon Credit Verification and Validation System",
    version="1.0.0",
)

@app.get("/api/env_debug")
def env_debug():
    import os
    return {
        "url": bool(os.getenv("SUPABASE_URL")),
        "key": bool(os.getenv("SUPABASE_SERVICE_KEY")),
        "bucket": os.getenv("SUPABASE_EVIDENCE_BUCKET")
    }

# CORS â€” configurable via environment
cors_origins_env = os.getenv("CORS_ORIGINS", "")
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
if cors_origins_env:
    origins.extend([o.strip() for o in cors_origins_env.split(",") if o.strip()])

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(blockchain.router, prefix="/api/blockchain", tags=["blockchain"])
app.include_router(payments.router, prefix="/api/payments", tags=["payments"])
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(credits.router, prefix="/api/credits", tags=["credits"])
app.include_router(projects.router, prefix="/api/projects", tags=["projects"])
app.include_router(farms.router, prefix="/api/farms", tags=["farms"])
app.include_router(currency.router, prefix="/api/currency", tags=["currency"])
app.include_router(methodologies.router, prefix="/api/methodologies", tags=["methodologies"])
app.include_router(retirements.router, prefix="/api/retirements", tags=["retirements"])
app.include_router(rewards.router, prefix="/api/rewards", tags=["rewards"])
app.include_router(audit.router, prefix="/api/audit", tags=["audit"])
app.include_router(sandbox.router, prefix="/api/sandbox", tags=["sandbox"])


@app.get("/")
def root():
    return {"status": "ok", "service": "greenverse-backend", "version": "1.0.0"}


@app.get("/api/health")
def health():
    return {"status": "healthy"}

from fastapi import Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import logging
import sqlite3

@app.exception_handler(HTTPException)
async def http_error(request, exc):
    error = exc.detail if isinstance(exc.detail, dict) else {"code": "REQUEST_FAILED", "message": "Request failed."}
    return JSONResponse({"success": False, "error": error}, status_code=exc.status_code)

@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    return JSONResponse({"success": False, "error": {"code": "INVALID_INPUT", "message": "Check required fields, formats and limits."}}, status_code=422)

@app.exception_handler(sqlite3.Error)
async def database_error(request, exc):
    logging.exception("Database unavailable", exc_info=exc)
    return JSONResponse({"success": False, "error": {"code": "DATABASE_UNAVAILABLE", "message": "Storage service unavailable."}}, status_code=503)

@app.exception_handler(Exception)
async def internal_error(request, exc):
    logging.exception("Request failed", exc_info=exc)
    return JSONResponse({"success": False, "error": {"code": "INTERNAL_ERROR", "message": "Request could not be completed."}}, status_code=500)

from services.limits import RequestLimits
app.add_middleware(RequestLimits)
