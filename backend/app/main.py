"""API entry point: `uvicorn app.main:app`."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.dependencies import get_settings
from app.middleware.body_limit import reject_oversized_body
from app.middleware.error_handler import register_error_handlers
from app.routers import contracts, health

app = FastAPI(title="Contract Review Copilot API")
# Registered before CORS, so CORS wraps it and the browser can read the 413.
app.middleware("http")(reject_oversized_body)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)
register_error_handlers(app)
app.include_router(health.router)
app.include_router(contracts.router)
