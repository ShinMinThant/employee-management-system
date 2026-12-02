from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.auth.security import verify_token
from app.database import get_pool

bearer_scheme = HTTPBearer(auto_error=False)

async def get_current_user(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Access token is required",
        )

    if credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication scheme",
        )
    payload = verify_token(credentials.credentials, "access")

    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token",
        )

    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid access token",
        )

    pool = get_pool()

    async with pool.acquire() as connection:
        user = await connection.fetchrow(
            """
            SELECT id, email, is_active
            FROM users
            WHERE id = $1
            """,
            user_id,
        )

        if user is None or not user["is_active"]:
            raise HTTPException(
                status_code=401,
                detail="User not found or inactive",
            )

        return dict(user)
