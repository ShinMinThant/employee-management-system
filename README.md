# Employee Management System

A full-stack Employee Management System built with **Angular**, **FastAPI**, and **PostgreSQL**. The application provides employee and position management with JWT-based authentication.

## Technology Stack

### Frontend
- Angular 21
- TypeScript
- RxJS
- HTML and CSS

### Backend
- Python
- FastAPI
- asyncpg
- Pydantic Settings
- JWT Authentication

### Database
- PostgreSQL

## Project Structure

```text
employee_managment_system/
├── employee-management-ui/    # Angular frontend
│   ├── src/
│   ├── package.json
│   └── angular.json
│
├── employee_api_asyncpg/      # FastAPI backend
│   ├── app/
│   │   ├── auth/
│   │   ├── routers/
│   │   ├── utils/
│   │   ├── sql/
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── requirements.txt
│   └── create_user.py
│
└── README.md
```

## Features

- Employee management
- Position management
- User authentication with JWT
- Protected frontend routes
- Authentication interceptor
- PostgreSQL database integration
- REST API built with FastAPI

## Getting Started

### Prerequisites

- Python 3.11 or later
- Node.js and npm
- PostgreSQL
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/employee-management-system.git
cd employee-management-system
```

### 2. Set Up the Backend

Navigate to the backend directory:

```bash
cd employee_api_asyncpg
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file inside `employee_api_asyncpg/`:

```env
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_NAME=your_database_name
DATABASE_USER=your_database_user
DATABASE_PASSWORD=your_database_password

JWT_SECRET_KEY=your_secret_key
JWT_ALGORITHM=HS256
```

Replace the example values with your PostgreSQL credentials and a securely generated JWT secret.

**Never commit your `.env` file or expose your credentials.**

### 4. Run the Backend

From the `employee_api_asyncpg` directory:

```bash
python -m uvicorn app.main:app --reload
```

Backend API:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 5. Set Up the Frontend

Open another terminal and navigate to the frontend directory:

```bash
cd employee-management-ui
```

Install dependencies:

```bash
npm install
```

Start the Angular development server:

```bash
npm start
```

Frontend:

```text
http://localhost:4200
```

## API Documentation

FastAPI provides interactive API documentation through Swagger UI:

`http://127.0.0.1:8000/docs`

## License

This project is available for educational and personal portfolio purposes.