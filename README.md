# Multi-Agent AI Healthcare Assistance System (`CarePilot AI`)

A complete, full-stack final-year engineering project implementing **six coordinated AI agents** orchestrated with **LangGraph** and **LangChain**, powered by **Google Gemini API** (with automatic clearly labeled **Demo Mode** when API keys are unavailable), a **FastAPI** backend, **SQLAlchemy ORM** (SQLite / PostgreSQL), **JWT Authentication**, **PyPDF** medical report analysis, **deterministic India `112` emergency detection**, and a modern responsive **React + Vite + Tailwind CSS** healthcare dashboard.

> **Disclaimer:** This system is built for academic demonstration and educational healthcare assistance using **synthetic patient data only**. It **never provides medical diagnoses or prescribes medicines**. In an emergency in India, call **`112`** or **`108`** immediately.

---

## 1. Key Highlights

- **Real Six-Agent Orchestration (LangGraph `StateGraph`)** — No fake chat stubs; every query flows through a compiled LangGraph state machine with deterministic routing, execution traces, and per-agent latency logging.
- **Zero-Latency Emergency Gate (India `112`)** — Predefined red-flag rules execute **synchronously before any LLM call** (both client-side while typing and server-side inside LangGraph) to immediately surface **`112`**, **`108`**, and **Tele-MANAS `14416`**.
- **Strict Medical Safety Validation** — Supervisor Agent inspects every output to block definitive diagnosis/prescription phrasing and attach disclaimers and Demo Mode transparency labels.
- **Real PDF Medical Report Analysis (`PyPDF`)** — Strictly validates PDF extension, MIME type, size (10 MB), and magic bytes (`%PDF-`), parses 18+ common lab markers against standard reference ranges, highlights `LOW`/`HIGH` findings, and explains medical terminology.
- **Live Database-Backed Appointment Management** — Browse doctors, check live slot conflicts, book, reschedule, cancel, and track history—via **both** the interactive UI and natural language in the AI Chatbot!
- **Observability & Admin RBAC** — Multi-Agent Monitoring Dashboard (status cards, Recharts latency & outcome charts, LangGraph workflow diagram, filterable logs) and role-protected Admin Dashboard.

---

## 2. Tech Stack

| Layer | Technology |
| --- | --- |
| **Frontend** | React 18, Vite 6, Tailwind CSS 3, React Router 7, Recharts, Lucide React, React Markdown, Axios |
| **Backend** | Python 3.12, FastAPI, Uvicorn, Pydantic v2 |
| **Multi-Agent AI** | LangGraph (`StateGraph`), LangChain Core, `langchain-google-genai` |
| **LLM** | Google Gemini API (`gemini-2.5-flash` configurable) + Labeled Demo Mode fallback |
| **Database** | SQLAlchemy 2.0 ORM — SQLite (default) or PostgreSQL (`DATABASE_URL`) |
| **Security & Auth** | `bcrypt` password hashing, `PyJWT` (`HS256`) Bearer tokens, RBAC, strict PDF validation |
| **Document Parsing** | `PyPDF` + structured lab marker reference-range parser |
| **Testing** | `pytest` + FastAPI `TestClient` (HTTPX) |

---

## 3. Six Intelligent AI Agents

| # | Agent | Responsibility |
| --- | --- | --- |
| **1** | **Patient Interaction Agent** | Parses user queries, extracts entities (symptoms, durations, specializations, dates, times), identifies patient requirements, and forwards structured context to the Supervisor. |
| **2** | **Symptom Information Agent** | Collects symptoms & duration, provides general educational health information, flags red-flag warning signs, and asks clarifying follow-ups. **Never diagnoses or prescribes.** |
| **3** | **Medical Report Analysis Agent** | Extracts PDF text with PyPDF, parses lab parameters (CBC, Lipid, HbA1c, Thyroid, Liver, Kidney, Vitamins, Electrolytes), highlights out-of-range values, and explains terminology in plain English. |
| **4** | **Appointment Management Agent** | Lists available doctors, prevents double-booking, books, reschedules, cancels appointments, and retrieves appointment history from the database. |
| **5** | **Health Education Agent** | Answers questions on nutrition, exercise, sleep hygiene, stress management, preventive screenings, and healthy lifestyle habits. |
| **6** | **Supervisor Agent** | Coordinates all agents via LangGraph, classifies intent (including `multi_intent`), assigns specialized agents, combines outputs, performs safety validation, and logs telemetry. |

---

## 4. System Architecture Diagram

