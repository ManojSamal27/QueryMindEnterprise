from dataclasses import dataclass, field
from typing import Any


@dataclass
class QueryResult:

    success: bool

    sql: str

    columns: list[str] = field(
        default_factory=list
    )

    rows: list[dict[str, Any]] = field(
        default_factory=list
    )

    row_count: int = 0

    execution_time: float = 0.0

    error: str | None = None