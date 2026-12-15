
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ValidationResult:

    is_valid: bool

    original_sql: str

    validated_sql: Optional[str] = None

    errors: list[str] = field(
        default_factory=list
    )

    warnings: list[str] = field(
        default_factory=list
    )

    tables: list[str] = field(
        default_factory=list
    )

    columns: list[str] = field(
        default_factory=list
    )
