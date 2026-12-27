# 🇮🇳 e-Governance Assistance System — Backend API

An enterprise-grade, secure, and scalable **FastAPI** backend for the **e-Governance Assistance System**, an AI-powered government document and civic service guidance platform for Indian citizens.

---

## 🌟 Key Capabilities

1. **Government Services Directory & Search**:
   - Comprehensive registry covering **Identity** (PAN, Aadhaar, Voter ID, Passport), **Certificates** (Birth, Income, Community), **Transport** (Driving License, Sarathi Parivahan), and **Welfare** (PM-JAY Ayushman Bharat, NFSA Smart Ration Card).
   - Full-text search (`/api/services/search?q=pan`), category filtering, pagination, popularity sorting, and active status toggling.
2. **Document Requirements & Guidance**:
   - Granular breakdown of mandatory vs. optional documents, acceptable proofs, and procedural guidelines (`/api/services/{id}/documents` and `/api/services/{id}/guidance`).
3. **Geospatial Service Center Locator**:
   - Location-aware search across **Common Service Centres (CSC)**, **Aadhaar Seva Kendras (ASK)**, **Passport Seva Kendras (PSK)**, and state kiosks (**e-Sevai / Meeseva**).
   - High-precision **Haversine great-circle distance calculation** (`/api/centers/nearby?latitude=...&longitude=...&radius=...`).
4. **AI Citizen Assistance & Grounded RAG Pipeline**:
   - Grounded strictly in verified government database knowledge—never invents rules or fake URLs.
   - Multilingual support for **English (`en`)**, **Tamil (`ta`)**, **Telugu (`te`)**, and **Hindi (`hi`)**.
   - Automatic fallback to verified civic knowledge base when LLM provider is offline or unconfigured.
   - Built-in rate limiting per IP address.
5. **Security & Role-Based Access Control (RBAC)**:
   - Passwords hashed using standard `bcrypt` with work factor 12 (or Argon2).
   - Signed JSON Web Tokens (JWT) for stateless citizen and admin sessions.
   - Strict admin-only authorization for creating, editing, and deleting services, documents, and centers.
   - Automated audit logging of administrative mutations with IP tracking.
6. **Dual Database Architecture**:
   - Production PostgreSQL connection pooling (`postgresql+asyncpg://`).
   - Frictionless local SQLite fallback (`sqlite+aiosqlite:///`) so the server runs instantly anywhere without configuration blockers.
   - Full Alembic migration revision history.

---

## 🏗️ Architecture

```
Frontend (React 18 + Vite + TS)
       │
       ▼  [Bearer JWT / REST JSON]
FastAPI Router Layer (app/api/routes/)
       │
       ├── auth.py          (Login, Register, Refresh, Me)
       ├── services.py      (Service Search, Filter, Guidance)
       ├── documents.py     (Document Specs, Verification Rules)
       ├── centers.py       (Geospatial Locator, Haversine Sort)
       ├── chatbot.py       (RAG Chatbot Pipeline, Rate Limiter)
       ├── users.py         (Profile, Bookmarks / Saved Services)
       └── admin.py         (Portal Analytics, Audit Logs, Admin CRUD)
       │
Service Layer (app/services/)
       │  [Business Logic, External AI Calls via httpx, Geospatial Math]
Repository Layer (app/repositories/)
       │  [SQLAlchemy 2.0 Async Select / Upsert / Delete]
Database Layer (app/db/)
       ▼
PostgreSQL / SQLite Database
```

---

## 📂 Project Structure

```
backend/
├── app/
│   ├── main.py                     # FastAPI application bootstrap & lifespan
│   ├── core/
│   │   ├── config.py               # Pydantic v2 Settings & environment variables
│   │   ├── security.py             # Bcrypt hashing & JWT token encode/decode
│   │   └── logging.py              # Structured logging configuration
│   ├── api/
│   │   ├── deps.py                 # Auth & rate-limiting dependencies
│   │   └── routes/
│   │       ├── auth.py             # Citizen & Admin Authentication
│   │       ├── services.py         # Government Services & Guidance
│   │       ├── documents.py        # Document Requirements
│   │       ├── centers.py          # Service Centers & Geospatial Search
│   │       ├── chatbot.py          # AI Assistant & Multilingual Dialogue
│   │       ├── users.py            # User Profile & Saved Bookmarks
│   │       └── admin.py            # Administrative Management & Stats
│   ├── models/
│   │   ├── user.py                 # User & UserSavedService models
│   │   ├── service.py              # GovernmentService, Steps, FAQs models
│   │   ├── document.py             # DocumentItem model
│   │   ├── center.py               # ServiceCenter model
│   │   ├── chat.py                 # ChatConversation & ChatMessage models
│   │   └── audit.py                # AdminAuditLog model
│   ├── schemas/                    # Pydantic v2 Schemas (CamelCase aliases)
│   ├── repositories/               # Async repository abstractions
│   ├── services/                   # Core business logic & AI RAG pipeline
│   ├── db/
│   │   ├── base.py                 # DeclarativeBase
│   │   ├── session.py              # Async engine & sessionmaker
│   │   └── seed.py                 # Verified civic dataset seeder
│   └── tests/                      # 42 Pytest test cases (100% pass)
├── alembic/                        # Alembic migration scripts
├── alembic.ini                     # Alembic configuration
├── requirements.txt                # Production dependencies
├── .env.example                    # Sample environment variables
└── README.md                       # Documentation & Integration guide
```

