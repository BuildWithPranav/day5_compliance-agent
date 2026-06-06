# 🏛️ ComplianceIQ — Indian Regulatory Compliance Agent

> **A production-grade AI agent that crawls Indian regulatory bodies (GST, SEBI, RBI, MCA, IRDAI), analyzes new circulars with Claude Sonnet, and alerts your team before deadlines hit.**

---

## 📸 Overview

Indian businesses miss compliance deadlines because regulatory updates are scattered across 5+ government portals. ComplianceIQ crawls them all every 6 hours, uses Claude Sonnet to extract deadlines and action items, scores severity, and sends alerts via WhatsApp, Email, or Telegram — before it's too late.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│              React Frontend (Vite + Tailwind)               │
│  Dashboard · Alerts · Deadlines · Documents · Chat · Clients│
└────────────────────────┬────────────────────────────────────┘
                         │ REST + WebSocket
┌────────────────────────▼────────────────────────────────────┐
│                FastAPI Backend (ComplianceIQ)               │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Scheduler (APScheduler)                │   │
│  │         Crawls every 6 hours automatically          │   │
│  └──────────────────┬──────────────────────────────────┘   │
│                     │                                       │
│  ┌──────────────────▼──────────────────────────────────┐   │
│  │           Regulatory Crawlers (Playwright)          │   │
│  │   GST/CBIC · SEBI · RBI · MCA · IRDAI               │   │
│  └──────────────────┬──────────────────────────────────┘   │
│                     │                                       │
│  ┌──────────────────▼──────────────────────────────────┐   │
│  │         Document Analyzer (Claude Sonnet)           │   │
│  │  Extracts: summary · deadlines · severity ·         │   │
│  │  action items · affected industries                 │   │
│  └──────────────────┬──────────────────────────────────┘   │
│                     │                                       │
│  ┌──────────────────▼──────────────────────────────────┐   │
│  │         RAG Query Engine (ChromaDB + OpenAI)        │   │
│  │     Natural language Q&A over compliance docs       │   │
│  └──────────────────┬──────────────────────────────────┘   │
│                     │                                       │
│  ┌──────────────────▼──────────────────────────────────┐   │
│  │          Notification Dispatcher                    │   │
│  │     WhatsApp (Twilio) · Email (SendGrid) · Telegram │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  PostgreSQL + Redis + ChromaDB                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 🤖 How It Works

1. **Crawl** → Playwright crawlers scrape GST, SEBI, RBI, MCA, IRDAI every 6 hours
2. **Analyze** → Claude Sonnet extracts summary, deadlines, severity (Critical/High/Medium/Low), action items, and affected industries from each document
3. **Score** → Compliance score calculated per client based on pending items
4. **Store** → Documents + embeddings saved to PostgreSQL + ChromaDB
5. **Alert** → Deadline approaching? Team gets notified via WhatsApp/Email/Telegram automatically
6. **Chat** → Ask questions in plain English: *"What are the GST filing deadlines this month?"* → RAG engine answers from actual circulars
7. **Dashboard** → Visual overview of all clients, deadlines, alerts, and compliance scores

---

## 📁 Folder Structure

```
compliance-agent/
├── backend/
│   ├── api/endpoints/        # auth, clients, deadlines, documents, alerts, query, dashboard
│   ├── models/               # Client, Document, Deadline, Alert, Notification, AuditLog
│   ├── schemas/              # Pydantic models
│   ├── services/
│   │   ├── crawler/          # GST, SEBI, RBI, MCA, IRDAI Playwright crawlers
│   │   ├── processor/        # Claude Sonnet document analyzer + prompt templates
│   │   ├── rag/              # ChromaDB knowledge base + query engine
│   │   ├── compliance/       # Compliance score calculator
│   │   ├── notification/     # WhatsApp, Email, Telegram dispatchers
│   │   └── scheduler/        # APScheduler jobs (crawl every 6hrs)
│   ├── utils/                # Security, logging, PDF utilities
│   ├── config.py             # Pydantic settings
│   ├── database.py           # Async SQLAlchemy + PostgreSQL
│   └── main.py
├── frontend/
│   ├── src/
│   │   ├── pages/            # Dashboard, Alerts, Deadlines, Documents, Chat, Clients
│   │   ├── components/       # Layout
│   │   └── api/              # API client
│   └── package.json
├── scripts/
│   └── seed_db.py            # Seed demo data
├── tests/
├── .env.example
├── docker-compose.yml
├── Dockerfile
└── pyproject.toml
```

