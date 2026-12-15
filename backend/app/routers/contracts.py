from fastapi import APIRouter

from app.controllers import contracts
from app.core.config import MAX_UPLOAD_BYTES

router = APIRouter(prefix="/api/contracts", tags=["contracts"])

router.add_api_route(
    "/analyze",
    contracts.analyze_contract,
    methods=["POST"],
    max_body_size=MAX_UPLOAD_BYTES,
)
router.add_api_route(
    "/{thread_id}",
    contracts.delete_review,
    methods=["DELETE"],
)
router.add_api_route(
    "/{thread_id}/approve",
    contracts.approve_review,
    methods=["POST"],
    max_body_size=MAX_UPLOAD_BYTES,
)