---

## 🚀 Quickstart Guide

### 1. Prerequisites
- Python 3.11 or 3.12 installed
- pip

### 2. Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 3. Environment Configuration
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
*(By default, `.env` is configured to use `sqlite+aiosqlite:///./egov.db` so the system runs immediately without needing external software. For production PostgreSQL, update `DATABASE_URL` to `postgresql+asyncpg://username:password@localhost:5432/egov_db`)*.

### 4. Database Seeding & Migrations
The backend automatically creates tables and seeds verified civic data on startup! You can also manually seed anytime:
```bash
python -m app.db.seed
```

### 5. Start the Server
```bash
python -m uvicorn app.main:app --reload --port 8000
```
- Interactive Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- Interactive ReDoc: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- Health Check: [http://localhost:8000/api/health](http://localhost:8000/api/health)

---

## 🔑 Default Credentials

| Role | Email | Password |
|---|---|---|
| **Admin** | `admin@egov.gov.in` | `Admin@123` |
| **Citizen** | `citizen@egov.gov.in` | `Citizen@123` |

---

## 📡 API Reference Overview

### Health
- `GET /api/health` — Service health and metadata

### Authentication
- `POST /api/auth/register` — Register a citizen
- `POST /api/auth/login` — Login with email/password and obtain JWT tokens
- `POST /api/auth/refresh` — Refresh access token
- `GET /api/auth/me` — Get current logged-in user profile
- `POST /api/auth/logout` — Logout session

### Government Services
- `GET /api/services` — List services (supports `q`, `category`, `active_only`, `skip`, `limit`, `sort_by`)
- `GET /api/services/search?q=pan` — Search services
- `GET /api/services/categories` — Distinct service categories
- `GET /api/services/{id}` — Service details with step-by-step guidance & FAQs
- `GET /api/services/{id}/documents` — Required documents for a service
- `GET /api/services/{id}/guidance` — Official guidance, portal link, fee, processing time
- `POST /api/services` — Create service *(Admin only)*
- `PUT /api/services/{id}` — Update service *(Admin only)*
- `DELETE /api/services/{id}` — Delete service *(Admin only)*

### Document Requirements
- `GET /api/documents` — List documents and acceptable proofs
- `GET /api/documents/{id}` — Single document specification
- `POST /api/documents` — Create document *(Admin only)*
- `PUT /api/documents/{id}` — Update document *(Admin only)*
- `DELETE /api/documents/{id}` — Delete document *(Admin only)*

### Service Centers
- `GET /api/centers` — List centers with filters (`type`, `city`, `state`, `q`, `latitude`, `longitude`)
- `GET /api/centers/nearby?latitude=13.04&longitude=80.23&radius=25` — Geospatial nearby center search
- `GET /api/centers/{id}` — Single center details
- `POST /api/centers` — Create service center *(Admin only)*
- `PUT /api/centers/{id}` — Update service center *(Admin only)*
- `DELETE /api/centers/{id}` — Delete service center *(Admin only)*

### AI Chatbot
- `POST /api/chatbot/message` — Ask question in English (`en`), Tamil (`ta`), Telugu (`te`), or Hindi (`hi`)
- `POST /api/chatbot/query` — Frontend-compatible alias

### User Profiles & Bookmarks
- `GET /api/users/me` — Current profile
- `PUT /api/users/me` — Update name, phone, state, or password
- `GET /api/users/saved-services` — List bookmarked service IDs
- `POST /api/users/saved-services/{service_id}` — Bookmark a service
- `DELETE /api/users/saved-services/{service_id}` — Remove bookmark

### Admin Management
- `GET /api/admin/stats` — Dashboard analytics (queries by month, services by category, center distribution)
- `GET /api/admin/logs` — Administrative audit logs with IP addresses
- `GET /api/admin/users` — List registered users

---

## 🧪 Testing

Run the complete test suite with pytest:
```bash
pytest -v app/tests
```
All **42 automated tests** execute in under 45 seconds and validate registration, authentication, RBAC authorization, geospatial distance sorting, chatbot responses across multiple languages, document requirements, and error conditions.

---

## 💻 Frontend Integration Guide

The backend is configured to work out-of-the-box with the React + Vite frontend located in `../frontend`.

### 1. Environment Variable in Frontend
In `frontend/.env`:
```env
VITE_API_BASE_URL=http://localhost:8000/api
```

### 2. Running Both Services Concurrently
Terminal 1 (Backend):
```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

Terminal 2 (Frontend):
```bash
cd frontend
npm run dev
```

### 3. Verification
- Open [http://localhost:5173](http://localhost:5173).
- Login with `admin@egov.gov.in` / `Admin@123` or `citizen@egov.gov.in` / `Citizen@123`.
- Test searching services, opening guidance pages, finding nearby centers on the map, and chatting with the multilingual AI assistant!