---

## ⚡ Quick Start

### 1. Clone & Configure
```bash
git clone <repo-url>
cd compliance-agent
cp .env.example .env
# Add ANTHROPIC_API_KEY, OPENAI_API_KEY, DATABASE_URL
```

### 2. Run with Docker (Recommended)
```bash
docker-compose up --build
```

This starts: FastAPI backend + React frontend + PostgreSQL + Redis + ChromaDB

### 3. Run Locally
```bash
# Backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

### 4. Seed Demo Data
```bash
python scripts/seed_db.py
```

Open: http://localhost:3000

---

## 📡 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/auth/login` | JWT authentication |
| `GET` | `/api/clients` | List all clients |
| `GET` | `/api/deadlines` | Upcoming compliance deadlines |
| `GET` | `/api/alerts` | Active alerts |
| `GET` | `/api/documents` | Crawled regulatory documents |
| `POST` | `/api/crawl/trigger` | Manually trigger a crawl |
| `POST` | `/api/query` | RAG chat — ask compliance questions |
| `GET` | `/api/dashboard` | Compliance scores + summary stats |

### POST `/api/query` — Ask Anything
```json
// Request
{ "question": "What are the GST filing deadlines this month?" }

// Response
{
  "answer": "Based on CBIC Circular dated 15 May 2026, GSTR-3B is due on 20th June for monthly filers...",
  "sources": ["CBIC Circular 2026-05-15", "GST Notification 18/2026"]
}
```

---

## ⚙️ Configuration

| Variable | Description |
|----------|-------------|
| `ANTHROPIC_API_KEY` | Claude Sonnet for document analysis |
| `OPENAI_API_KEY` | text-embedding-3-small for RAG |
| `DATABASE_URL` | PostgreSQL connection string |
| `REDIS_URL` | Redis for caching + task queue |
| `CHROMA_PERSIST_DIR` | ChromaDB vector store path |
| `CRAWL_INTERVAL_HOURS` | How often to crawl (default: 6) |
| `TWILIO_ACCOUNT_SID` | WhatsApp alerts via Twilio |
| `SENDGRID_API_KEY` | Email alerts |
| `TELEGRAM_BOT_TOKEN` | Telegram alerts |

---

## 🏛️ Covered Regulators

| Regulator | What it Monitors |
|-----------|-----------------|
| **GST/CBIC** | GST filings, circulars, rate changes |
| **SEBI** | Securities regulations, disclosures |
| **RBI** | Banking circulars, forex regulations |
| **MCA** | Company law, ROC filings |
| **IRDAI** | Insurance regulations |

---

## 🚀 Scaling Path

| Stage | Upgrade |
|-------|---------|
| **Now** | Single instance + PostgreSQL |
| **CA firms** | Multi-tenant per firm, per-client deadline calendars |
| **SaaS** | Subscription tiers, custom regulator feeds, API access |
| **Enterprise** | SOC 2 compliance, audit trails, Slack/Teams integration |

---

## 📦 Built With

- **FastAPI** — Async Python backend
- **Claude Sonnet (claude-sonnet-4-20250514)** — Regulatory document analysis
- **Playwright** — Headless crawling of government portals
- **ChromaDB** — Vector store for RAG
- **OpenAI Embeddings** — text-embedding-3-small
- **React + Vite + Tailwind** — Frontend dashboard
- **PostgreSQL + Redis** — Production database stack
- **Twilio / SendGrid / Telegram** — Multi-channel alerts
- **Docker** — Reproducible deployment

---

*Day 5/27 — Built by Pranav | IIT Kharagpur · AI Automation Agency*
