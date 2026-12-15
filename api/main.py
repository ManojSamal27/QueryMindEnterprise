
import logging
import uuid

from contextlib import asynccontextmanager

from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    Response
)

from api.models import QueryRequest, QueryResponse
from pipeline.query_pipeline import QueryPipeline

from security.authentication import (
    authenticate,
    AuthenticatedUser
)

from audit.audit_logger import AuditLogger


logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

audit_logger = AuditLogger()


@asynccontextmanager
async def lifespan(app: FastAPI):

    app.state.pipeline = QueryPipeline()

    logger.info("QueryMind Enterprise API started.")

    yield

    logger.info("QueryMind Enterprise API stopped.")


app = FastAPI(
    title="QueryMind Enterprise",
    description=(
        "Secure Enterprise Text-to-SQL Platform"
    ),
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
def root():

    return {
        "application": "QueryMind Enterprise",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "querymind-enterprise-api"
    }


@app.get("/api/v1/me")
def current_user(
    user: AuthenticatedUser = Depends(authenticate)
):

    return {
        "username": user.username,
        "role": user.role
    }


@app.post(
    "/api/v1/query",
    response_model=QueryResponse
)
def execute_query(
    request: QueryRequest,
    response: Response,
    user: AuthenticatedUser = Depends(authenticate)
):

    request_id = str(uuid.uuid4())

    question = request.question.strip()

    if len(question) < 3:

        raise HTTPException(
            status_code=422,
            detail="Question is too short."
        )

    try:

        result = app.state.pipeline.run(
            question=question,
            role=user.role
        )

        status = result.get(
            "status", "PROCESSING_FAILED"
        )

        audit_logger.log_event(
            request_id=request_id,
            username=user.username,
            role=user.role,
            status=status,
            tables=result.get("tables", []),
            row_count=result.get("row_count", 0),
            attempts=result.get("attempts", 0),
            metrics=result.get("metrics", {})
        )

        result["request_id"] = request_id
        result["username"] = user.username
        result["role"] = user.role

        if status == "ACCESS_DENIED":
            response.status_code = 403

        elif status == "VALIDATION_FAILED":
            response.status_code = 422

        elif status in (
            "EXECUTION_FAILED",
            "PROCESSING_FAILED"
        ):
            response.status_code = 500

        return QueryResponse(**result)

    except Exception:

        logger.error(
            "Query processing failed. Request ID: %s",
            request_id
        )

        raise HTTPException(
            status_code=500,
            detail="Internal query processing error."
        )
