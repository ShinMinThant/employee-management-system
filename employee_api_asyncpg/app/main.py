import time
# Used to manage application startup and shutdown.
from contextlib import asynccontextmanager

from fastapi import FastAPI , Request

# Middleware that allows frontend applications to communicate with this API.
from fastapi.middleware.cors import CORSMiddleware

# Import functions for opening and closing the database connection pool.
from app.database import (
    connect_to_database,
    close_database_connection,
)

# Import the API routers for employees and positions.
from app.routers import employees, positions, auth


# Run startup and shutdown tasks during the application lifespan.
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create the database connection pool and initialize database tables.
    await connect_to_database()

    try:
        # Keep the application running and accept incoming requests.
        yield
    finally:
        # Close the database connection pool when the application shuts down.
        await close_database_connection()


# Create the main FastAPI application.
app = FastAPI(
    title="Employee Management API",
    description="Employee and Position management using FastAPI and asyncpg.",
    version="1.0.0",
    lifespan=lifespan,
)

# Add a middleware to calculate the request processing time.
@app.middleware("http")
async def calculate_request_time(request: Request, call_next):
    start_time = time.perf_counter()

    response = await call_next(request)

    process_time = time.perf_counter() - start_time

    response.headers["X-Process-Time"] = f"{process_time:.6f}"

    print(
        f"{request.method} {request.url.path} "
        f"- {process_time:.6f} seconds"
    )

    return response

#CORS - Cross-Origin Resource Sharing
# Configure CORS to allow requests from our local frontend applications.
app.add_middleware(
    CORSMiddleware,

    # Allow React/Vite development servers running on these origins.
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4200",
        "http://127.0.0.1:4200",
    ],

    # Allow cookies and other credential-based requests.
    allow_credentials=True,

    # Allow HTTP methods such as GET, POST, PATCH, and DELETE.
    allow_methods=["*"],

    # Allow request headers sent by the frontend.
    allow_headers=["*"],
)


# Register the employee endpoints with the main application.
app.include_router(employees.router)

# Register the position endpoints with the main application.
app.include_router(positions.router)

# Register the authentication endpoints with the main application.
app.include_router(auth.router)

# Define a simple endpoint to check whether the API is running.
@app.get("/")
async def root():
    # Return a JSON message when the root endpoint is requested.
    return {"message": "Employee Management API is running"}