```mermaid
flowchart TD
    UI["React + Vite + Tailwind Frontend"] -->|REST / JWT| API["FastAPI Backend"]
    UI -.->|Instant Client Scan| EGC["Client Emergency Check (112)"]

    subgraph LG["LangGraph Multi-Agent StateGraph"]
        Q["Patient Query"] --> EG{"Emergency Safety Gate<br/>(Zero-LLM Regex Rules)"}
        EG -->|Red Flag Detected| EB["Immediate Bypass Alert<br/>India 112 / 108 / 14416"]
        EG -->|Safe| A1["Agent 1: Patient Interaction Agent"]
        A1 --> A6C["Agent 6: Supervisor Agent<br/>(Intent Classification & Routing)"]
        A6C -->|symptom_info| A2["Agent 2: Symptom Information Agent"]
        A6C -->|medical_report| A3["Agent 3: Medical Report Analysis Agent"]
        A6C -->|appointment| A4["Agent 4: Appointment Management Agent"]
        A6C -->|health_education| A5["Agent 5: Health Education Agent"]
        A2 --> A6V["Agent 6: Supervisor Agent<br/>(Combine & Safety Validation)"]
        A3 --> A6V
        A4 --> A6V
        A5 --> A6V
    end

    API --> LG
    A3 --> PDF["PyPDF Parser & uploads/"]
    A2 & A3 & A5 --> LLM["Google Gemini API<br/>(or Labeled Demo Mode)"]
    A4 & A6V & API --> DB[("SQLAlchemy ORM<br/>SQLite / PostgreSQL")]
    EB --> UI
    A6V --> UI
```

---

## 5. UML Diagrams

### 5.1 Sequence Diagram (Multi-Agent Consultation Flow)

```mermaid
sequenceDiagram
    actor P as Patient
    participant FE as React Frontend
    participant API as FastAPI /api/chat
    participant EG as Emergency Gate
    participant A1 as Patient Interaction Agent
    participant S as Supervisor Agent
    participant SP as Specialized Agent(s)
    participant DB as SQLAlchemy DB

    P->>FE: Enters query
    FE->>FE: Instant client-side 112 check
    FE->>API: POST /api/chat (JWT Bearer)
    API->>DB: Save user message
    API->>EG: Zero-LLM emergency scan
    alt Emergency Detected
        EG-->>S: Trigger immediate bypass
        S-->>API: India 112 Alert (no LLM delay)
    else Non-Emergency
        EG->>A1: Forward query
        A1->>S: Entities & detected requirements
        S->>SP: Route by classified intent
        SP->>DB: Log execution & query/update data
        SP-->>S: Agent output(s)
        S->>S: Combine & Safety Validate
        S-->>API: Validated response + trace
    end
    API->>DB: Save assistant message + logs
    API-->>FE: JSON response + workflow_trace
    FE-->>P: Render response, badges & trace
```

### 5.2 Database ER Diagram

```mermaid
erDiagram
    USERS ||--o| PATIENT_PROFILES : "has profile"
    USERS ||--o{ APPOINTMENTS : "books"
    DOCTORS ||--o{ APPOINTMENTS : "assigned to"
    USERS ||--o{ MEDICAL_REPORTS : "uploads"
    USERS ||--o{ CONVERSATIONS : "participates in"
    USERS ||--o{ AGENT_ACTIVITY_LOGS : "triggers"

    USERS {
        int id PK
        string full_name
        string email UK
        string hashed_password
        string role
        boolean is_active
        datetime created_at
    }
    PATIENT_PROFILES {
        int id PK
        int user_id FK
        string blood_group
        string allergies
        float height_cm
        float weight_kg
    }
    DOCTORS {
        int id PK
        string full_name
        string specialization
        float consultation_fee
        json available_slots
    }
    APPOINTMENTS {
        int id PK
        int patient_id FK
        int doctor_id FK
        string appointment_date
        string appointment_time
        string status
        boolean created_by_agent
    }
    MEDICAL_REPORTS {
        int id PK
        int user_id FK
        string filename
        string report_type
        json lab_values
        json abnormal_findings
    }
    CONVERSATIONS {
        int id PK
        int user_id FK
        string session_id
        string role
        text content
        string intent
        boolean emergency_triggered
        json workflow_trace
    }
    AGENT_ACTIVITY_LOGS {
        int id PK
        int user_id FK
        string agent_name
        string status
        float processing_time_ms
        boolean is_demo_mode
    }
```

---

## 6. Project Structure

```text
healthcare-ai/
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   ├── vite.config.js
│   └── src/
│       ├── components/         # Layout, EmergencyBanner, AgentTracePanel, MarkdownBlock
│       ├── context/            # AuthContext (JWT session + system mode)
│       ├── pages/              # 11 separate module pages
│       ├── services/           # Axios client & interceptors
│       └── utils/              # Client-side zero-latency 112 checker
├── backend/
│   ├── agents/                 # LangGraph StateGraph + 6 Agents + Emergency Gate + Gemini wrapper
│   ├── api/                    # FastAPI routers (auth, profile, chat, symptoms, reports, appointments, education, agents, admin)
│   ├── database/               # SQLAlchemy session & synthetic data seeder
│   ├── models/                 # ORM tables
│   ├── schemas/                # Pydantic v2 schemas
│   ├── services/
│   ├── utils/                  # Security (bcrypt/JWT) & PyPDF utilities
│   ├── config.py
│   └── main.py
├── tests/
│   └── test_healthcare_ai.py   # End-to-end pytest suite
├── uploads/                    # Securely stored UUID PDF files (+ seeded demo report)
├── requirements.txt
├── .env.example
├── run_all.bat                 # Windows one-click launcher
└── README.md
```

