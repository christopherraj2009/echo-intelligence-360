# TRIVORA 2026: Project Echo — Judge Presentation & Technical Defense
**Team:** TECH TITANS  
**System:** Echo Intelligence 360 (Organizational Memory & Forgotten Knowledge OS)  
**Real-Time Company Scenario:** NexusCore Technologies (multi-department engineering, product, SRE, security, and finance operations)

---

## 1. 60-Second Pitch

> "Every fast-growing company loses thousands of engineering hours repeating solved bugs, forgetting why architectural decisions were made, and following outdated or conflicting policies scattered across meeting transcripts, Slack threads, PDFs, and incident postmortems.  
>
> **Echo Intelligence 360** turns scattered company files into a living, permission-aware organizational memory. Unlike a basic RAG chatbot that waits to be asked, our signature engine—**Echo Radar**—proactively connects what a team is working on *today* with solutions, decisions, and contradictions buried months ago across other departments—complete with inline `[S#]` citations, Decision DNA, an evidence-backed Knowledge Graph, OCR text extraction, and an AI Adoption Setup console."

---

## 2. Live 5-Minute Judge Demonstration Script

### Part A — Team Workspace (`http://127.0.0.1:8000/`)
1. **Gmail Login & Self-Registration**:
   - Sign in as `priya.sharma@gmail.com` / `Eng@2026` (or switch to **Create Gmail Account** to register a new `@gmail.com` live in front of the judges).
   - Point out that every employee only sees documents matching their department clearance (**Personalized Retrieval / RBAC**: Priya sees 7 records; Security-only confidential audits remain hidden).
2. **AI Memory Briefing & Quick Ask**:
   - On **Workspace Home**, highlight the **AI Memory Briefing** summarizing pending Echo Radar matches, open conflicts, and latest decisions.
   - Click the starter pill: *"Why was PG 16 migration postponed & later approved?"*
   - Show the structured answer separating **What Company Records Show**, **Earlier History (Since Updated)**, and **Summary & Context**, with inline `[S1]`–`[S5]` citations, **Confidence / Relevance / Citations** badges, **`📄 View`** buttons, and clickable `↪` **Follow-up Pills**.
   - Type a short follow-up like *"Who owns that rollback report?"* to demonstrate stateful multi-turn conversation memory (`session_id`).
3. **Echo Radar — Forgotten Knowledge Discovery (`✦ Echo Radar`)**:
   - Load the live **Billing-Engine DB Latency** scenario (Billing-Engine seeing 90% PostgreSQL CPU and considering an expensive RDS upgrade).
   - Show how **Echo Radar** surfaces `INC-204` from **Checkout-Service** (6 months earlier), explaining that adding a composite index and `PgBouncer` pooling dropped CPU from 94% to 28% without vertical scaling.
   - Click **`✓ Review`** on a pending Echo Radar alert to demonstrate human-in-the-loop review and zero duplicate alert generation.
4. **Vault, PDF Viewer & OCR Text Copier (`📥 Vault, PDF & OCR`)**:
   - Click **`📄 View`** on any document to open the **PDF & Document Viewer** modal with **`📋 Copy Text`** (and native inline PDF rendering for uploaded PDFs).
   - Show **`📷 OCR Scanner & Text Copier (Tesseract OCR)`**: upload an image or scanned PDF, extract text (`POST /api/ocr/extract`), click **`📋 Copy Extracted Text`**, or **`📥 Send to Live Capture`** to ingest it immediately.
5. **Decision DNA & Evidence-Backed Knowledge Graph (`🧬 Decision DNA & Timeline`, `🕸 Knowledge Graph`)**:
   - Open **Decision DNA & Timeline**: show all 8 captured fields (*Decision Statement, Date, Project, Reasoning, Supporting Evidence, Alternatives Considered, Expected Outcome, Original Source*)—and highlight that undocumented fields explicitly say **`Not documented`** rather than hallucinating!
   - Open **Knowledge Graph**: click any node (e.g., `Checkout-Service`, `Database Latency & CPU Spike`, `Composite Index & PgBouncer Pooling`) to inspect the exact **source document and evidence snippet** backing each edge.

