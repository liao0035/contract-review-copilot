"""Request handling for contract reviews.

Plain `def` on purpose: model calls block, so FastAPI must run these in its
thread pool. Errors propagate to the global error handlers.
"""

from typing import Annotated

from fastapi import Depends

from app.agents.service import ReviewService
from app.core.dependencies import get_review_service
from app.domain.review import Approval, AuditCertificate, ReviewResult
from app.ingestion.service import ingest
from app.middleware.upload import Upload, get_upload
from app.models.responses import DataResponse

Service = Annotated[ReviewService, Depends(get_review_service)]


# ANALYZE: redact the contract, run the agents, stop at the approval gate
def analyze_contract(
    upload: Annotated[Upload, Depends(get_upload)], service: Service
) -> DataResponse[ReviewResult]:
    document = ingest(upload.filename, upload.data)
    return DataResponse(data=service.start(document))


# APPROVE: record the reviewer's decision and return the audit certificate
def approve_review(
    thread_id: str, approval: Approval, service: Service
) -> DataResponse[AuditCertificate]:
    return DataResponse(data=service.approve(thread_id, approval))
