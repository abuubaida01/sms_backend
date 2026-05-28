# 🏫 School Management System (SMS) Backend

A robust, enterprise-grade, asynchronous backend system for managing schools, classrooms, teachers, students, and attendance. Built using **FastAPI**, **SQLAlchemy (Async)**, and **Strawberry GraphQL**, this system provides high-performance REST endpoints for administrative dashboards and GraphQL queries/mutations optimized for mobile client integrations.

---

## 🚀 Key Features & Capabilities

- **🔐 Robust Authentication & Security**:
  - Secure signup/login workflows for Superusers, School Owners, and School Admins.
  - HttpOnly Cookie-based JWT authentication (Access & Refresh tokens) with token revoking.
  - Asynchronous background tasks for email verification and password reset workflows.
- **📊 Real-time Dashboard Analytics**:
  - Aggregated performance, attendance, and capacity analytics tailored for school administrators.
- **🏫 School & User Administration**:
  - Multi-tenant school creation and updates.
  - Teacher management, including token-based teacher registration verification.
  - Excel/CSV bulk import functionality for onboarding teachers in bulk.
- **📂 Classroom & Student Lifecycle**:
  - Dynamic classroom creation, updates, and soft-delete/restore capabilities.
  - Student allocations, profiles, parent association, and Excel/CSV bulk import.
- **📝 Attendance Management**:
  - Bulk attendance marking and tracking for classroom divisions.
  - Session summaries, student-specific historical logs, and statistics.
- **📱 GraphQL Mobile APIs**:
  - Optimized, low-overhead GraphQL endpoints powered by Strawberry for mobile application access.
  - Handles login, token refreshes, teacher validations, and classroom student listings.

---

## 🛠️ Tech Stack & Dependencies

