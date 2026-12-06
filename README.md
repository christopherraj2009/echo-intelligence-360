# Echo Enterprise — Organizational Memory & Forgotten Knowledge Engine
**TRIVORA 2026: Project Echo** (Built for Real-Time Company Operations — Demo Org: *NexusCore Technologies*)

Echo transforms scattered company knowledge (incident postmortems, architecture RFCs, meeting transcripts, Slack/Teams threads, email chains, and security policies) into a permission-aware, searchable, living organizational memory.

---

## 1. System Architecture & Data Flow

```
[Web UI (HTML/CSS/JS + SVG Knowledge Graph)]
                    │  Bearer Token RBAC
                    ▼
[FastAPI Application Server (server.py)]
  ├── Auth & RBAC Middleware ──────► [SQLite (database.py): Users, Sessions, Decisions,
  │                                   Entities, Conflicts, Alerts, Chats, Query Analytics]
  ├── Ingestion & Extraction ──────► [Hybrid Core (core.py): PyMuPDF / python-docx / CSV / JSON
  │                                   + Sentence Chunking + Conflict/Evolution/Entity Extractor]
  │                                        │
  │                                        ▼
  │                                  [ChromaDB Vector Store (384-d Unigram+Bigram Hash Index)]
  └── AI & Discovery Engine ───────► [ai_engine.py: Gemini / OpenAI / Local Grounded Synthesis
                                      + Grounding & Citation Evaluation Scorer]
```

### Project Structure (Modular Echo Intelligence 360)
- `server.py` — FastAPI REST backend with Bearer RBAC & dual-portal serving (`/` User Web, `/admin` Admin Web)
- `database.py` — SQLite persistence for users, sessions, Decision DNA, evidence graph, conflicts, Echo Radar, chats, and analytics
- `core.py` — Document extraction (`pymupdf`, `python-docx`, CSV, JSON), chunking, ChromaDB 384-d hybrid search, and ingestion pipeline
- `echo_radar.py` — Proactive cross-project discovery with deduplication and review workflow
- `decision_dna.py` — 8-field structured decision extractor (never invents undocumented fields)
- `conflict_detector.py` — Contradictory deadline, technical decision, procedure, and policy detector
- `knowledge_graph.py` — Evidence-backed entity & relationship builder (`Project`, `Decision`, `Issue`, `Solution`, `Meeting`, `Event`, `Person`, `System`)
- `ai_engine.py` — Grounded RAG + Facts vs. Interpretations + Conflicting/Insufficient Evidence synthesis
- `evaluation.py` — Retrieval Relevance, Citation Correctness, and Unsupported-Answer Handling evaluator
- `sample_company_data.py` — Auto-seeded NexusCore Technologies multi-department dataset
- `frontend/` — Separated `user.html`/`user.js` and `admin.html`/`admin.js` sharing `shared.js` and `styles.css`

### Key Capabilities Implemented
- **Multi-Source Knowledge Ingestion**: Supports PDF, DOCX, TXT, MD, CSV, JSON uploads plus live text/transcript/Slack capture (`POST /api/ingest/files`, `POST /api/ingest/text`).
- **Personalized Retrieval (RBAC)**: Documents carry department access clearances (`Public`, `Engineering`, `Product`, `Security`, `Finance`). Both vector search and graph/decision/conflict views enforce each employee's clearance.
- **Intelligent Retrieval & Multi-Turn Follow-Ups**: Hybrid vector + lexical re-ranking (`core.py`), stateful conversation threads (`session_id`), inline `[S#]` source citations, and voice input.
- **Forgotten Knowledge Discovery**: Proactively matches active incidents or proposals against older cross-project records, explaining *why* historical lessons apply today (`POST /api/discover`).
- **Decision Intelligence & Memory Evolution**: Extracts decisions and their underlying reasoning ("Why"), links superseding documents (e.g., Q2 Migration Postponed → Q3 Migration Approved), and preserves historical lineage.
- **Automatic Conflict Detection**: Flags contradictory policies across departments (e.g., *TLS 1.2 Supported* vs. *TLS 1.3 Mandatory Only*).
- **Interactive Knowledge Graph & Analytics**: Visualizes relationships across projects, documents, people, systems, and decisions, while tracking Grounding Score, latency, and unanswered **Knowledge Gaps**.

