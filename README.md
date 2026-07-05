# 🏥 CareLoop — AI Follow-up Agent for Clinics

> **An intelligent post-visit care platform that remembers every patient interaction, automates follow-ups, and gets smarter over time — powered by Cognee's persistent memory and Ollama.**

[![Tech Stack](https://img.shields.io/badge/Next.js_14-black?logo=next.js)](https://nextjs.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org)
[![Cognee](https://img.shields.io/badge/Cognee-Memory_Layer-blueviolet)](https://cognee.ai)
[![Ollama](https://img.shields.io/badge/Ollama-White?logo=ollama&logoColor=black)](https://ollama.com/)

---

## 🎯 The Problem

After a clinic visit, patients fall through the cracks:
- They **forget instructions**, skip medications, miss follow-ups
- Clinics **lose revenue** from no-shows
- Staff **waste hours** on manual follow-up calls
- When patients return, doctors have **zero context** from past interactions

## 💡 The Solution

CareLoop sits between the clinic and the patient:

1. **Staff logs a visit** → CareLoop remembers everything (via Cognee)
2. **Automated follow-ups** → Day 0 instructions, Day 3 check-in, Day 7 reminders, Day 12 appointment reminder
3. **AI detects issues** → Sentiment analysis flags negative replies (e.g., "I feel nauseous")
4. **Full context recall** → When the patient returns, the doctor sees their complete history + AI summary

---

## 🧑‍💻 User Access Patterns

| User | URL | Auth |
|---|---|---|
| Doctor / Receptionist | `/dashboard` | Email + Password |
| Patient | `/p/{token}` | Token + DOB verification |
| New Patient Booking | `/book/{clinic}` | Public (no auth) |

### Demo Credentials

| Role | Email | Password |
|---|---|---|
| Doctor | `doctor@careloop.app` | `demo1234` |
| Staff | `staff@careloop.app` | `demo1234` |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (Next.js 14)                     │
│  Login │ Dashboard │ Patients │ Chat │ Graph │ Insights │ Book   │
└────────────────────────────┬────────────────────────────────────┘
                             │ REST API
┌────────────────────────────▼────────────────────────────────────┐
│                       Backend (FastAPI)                          │
│  Auth │ Visits │ Follow-ups │ Agent │ Scheduler │ OCR            │
├──────────┬──────────────┬───────────────┬───────────────────────┤
│ PostgreSQL│   Cognee     │    Ollama     │   APScheduler         │
│ (Neon)    │ (Memory)     │  Flash-Lite   │   (In-process)        │
└──────────┴──────────────┴───────────────┴───────────────────────┘
```

### Key Integrations

| Service | Purpose |
|---|---|
| **Cognee Cloud** | Persistent knowledge graph per patient. Four verbs: `remember()`, `recall()`, `improve()`, `forget()` |
| **Ollama** | Vision OCR (prescription photos), sentiment detection, follow-up generation, agent chat, insights |
| **Neon PostgreSQL** | Async via SQLAlchemy + asyncpg, SSL required |
| **APScheduler** | `check_and_deliver_followups` every 5 min, `daily_cognee_improve` nightly |

---

## 📁 Project Structure

```
CareLoop/
├── .env                          # Environment variables (secrets)
├── backend/
│   ├── requirements.txt
│   ├── seed.py                   # Generate 50 demo patients
│   └── app/
│       ├── main.py               # FastAPI entry point + lifecycle
│       ├── config.py             # Pydantic settings
│       ├── database.py           # Async SQLAlchemy setup
│       ├── auth/jwt.py           # JWT + session tokens
│       ├── models/               # SQLAlchemy ORM (6 models)
│       ├── schemas/              # Pydantic request/response
│       ├── routers/              # API endpoints (9 routers)
│       └── services/             # Business logic
│           ├── agent_service.py  # Ollama (OCR, chat, sentiment)
│           ├── cognee_service.py # Cognee memory layer
│           ├── followup_service.py # Follow-up scheduling
│           ├── scheduler.py      # APScheduler jobs
│           └── slot_service.py   # Appointment slot generation
└── frontend/
    ├── package.json
    ├── .env.local                # NEXT_PUBLIC_API_URL
    └── app/
        ├── layout.tsx            # Root layout + Google Fonts
        ├── globals.css           # 900-line premium dark design system
        ├── login/page.tsx        # Staff login
        ├── book/[slug]/page.tsx  # Public booking (3-step flow)
        ├── p/[token]/page.tsx    # Patient care page (DOB gate)
        └── dashboard/
            ├── layout.tsx        # Sidebar + auth guard
            ├── page.tsx          # Overview (stats, alerts, follow-ups)
            ├── patients/page.tsx # Patient list + search
            ├── patients/[id]/page.tsx  # Patient detail + timeline + graph
            ├── chat/page.tsx     # AI agent chat
            ├── graph/page.tsx    # Knowledge graph visualization
            ├── insights/page.tsx # Cross-patient AI insights
            └── settings/page.tsx # Clinic availability config
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.10+** and **Node.js 18+**
- **PostgreSQL** database (or [Neon](https://neon.tech) free tier)
- **Cognee Cloud** API key ([cognee.ai](https://cognee.ai))
- **Ollama** running locally or a remote endpoint

### 1. Clone & Configure

```bash
git clone https://github.com/your-repo/careloop.git
cd careloop

# Copy and fill environment variables
cp .env.example .env
# Edit .env with your DATABASE_URL, COGNEE_API_KEY, OLLAMA_HOST, etc.
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt

# Seed database with 50 demo patients
python seed.py
# Add --no-cognee flag to skip Cognee calls and seed faster

# Start backend
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### 4. Open the App

- **Dashboard**: [http://localhost:3000](http://localhost:3000) → Login with `doctor@careloop.app` / `demo1234`
- **Booking**: [http://localhost:3000/book/dr-naik](http://localhost:3000/book/dr-naik)
- **API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## ✨ Features

### 🩺 Staff Dashboard
- **Overview** — Today's appointments, follow-ups due, unread alerts, pending replies
- **Patients** — Full patient list with search, link to care page
- **Patient Detail** — Timeline, AI summary (from Cognee), log visit with OCR, inline knowledge graph
- **AI Chat** — Ask anything about patients using Cognee's knowledge graph
- **Insights** — Cross-patient patterns, top diagnoses, AI-generated suggestions
- **Settings** — Clinic availability configuration with toggle switches

### 📷 Prescription OCR
Upload a photo of a handwritten prescription → **Ollama** extracts diagnosis, medications, dosage, instructions, and follow-up date.

### 🤖 Automated Follow-ups
| Day | Type | Example |
|---|---|---|
| 0 | Instructions | "Here are your medications and instructions from today's visit…" |
| 3 | Check-in | "How are you feeling after starting Metformin?" |
| 7 | Reminder | "Please get your HbA1c test done this week." |
| 12 | Appointment | "Your follow-up is in 2 days. Can you make it?" |

### 😊 Sentiment Detection
Patient replies are analyzed by Ollama for sentiment (`positive`, `negative`, `neutral`). Negative replies are flagged as alerts for the doctor.

### 🕸️ Knowledge Graph
Each patient has an isolated Cognee dataset. The graph visualizes relationships between patients, diagnoses, medications, tests, and instructions using a force-directed layout.

### 📅 Public Booking
Patients can self-book appointments through a 3-step form: select date/time → enter details → confirmation with care page link.

---

## 🔑 API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/auth/login` | Staff login → JWT |
| `GET` | `/api/auth/me` | Current user info |
| `GET` | `/api/dashboard/stats` | Dashboard statistics |
| `GET` | `/api/dashboard/alerts` | Unread negative-sentiment messages |
| `GET` | `/api/dashboard/followups` | Today's scheduled follow-ups |
| `GET` | `/api/patients` | Patient list (with search) |
| `GET` | `/api/patients/{id}` | Patient detail + timeline + AI summary |
| `GET` | `/api/patients/{id}/graph` | Cognee knowledge graph data |
| `POST` | `/api/visits` | Log a visit (multipart form) |
| `POST` | `/api/visits/extract-prescription` | OCR a prescription image |
| `GET` | `/api/appointments` | Staff list all appointments |
| `PUT` | `/api/appointments/{id}` | Staff update appointment status |
| `GET` | `/api/slots/{date}` | Available booking slots |
| `POST` | `/api/book` | Book an appointment (public) |
| `POST` | `/api/patient-view/{token}/verify` | Patient DOB verification |
| `GET` | `/api/patient-view/{token}` | Patient care page data |
| `POST` | `/api/patient-reply/{token}` | Patient reply → sentiment + auto-response |
| `POST` | `/api/chat` | AI agent chat (Cognee-powered) |
| `GET` | `/api/insights` | Cross-patient analytics + AI insights |
| `GET/PUT` | `/api/settings/availability` | Clinic hours configuration |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14, React 19, TypeScript, Vanilla CSS |
| Backend | FastAPI, SQLAlchemy (async), Pydantic v2 |
| Database | PostgreSQL (Neon), asyncpg |
| AI / LLM | Ollama (Vision + Text) |
| Memory | Cognee Cloud (persistent knowledge graphs) |
| Scheduler | APScheduler (in-process) |
| Auth | JWT (staff), Token + DOB (patients) |
| Graph Viz | react-force-graph-2d, D3.js |

---

## 📄 License

MIT License — built for the Cognee hackathon.
