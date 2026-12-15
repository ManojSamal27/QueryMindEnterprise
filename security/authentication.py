
import os
import secrets

from dataclasses import dataclass
from dotenv import load_dotenv
from fastapi import Security, HTTPException
from fastapi.security import APIKeyHeader

load_dotenv()

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


@dataclass(frozen=True)
class AuthenticatedUser:
    username: str
    role: str


def authenticate(
    api_key: str | None = Security(api_key_header)
) -> AuthenticatedUser:

    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="API key is required."
        )

    users = [
        ("admin", "ADMIN", os.getenv("ADMIN_API_KEY")),
        ("analyst", "ANALYST", os.getenv("ANALYST_API_KEY")),
        ("viewer", "VIEWER", os.getenv("VIEWER_API_KEY"))
    ]

    for username, role, configured_key in users:

        if configured_key and secrets.compare_digest(
            api_key.encode("utf-8"),
            configured_key.encode("utf-8")
        ):
            return AuthenticatedUser(
                username=username,
                role=role
            )

    raise HTTPException(
        status_code=401,
        detail="Invalid API key."
    )