---

## 2. AI Implementation & Output Evaluation
- **Dual Generative + Grounded Local Architecture**:
  - Supports **Google Gemini** (`google-genai`, default `gemini-2.5-flash`) or any **OpenAI-compatible** endpoint (`openai`), configurable via `.env` or **Admin Console → AI Settings**.
  - When no external API key is present, Echo runs its **Local Grounded Synthesis Engine**, preventing zero-key downtime and ensuring zero external data leakage for sensitive companies.
- **Groundedness & Hallucination Control**:
  - Prompts restrict generation strictly to retrieved `[S#]` chunks.
  - Every response runs through `evaluate_groundedness()` to compute **Grounding Score** (lexical overlap + citation coverage + hybrid retrieval score), **Confidence** (`High`/`Medium`/`Low`), and **Hallucination Risk**. Low-confidence queries are automatically logged as Knowledge Gaps.

---

## 3. Cloud Deployment, Scalability & Cost Decisions
- **Containerized Deployment**: `Dockerfile` + `render.yaml` ready for Google Cloud Run, Render, or AWS ECS/Fargate with `/api/health` readiness probes.
- **Cost & Resource Optimization**:
  - Local 384-d deterministic unigram+bigram embeddings eliminate external embedding API fees and cut ingestion latency to milliseconds.
  - LLM calls are invoked only on top-k (`k=5`) permission-filtered chunks rather than full documents.
  - For multi-replica horizontal scaling in cloud production, SQLite can be swapped to managed PostgreSQL and ChromaDB pointed to a Chroma Cloud / persistent volume service.

---

## 4. Local Setup & Reproducible Demo Walkthrough
```powershell
.\.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8000
```
Open **Employee Web** at `http://127.0.0.1:8000/` (or `/user`) and **Admin Control Plane** at `http://127.0.0.1:8000/admin`. Both portals maintain independent session tokens (`echo_user_token` and `echo_admin_token`). On startup, Echo auto-seeds a realistic 8-document multi-department dataset for **NexusCore Technologies**.

### Company Directory Accounts (RBAC Demo)
| Username | Password | Role | Clearance |
|---|---|---|---|
| `admin` | `Admin@Echo2026` | Administrator | All Departments (`*`) |
| `priya.sharma` | `Eng@2026` | Staff Backend Architect | Public, Engineering, Product |
| `arjun.patel` | `Ops@2026` | Principal SRE Lead | Public, Engineering, Security |
| `maya.lin` | `Prod@2026` | Director of Product | Public, Product, Engineering |
| `elena.rostova` | `Sec@2026` | Compliance & Risk Officer | Public, Security, Finance |

### Recommended Demo Flow
1. Sign in as `priya.sharma` (or `admin`).
2. **Command Dashboard**: Review **Proactive Intelligence Alerts** (cross-project match & TLS conflict).
3. **Ask Memory**: Ask *"Why was the PostgreSQL 16 migration postponed in Q2, and what changed in Q3?"*, then ask a follow-up *"Who owns the rollback plan?"*.
4. **Forgotten Knowledge**: Load the *Billing-Engine DB Latency* scenario to see Echo surface `INC-204` from `Checkout-Service` (6 months prior).
5. **Decisions & Conflicts**: Inspect the `TLS 1.2` vs `TLS 1.3` contradiction and click **Mark Resolved**.
6. **Graph & Timeline**: Explore entity connections and see `RFC-031` superseding `RFC-019`.
7. **Personalized Retrieval Check**: Sign in as `maya.lin` (Product) vs `elena.rostova` (Security) to verify restricted Engineering/Security memos are filtered by clearance.

---

## 5. Third-Party Components & APIs Disclosed (Section 7)
- **FastAPI & Uvicorn**: Web API framework and ASGI server
- **ChromaDB & NumPy**: Local vector persistence and numerical scoring
- **PyMuPDF (`pymupdf`) & `python-docx`**: PDF and DOCX document parsing
- **SQLite & `bcrypt`**: Relational metadata/graph storage and password hashing
- **`google-genai` & `openai`**: Optional Generative AI model SDKs
- **`SpeechRecognition`**: Optional audio transcription endpoint
