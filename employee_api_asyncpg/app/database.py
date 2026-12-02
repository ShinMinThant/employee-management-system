
from pathlib import Path

import asyncpg

from app.config import settings


pool: asyncpg.Pool | None = None


async def connect_to_database() -> None:
    global pool

    pool = await asyncpg.create_pool(
        host=settings.database_host,
        port=settings.database_port,
        database=settings.database_name,
        user=settings.database_user,
        password=settings.database_password,
        min_size=1,
        max_size=10,
    )

    try:
        sql_path = Path(__file__).parent / "sql" / "create_tables.sql"
        sql = sql_path.read_text(encoding="utf-8")

        async with pool.acquire() as connection:
            await connection.execute(sql)

        print("Database connection pool created.")
        print("Database tables initialized.")

    except Exception:
        await pool.close()
        pool = None
        raise


async def close_database_connection() -> None:
    global pool

    if pool is not None:
        await pool.close()
        pool = None
        print("Database connection pool closed.")


def get_pool() -> asyncpg.Pool:
    if pool is None:
        raise RuntimeError("Database connection pool is not initialized.")

    return pool
