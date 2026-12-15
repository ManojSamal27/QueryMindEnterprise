
from typing import Any

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):

    question: str = Field(
        min_length=3,
        max_length=2000
    )


class QueryResponse(BaseModel):

    request_id: str

    success: bool

    question: str

    status: str

    username: str

    role: str

    generated_sql: str | None = None

    validated_sql: str | None = None

    columns: list[str] = Field(
        default_factory=list
    )

    rows: list[dict[str, Any]] = Field(
        default_factory=list
    )

    row_count: int = 0

    attempts: int = 0

    error: str | None = None

    metrics: dict[str, Any] = Field(
        default_factory=dict
    )
