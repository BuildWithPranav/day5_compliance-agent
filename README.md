# 🛡️ ComplianceIQ — AI Compliance & Regulatory Monitoring Agent

> **Enterprise-grade AI-powered compliance monitoring platform** that continuously tracks Indian regulatory changes, analyzes business impact, generates action items, and proactively alerts stakeholders before deadlines.

---

## 🏗️ Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                     ComplianceIQ Platform                        │
├──────────────┬──────────────┬──────────────┬────────────────────┤
│   React SPA  │   FastAPI    │   Scheduler  │   Background       │
│   Dashboard  │   API Layer  │   (APSched)  │   Workers          │
├──────────────┴──────────────┴──────────────┴────────────────────┤
│                    Service Layer                                  │
│  ┌─────────┐ ┌───────────┐ ┌──────────┐ ┌────────────────────┐ │
│  │ Crawler │ │ Processor │ │   RAG    │ │  Notification      │ │
│  │ Service │ │ (Claude)  │ │ Engine   │ │  Engine            │ │
│  └─────────┘ └───────────┘ └──────────┘ └────────────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│  PostgreSQL  │  Redis  │  ChromaDB  │  Playwright              │
└─────────────────────────────────────────────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- PostgreSQL 16+
- Redis 7+
- Docker & Docker Compose (recommended)

### Option 1: Docker Compose (Recommended)

```bash
# Clone the repo
git clone https://github.com/your-org/compliance-agent.git
cd compliance-agent

# Copy environment template
cp .env.example .env
# Edit .env with your API keys

# Start all services
docker-compose up -d

# Seed the database
docker-compose exec api python -m scripts.seed_db

# Access:
# - API: http://localhost:8000/api/docs
# - Dashboard: http://localhost:8000 (serves frontend)
```

### Option 2: Local Development

```bash
# Backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium

# Database
createdb compliance_iq
python -m scripts.seed_db

# Start backend
uvicorn backend.main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
# Dashboard: http://localhost:3000
```

## 📁 Project Structure

```
compliance-agent/
├── backend/
│   ├── api/                      # API layer
│   │   ├── deps.py               # Auth, pagination dependencies
│   │   ├── router.py             # Aggregated API router
│   │   └── endpoints/            # Route handlers
│   │       ├── auth.py           # JWT authentication
│   │       ├── crawl.py          # Crawler control
│   │       ├── documents.py      # Document CRUD
│   │       ├── alerts.py         # Alert management
│   │       ├── deadlines.py      # Deadline tracking
│   │       ├── clients.py        # Client management
│   │       ├── query.py          # RAG Q&A endpoint
│   │       └── dashboard.py      # Dashboard analytics
│   ├── models/                   # SQLAlchemy ORM models
│   │   ├── regulator.py
│   │   ├── client.py
│   │   ├── document.py
│   │   ├── alert.py
│   │   ├── deadline.py
│   │   ├── user.py
│   │   ├── audit_log.py
│   │   └── notification.py
│   ├── schemas/                  # Pydantic request/response schemas
│   ├── services/
│   │   ├── crawler/              # Regulator web crawlers
│   │   │   ├── base.py           # Abstract crawler interface
│   │   │   ├── sebi.py           # SEBI circulars crawler
│   │   │   ├── rbi.py            # RBI notifications crawler
│   │   │   ├── mca.py            # MCA circulars crawler
│   │   │   ├── gst.py            # GST/CBIC updates crawler
│   │   │   ├── irdai.py          # IRDAI circulars crawler
│   │   │   └── manager.py        # Crawler orchestration
│   │   ├── processor/
│   │   │   ├── document_analyzer.py  # Claude-powered analysis
│   │   │   ├── industry_mapper.py    # Client-industry mapping
│   │   │   └── prompt_templates.py   # LLM prompt templates
│   │   ├── rag/
│   │   │   ├── knowledge_base.py     # ChromaDB + LlamaIndex
│   │   │   └── query_engine.py       # RAG query answering
│   │   ├── notification/
│   │   │   ├── whatsapp.py           # Twilio WhatsApp
│   │   │   ├── email.py              # SendGrid email
│   │   │   ├── telegram.py           # Telegram Bot API
│   │   │   └── dispatcher.py         # Multi-channel dispatcher
│   │   ├── scheduler/
│   │   │   └── jobs.py               # APScheduler jobs
│   │   └── compliance/
│   │       └── score.py              # Compliance scoring
│   ├── utils/
│   │   ├── logging.py
│   │   ├── security.py
│   │   └── pdf.py
│   ├── config.py                 # Central configuration
│   ├── database.py               # SQLAlchemy engine & sessions
│   └── main.py                   # FastAPI application entry
├── frontend/
│   ├── src/
│   │   ├── api/client.js         # API client
│   │   ├── components/Layout.jsx # App shell
│   │   └── pages/                # Dashboard, Alerts, etc.
│   ├── index.html
│   ├── vite.config.js
│   └── tailwind.config.js
├── tests/
│   └── test_api.py
├── scripts/
│   └── seed_db.py
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/auth/register` | Register new user |
| `POST` | `/api/auth/login` | Login, get JWT |
| `POST` | `/api/crawl/run` | Trigger regulator crawl |
| `GET` | `/api/documents` | List documents (paginated) |
| `POST` | `/api/documents/process` | Process pending docs |
| `GET` | `/api/alerts` | List alerts |
| `PATCH` | `/api/alerts/{id}` | Update alert status |
| `GET` | `/api/deadlines` | List deadlines |
| `PATCH` | `/api/deadlines/{id}` | Mark deadline complete |
| `GET` | `/api/clients` | List clients |
| `POST` | `/api/clients` | Create client |
| `POST` | `/api/ask` | Ask compliance question (RAG) |
| `GET` | `/api/dashboard/stats` | Dashboard statistics |
| `GET` | `/api/dashboard/risk-heatmap` | Risk heatmap data |
| `GET` | `/api/dashboard/recent-updates` | Latest regulatory changes |

Full interactive docs at `/api/docs` (Swagger UI).

## 🤖 AI Pipeline

1. **Crawl** → Playwright crawls regulator websites every 6 hours
2. **Extract** → PDF text extraction (PyPDF2 + pdfplumber fallback)
3. **Analyze** → Claude Sonnet extracts summaries, deadlines, severity, actions
4. **Map** → Documents mapped to affected industries and clients
5. **Alert** → Multi-channel notifications (WhatsApp/Email/Telegram)
6. **Index** → ChromaDB vector store for semantic search
7. **Answer** → RAG-powered Q&A for compliance queries

## 🔐 Security

- JWT authentication with refresh tokens
- Bcrypt password hashing
- Input validation via Pydantic
- CORS protection
- Rate limiting
- Environment-based secrets
- Webhook signature verification

## 💰 Pricing Tiers

| Tier | Price | Features |
|------|-------|----------|
| Starter | ₹75,000/month | 1 regulator, 5 clients, email alerts |
| Professional | ₹2,00,000/month | 5 regulators, 25 clients, WhatsApp + Email |
| Enterprise | ₹5,00,000/month | All regulators, unlimited clients, all channels, custom integrations |

## 📈 Scaling

- Horizontal API scaling via Docker replicas
- Redis for caching and task queues
- PostgreSQL with connection pooling
- ChromaDB persistent vector store
- Background workers for heavy processing
- CDN for frontend assets (Vercel)

## 📄 License

Proprietary — Built for commercial deployment.