---

## 7. Demo Credentials (Synthetic Data)

| Role | Email | Password |
| --- | --- | --- |
| **Patient** | `patient@healthai.demo` | `Patient@123` |
| **Admin** | `admin@healthai.demo` | `Admin@123` |

---

## 8. Installation & Running Locally

### Prerequisites
- Python **3.10+** (tested on 3.12)
- Node.js **18+** (tested on 24) & npm

### Option A: Quick Start (Windows)
Double-click `run_all.bat` after installing dependencies, or run manually below.

### Option B: Manual Setup

1. **Configure Environment Variables:**
   ```bash
   cd healthcare-ai
   cp .env.example .env
   ```
   *(Optional)* Add your `GOOGLE_API_KEY` inside `.env` to switch from **Demo Mode** to **live Google Gemini API**. Also change `JWT_SECRET_KEY` before production deployment.

2. **Backend Setup:**
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   # source .venv/bin/activate

   pip install -r requirements.txt
   uvicorn backend.main:app --reload --port 8000
   ```
   - API Docs (Swagger UI): `http://localhost:8000/docs`
   - Health Check: `http://localhost:8000/api/health`
   - Synthetic seed data & sample PDF report are created automatically on startup.

3. **Frontend Setup:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   - Web Application: `http://localhost:5173`

4. **Using PostgreSQL (Optional Production Switch):**
   Update `DATABASE_URL` in `.env`:
   ```env
   DATABASE_URL=postgresql://postgres:password@localhost:5432/healthcare_ai
   ```
   and install `psycopg2-binary`.

---

## 9. Running Automated Tests

```bash
cd healthcare-ai
.venv\Scripts\pytest.exe tests/test_healthcare_ai.py -v
```

Tests verify:
- JWT authentication, bcrypt hashing, duplicate email rejection, RBAC admin protection (`403`)
- Profile updates & BMI computation
- Deterministic emergency detection (`112`, `108`, `14416`) and zero-LLM LangGraph bypass
- LangGraph routing across all 6 agents (including `multi_intent`)
- Strict PDF validation (rejects `.txt` and spoofed magic bytes), PyPDF parsing, abnormal range flagging, download & delete
- Appointment booking, slot conflict prevention (`409`), rescheduling, cancellation, and natural-language AI agent booking
- Monitoring & Admin overview APIs

---

## 10. Key API Endpoints

- `POST /api/auth/register` · `POST /api/auth/login` · `GET /api/auth/me` · `POST /api/auth/change-password`
- `GET /api/profile` · `PUT /api/profile` · `GET /api/dashboard/summary`
- `POST /api/chat` · `POST /api/chat/emergency-check` · `GET /api/chat/sessions` · `GET /api/chat/history` · `DELETE /api/chat/history/{session_id}`
- `POST /api/symptoms/check`
- `POST /api/reports/upload` · `GET /api/reports` · `GET /api/reports/{id}` · `GET /api/reports/{id}/download` · `DELETE /api/reports/{id}` · `GET /api/reports/sample-pdf`
- `GET /api/doctors` · `GET /api/doctors/{id}/slots` · `GET /api/appointments` · `POST /api/appointments` · `PUT /api/appointments/{id}/reschedule` · `PUT /api/appointments/{id}/cancel`
- `GET /api/education/articles` · `GET /api/education/articles/{id}` · `POST /api/education/ask`
- `GET /api/agents/status` · `GET /api/agents/logs` · `GET /api/agents/metrics`
- `GET /api/admin/overview` · `GET /api/admin/users` · `PUT /api/admin/users/{id}/toggle-active` · `GET /api/admin/appointments` · `POST /api/admin/doctors`

---

## 11. Security & Safety Highlights

- Passwords hashed with **bcrypt** (12 salt rounds).
- Stateless **JWT (`HS256`)** auth with expiration and role claims.
- Strict **patient data isolation** (patients cannot view/delete other users' reports, chats, or appointments).
- **PDF upload defense-in-depth**: extension check, MIME validation, 10 MB cap, `%PDF-` magic byte verification, UUID filenames, path traversal protection, encrypted-PDF rejection.
- **No hardcoded secrets**; all keys loaded via `.env` / environment variables.
- **Zero-delay emergency handling** ensures life-threatening inputs never wait on an LLM API call.
