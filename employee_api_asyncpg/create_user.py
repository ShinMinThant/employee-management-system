import asyncio
import getpass

from app.auth.security import hash_password
from app.database import connect_to_database, close_database_connection, get_pool


async def main():
    email = input("New user email: ").strip().lower()
    password = getpass.getpass("New user password: ")

    if not email or not password:
        print("Email and password are required.")
        return

    await connect_to_database()

    try:
        pool = get_pool()

        existing_user = await pool.fetchval(
            "SELECT id FROM users WHERE email = $1",
            email,
        )

        if existing_user is not None:
            print("This email already exists. No account was added.")
            return

        password_hash = hash_password(password)

        user_id = await pool.fetchval(
            """
            INSERT INTO users (email, password_hash, is_active)
            VALUES ($1, $2, TRUE)
            RETURNING id
            """,
            email,
            password_hash,
        )

        print(f"User created successfully. User ID: {user_id}")
        print(f"Email: {email}")

    finally:
        await close_database_connection()


asyncio.run(main())