- **Framework**: [FastAPI](https://fastapi.tiangolo.com/) (Asynchronous REST API framework)
- **Database ORM**: [SQLAlchemy 2.0 (Async)](https://www.sqlalchemy.org/) with [asyncpg](https://github.com/MagicStack/asyncpg) driver
- **Migrations**: [Alembic](https://alembic.sqlalchemy.org/) for database schema migrations
- **GraphQL**: [Strawberry GraphQL](https://strawberry.rocks/) (Code-first GraphQL framework)
- **Validation**: [Pydantic V2](https://docs.pydantic.dev/) for settings and schemas
- **Auth**: [python-jose](https://github.com/mpdavis/python-jose) (JWT) & [passlib (bcrypt)](https://passlib.readthedocs.io/)
- **Configuration**: [python-decouple](https://github.com/HBNetwork/python-decouple) for environment management
- **Testing**: [pytest](https://docs.pytest.org/) with asynchronous event-loop isolation
- **Containerization**: [Docker](https://www.docker.com/) & [Docker Compose](https://docs.docker.com/compose/)

---

## 📁 Project Directory Structure

```filepath
├── alembic/                  # Database migration configuration & scripts
│   ├── versions/             # Auto-generated database migration scripts
│   └── env.py                # Alembic migration environment runner
├── app/                      # Main Application Source Code
│   ├── account/              # Authentication, users & superuser routers/services
│   ├── analytics/            # Administrative reporting & dashboard repositories
│   ├── classroom/            # Classrooms, student profiles & attendance tracking
│   ├── core/                 # Shared database, logging, settings & dependencies
│   ├── mobile_apis/          # Strawberry GraphQL queries, mutations & schemas
│   ├── school/               # School tenants, administrators & teacher management
│   └── main.py               # Application entrypoint & FastAPI instance
├── secrets/                  # Git-ignored secure keys (PEM/certificates)
├── tests/                    # Comprehensive unit and integration test suites
├── Dockerfile                # Production Docker configuration
├── docker-compose.yml        # Multi-container orchestration config
├── pyproject.toml            # Python project dependencies & package configurations
├── uv.lock                   # Lockfile for reproducible builds
└── alembic.ini               # Alembic migration configuration file
```

---

## ⚙️ Local Development Setup

Follow these steps to run the application on your local machine:

### 1. Prerequisites
- **Python**: `>= 3.14`
- **Database**: PostgreSQL database server
- **Package Manager**: `uv` (recommended) or `pip`

### 2. Clone and Setup Environment
Clone the repository, create a virtual environment, and activate it:
```bash
# Clone the repository
git clone https://github.com/your-username/sms-backend.git
cd sms-backend

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 3. Install Dependencies
```bash
# Install dependencies using uv (highly recommended for speed)
uv pip install -r pyproject.toml

# Or using standard pip
pip install -e .
```

### 4. Configuration
Create a `.env` file based on the template:
```bash
cp .env.example .env
```
Open `.env` and fill in your local PostgreSQL configurations, JWT secret keys, and SMTP server details.

### 5. Run Database Migrations
Apply database migrations using Alembic:
```bash
# Apply migrations to the database
alembic upgrade head
```

### 6. Start the Development Server
```bash
# Start FastAPI application
fastapi dev app/main.py
```
The server will start at `http://127.0.0.1:8000`. You can access the interactive Swagger API documentation at `http://127.0.0.1:8000/docs` and the Strawberry GraphQL playground at `http://127.0.0.1:8000/mobile`.

---

## 🐳 Docker Compose Setup

To spin up the entire application inside Docker containers (including dependencies):

1. Make sure you have **Docker** and **Docker Compose** installed.
2. Ensure you have copied `.env.example` to `.env` and modified the connection details (specifically `DB_HOST=host.docker.internal` or dynamic service name if running PostgreSQL inside docker).
3. Run the following command:
```bash
docker compose up --build
```
This builds the application image and starts the FastAPI service. The API will be available at `http://localhost:8000/docs`.

---

## 🔬 Running Tests

The project includes an integration and unit test suite powered by `pytest`. Run tests locally with:
```bash
pytest tests/ -v
```

---

## 🔌 API Overview

### REST API Endpoints
- **Account (`/api/account`)**:
  - `GET /users` - Retrieve all users.
  - `POST /register-superuser` - Create root administrative user.
  - `POST /register-owner` - Create school owner account.
  - `POST /login` - Login user and issue HttpOnly JWT cookies.
  - `GET /me` - Get current authenticated user details.
  - `POST /refresh` - Refresh access token using cookie refresh token.
  - `POST /logout` - Revoke tokens and clear cookies.
- **Analytics (`/api/analytics`)**:
  - `GET /school/{school_id}` - Retrieve dashboard metrics for a school.
- **School Tenant (`/api/school`)**:
  - School management, teacher registrations, admin allocation, and bulk uploads.
- **Classroom & Student (`/api/classroom`)**:
  - Classroom setup, student allocations, and bulk CSV/Excel imports.
- **Attendance (`/api/classroom/attendance`)**:
  - Attendance marking in bulk, session summaries, and individual student history.

### GraphQL API (`/mobile`)
GraphQL endpoint targeted for mobile applications:
- **Queries**:
  - `hello`: Check server health.
  - `get_teacher_classroom_student_data(teacher_id)`: Fetches class allocations and student rosters for a teacher.
- **Mutations**:
  - `send_token(email, school_id, password)`: Email token verification.
  - `verify_token(email, token)`: Validate teacher authentication token.
  - `login(email, password)`: GraphQL authentication & cookie generation.
  - `refresh_token()`: Refresh session cookies.

---

## 🤝 Contribution Guidelines

We welcome community contributions! To contribute:

1. **Fork the Repository**: Create a personal copy of the repository on GitHub.
2. **Create a Feature Branch**:
   ```bash
   git checkout -b feature/your-awesome-feature
   ```
3. **Write Clean Code**: Follow PEP 8 styles, use modern Pydantic V2 typing, and ensure no raw credentials or `.env` details are included.
4. **Write Tests**: Provide unit/integration tests for your changes in the `tests/` directory.
5. **Lint and Format**: Make sure your code is formatted and clean.
6. **Submit a Pull Request**: Open a pull request against the `master` branch. Describe your changes clearly.

---

## 🔒 Security Notice

If you discover a security vulnerability within this project, please open an issue or contact the project maintainer directly. **Never commit real credentials, passwords, or secret tokens to the git history.**

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