### Part B — Admin Control Console (`http://127.0.0.1:8000/admin`)
1. **Sign in** with `admin@gmail.com` / `Admin@Echo2026`.
2. **Intelligence Dashboard & Governance**:
   - Show real-time SQLite/ChromaDB metrics: **Total Documents (`8`)**, **Historical Decisions (`7/8`)**, **Echo Radar Connections (`14`)**, **Repeated Issues (`9`)**, **Open Conflicts (`2`)**, **Document Categories**, and **Knowledge Activity Over Time**.
3. **Conflict Audit (`⚖ Conflict Audit`)**:
   - Show the **TLS 1.2 vs. TLS 1.3** and **Legacy API v1 Supported vs. Deprecated** contradictions between Partner Webhook docs and the Q4 SOC2 Mandate—showing both sources side-by-side **without silently picking a winner** until a human marks them reviewed.
4. **Analytics & Live RAG Evaluation Suite (`📊 Analytics & Gaps`)**:
   - Click **`▶ Run Live RAG Evaluation Suite`** (`POST /api/evaluate/suite`) to run 4 automated tests live in front of the judges (**4/4 — 100% pass rate** across Decision Reasoning, Cross-Project Solution, Conflicting Policy Detection, and Unsupported Mars-Menu Query Handling).
5. **Adoption AI Setup (`🚀 Adoption AI Setup`)**:
   - Show the **SVG Circular Adoption Readiness Gauge (`67%`)**, the **5-Step Company Onboarding Checklist**, the 3 AI engine options (**Google Gemini**, **OpenAI-Compatible**, **Zero-Leakage Local**), and click **`⚡ Test Active AI Engine`** for a live health check.

---

## 3. System Architecture & Module Map

```text
[Team Portal (/)]  +  [Admin Console (/admin)]   (frontend/: user.html/js, admin.html/js, shared.js, styles.css)
                         │  Bearer Token RBAC
                         ▼
          [FastAPI Backend (server.py)]
            ├── database.py          -> SQLite WAL (users, sessions, decisions, graph_edges, conflicts, alerts, chats, query_logs)
            ├── core.py              -> Multi-format extraction, boundary-aware chunking, ChromaDB 384-d hybrid search
            ├── echo_radar.py        -> Topic/issue extraction, memory evolution, deduplicated cross-project discovery
            ├── decision_dna.py      -> 8-field strict Decision DNA extractor (zero fabrication)
            ├── conflict_detector.py -> Contradictory deadlines, technical decisions, procedures, and policies
            ├── knowledge_graph.py   -> Source-evidenced graph across Projects, Decisions, Issues, Solutions, Meetings, Events
            ├── ocr_engine.py        -> Tesseract OCR (pytesseract/CLI) + Windows Native OCR & PyMuPDF scanned-PDF fallback
            ├── ai_engine.py         -> Grounded RAG (Gemini / OpenAI / Local Synthesizer), Daily Briefing & Follow-ups
            └── evaluation.py        -> Retrieval Relevance, Citation Correctness & Unsupported-Answer Handling evaluator
```

---

## 4. AI Implementation, Grounding & Evaluation

- **Hybrid Retrieval**: Combines ChromaDB cosine similarity over 384-d unigram+bigram embeddings (`LocalHashEmbedding`) with token-overlap re-ranking and active-record weighting, filtered by the user's `allowed_departments`.
- **Anti-Hallucination Guardrails**:
  1. Answers are structured into **What Company Records Show** (strictly cited `[S#]`), **Earlier History**, **Conflicting Information**, and **Summary & Context**.
  2. When top retrieval score `< 0.28` or no hits match, Echo outputs an explicit **Limited Evidence Found** notice instead of guessing.
  3. **Decision DNA** writes `"Not documented"` whenever `alternatives_considered`, `expected_outcome`, or `supporting_evidence` are absent from the source.
