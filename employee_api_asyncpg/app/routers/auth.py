
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from app.auth.security import (
    create_access_token,
    create_refresh_token,
    verify_password,
)
from app.database import get_pool

from uuid import UUID

from app.auth.security import verify_token

from app.auth.dependencies import get_current_user


router = APIRouter(prefix="/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/login")
async def login(request: LoginRequest):
    pool = get_pool()

    async with pool.acquire() as connection:
        user = await connection.fetchrow(
            """
            SELECT id, email, password_hash, is_active
            FROM users
            WHERE email = $1
            """,
            request.email.strip().lower(),
        )

        if (
            user is None
            or not user["is_active"]
            or not verify_password(
                request.password,
                user["password_hash"],
            )
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password",
            )

        access_token = create_access_token(
            user_id=user["id"],
            email=user["email"],
        )

        refresh_token, jti, expires_at = create_refresh_token(
            user_id=user["id"],
        )

        await connection.execute(
            """
            INSERT INTO refresh_tokens (user_id, jti, expires_at)
            VALUES ($1, $2, $3)
            """,
            user["id"],
            jti,
            expires_at,
        )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


class RefreshRequest(BaseModel):
    refresh_token: str



@router.post("/refresh")
async def refresh_access_token(request: RefreshRequest):
    payload = verify_token(request.refresh_token, "refresh")

    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token",
        )

    try:
        user_id = int(payload["sub"])
        old_jti = UUID(payload["jti"])
    except (KeyError, ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid refresh token",
        )

    pool = get_pool()

    async with pool.acquire() as connection:
        async with connection.transaction():
            record = await connection.fetchrow(
                """
                SELECT u.id, u.email
                FROM refresh_tokens AS rt
                JOIN users AS u ON u.id = rt.user_id
                WHERE rt.jti = $1
                  AND rt.user_id = $2
                  AND rt.revoked = FALSE
                  AND rt.expires_at > NOW()
                  AND u.is_active = TRUE
                FOR UPDATE OF rt
                """,
                old_jti,
                user_id,
            )

            if record is None:
                raise HTTPException(
                    status_code=401,
                    detail="Refresh token has been revoked or is invalid",
                )

            await connection.execute(
                """
                UPDATE refresh_tokens
                SET revoked = TRUE
                WHERE jti = $1
                """,
                old_jti,
            )

            new_access_token = create_access_token(
                user_id=record["id"],
                email=record["email"],
            )

            new_refresh_token, new_jti, expires_at = (
                create_refresh_token(record["id"])
            )

            await connection.execute(
                """
                INSERT INTO refresh_tokens (user_id, jti, expires_at)
                VALUES ($1, $2, $3)
                """,
                record["id"],
                new_jti,
                expires_at,
            )

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
    }


@router.get("/me")
async def get_me(
    current_user: dict = Depends(get_current_user),
):
    return current_user


@router.post("/logout")

async def logout(request: RefreshRequest):
    payload = verify_token(request.refresh_token, "refresh")

    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token",
        )

    try:
        user_id = int(payload["sub"])
        jti = UUID(payload["jti"])
    except (KeyError, ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid refresh token",
        )

    pool = get_pool()
    async with pool.acquire() as connection:
        revoked_token = await connection.fetchrow(
            """
            UPDATE refresh_tokens
            SET revoked = TRUE
            WHERE jti = $1
              AND user_id = $2
              AND revoked = FALSE
              AND expires_at > NOW()
            RETURNING id
            """,
            jti,
            user_id,
        )
        if revoked_token is None:
            raise HTTPException(
                status_code=401,
                detail="Refresh token is already revoked or invalid",
            )

        return {"message": "Refresh token revoked successfully"}
