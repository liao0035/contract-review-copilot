"""Request handling for contract reviews.

Plain `def` on purpose: model calls block, so FastAPI must run these in its
thread pool. Errors propagate to the global error handlers.
"""

from typing import Annotated

from fastapi import Depends

from app.agents.service import ReviewService
from app.core.daily_limit import DailyLimit
from app.core.dependencies import get_daily_limit, get_review_service
from app.core.errors import DailyLimitReachedError
from app.domain.review import Approval, AuditCertificate, ReviewResult
from app.ingestion.service import ingest
from app.middleware.upload import Upload, get_upload
from app.models.responses import DataResponse

Service = Annotated[ReviewService, Depends(get_review_service)]


# ANALYZE: redact the contract, run the agents, stop at the approval gate
def analyze_contract(
    upload: Annotated[Upload, Depends(get_upload)],
    service: Service,
    daily_limit: Annotated[DailyLimit | None, Depends(get_daily_limit)],
) -> DataResponse[ReviewResult]:
    document = ingest(upload.filename, upload.data)
    # After parsing, so a file that is rejected for free does not use up a try.
    # Counted before the model runs: a failed attempt may still have cost money.
    if daily_limit and not daily_limit.try_acquire():
        raise DailyLimitReachedError(daily_limit.limit, daily_limit.timezone)
    return DataResponse(data=service.start(document))


# DELETE: drop the stored review so the contract text does not linger in memory
def delete_review(thread_id: str, service: Service) -> DataResponse[None]:
    service.delete(thread_id)
    return DataResponse(data=None)


# APPROVE: record the reviewer's decision and return the audit certificate
def approve_review(
    thread_id: str, approval: Approval, service: Service
) -> DataResponse[AuditCertificate]:
    return DataResponse(data=service.approve(thread_id, approval))