- **Automated Evaluation (`evaluation.py`)**:
  - **Retrieval Relevance**: Weighted top-k + average hybrid retrieval score.
  - **Citation Correctness**: Verifies every `[S#]` reference maps to an actual retrieved source.
  - **Unsupported-Answer Handling**: Confirms low-relevance/out-of-scope queries trigger an insufficient-evidence disclosure.

---

## 5. Cloud Architecture, Scalability & Cost Decisions

- **Deployment Ready**: Packaged with [Dockerfile](file:///c:/Users/ajay/OneDrive/Desktop/echo-memory-ai/Dockerfile) (including `tesseract-ocr`) and [render.yaml](file:///c:/Users/ajay/OneDrive/Desktop/echo-memory-ai/render.yaml) with `/api/health` probes for Cloud Run, Render, or ECS. *(Note: Local server and Docker configuration are complete and tested locally; external cloud hosting can be triggered directly from `render.yaml` / `Dockerfile`.)*
- **Cost & Privacy Optimization**:
  - Local 384-d vector embeddings eliminate per-token embedding API charges.
  - LLM calls are strictly scoped to top-k (`k=5`) permission-filtered chunks.
  - **Zero-Leakage Local Mode** runs completely offline when sensitive companies cannot send internal docs to external LLM APIs.

---

## 6. Third-Party Components & Security Disclosures (Section 7)

- **Frameworks & Servers**: `fastapi`, `uvicorn`, `streamlit` (original prototype preserved in `app.py`)
- **Vector & Relational Storage**: `chromadb`, `numpy`, SQLite (Python stdlib), `bcrypt`
- **Document & OCR Parsing**: `pymupdf`, `python-docx`, `pytesseract`, `Pillow`, Windows Native `Windows.Media.Ocr` fallback
- **Optional AI & Speech SDKs**: `google-genai`, `openai`, `SpeechRecognition`, `python-dotenv`
- **Security Controls**: `bcrypt` password hashing, whitespace-safe credential verification, Bearer session tokens (`echo_user_token` / `echo_admin_token` isolated per portal), department-level RBAC enforcement on search, viewer, graph, and analytics APIs, and XSS-safe HTML escaping (`escapeHTML`).

---

## 7. Quick Q&A Cheat Sheet for Judges

- **Q: How is Echo different from a normal ChatGPT-over-PDFs app?**  
  **A:** Three key differences: (1) **Echo Radar** proactively discovers cross-project solutions *without* waiting for a user query and prevents duplicate alerts; (2) **Decision DNA & Memory Evolution** tracks *why* decisions were made and marks older records superseded without deleting history; (3) **Conflict Detector** catches contradictory policies/deadlines across teams without silently picking a winner.
- **Q: What happens if no external API key is available during judging?**  
  **A:** Echo automatically runs its **Local Grounded Evidence Synthesizer**, providing structured, `[S#]`-cited answers, conflict warnings, insufficient-evidence notices, and 100% pass rate on the RAG Evaluation Suite—and you can switch to Gemini or OpenAI live anytime in **Adoption AI Setup**.
- **Q: How do you prevent sensitive HR/Security docs from leaking to other departments?**  
  **A:** Every document has an `access_level` (`Public`, `Engineering`, `Product`, `Security`, `Finance`), and `search_knowledge()`, `/api/documents/{doc_id}/view`, `/api/documents/{doc_id}/file`, `/api/graph`, and `/api/conflicts` enforce `user_can_access()` against the authenticated user's `allowed_departments`.
- **Q: How do you handle scanned PDFs or screenshots?**  
  **A:** Our `ocr_engine.py` uses `pytesseract` / Tesseract OCR (and Windows native OCR + `pymupdf` page rendering fallback) both during file ingestion and inside the **OCR Scanner & Text Copier** tool.
