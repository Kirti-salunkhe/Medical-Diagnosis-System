# ContextOS — Medical Diagnosis Platform

ContextOS is a medical diagnosis demo that combines a FastAPI backend, a React frontend, and an optional Neo4j knowledge graph. Ask natural-language questions about synthetic clinical data and compare retrieval strategies—from naive vector RAG to the full 11-stage ContextOS pipeline.

## Tech stack

| Layer | Stack |
|-------|-------|
| Backend | Python 3.11+, FastAPI, SQLite, Neo4j (optional) |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS |
| AI | Azure OpenAI (optional) or hash-fallback / mock mode |

## Prerequisites

- Python 3.11+
- Node.js 18+
- Neo4j 5.x (optional — app works without it using hash-fallback embeddings)
- Azure OpenAI (optional — app works without it using mock LLM responses)

## Quick start

```bash
# 1. Backend
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e context_engine
pip install -e context_platform

# 2. Configure environment (see Backend setup below), then seed data
python use_cases/med_diagnosis/ingestion/seed.py
python use_cases/med_diagnosis/ingestion/harvest.py
# python use_cases/med_diagnosis/ingestion/load.py   # only if Neo4j is running

# 3. Start API
python -m uvicorn main.main:app --host 0.0.0.0 --port 8000 --reload

# 4. Frontend (new terminal)
cd frontend
npm install
npm run dev
```

- Backend: http://localhost:8000
- Frontend: http://localhost:5173
- Health check: http://localhost:8000/api/use-cases/med-diagnosis/health
- API docs: http://localhost:8000/docs

On Windows, you can seed all ingestion steps with `scripts\load_med_diagnosis.bat`.

---

## Backend setup

### Install Python dependencies

```bash
cd backend

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt
pip install -e context_engine
pip install -e context_platform
```

### Configure environment

Copy the example env file and edit as needed:

```bash
cp backend/.env.example backend/.env   # Windows: copy backend\.env.example backend\.env
```

`backend/.env`:

```env
# Neo4j — primary (Cypher mode)
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password

# Neo4j — backup (Basic / Optimized mode)
NEO4J_BACKUP_URI=bolt://localhost:7687
NEO4J_BACKUP_USER=neo4j
NEO4J_BACKUP_PASSWORD=your_password

# LLM / embeddings (use azure_openai for real responses)
EMBEDDING_PROVIDER=hash_fallback
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_ENDPOINT=
AZURE_OPENAI_API_VERSION=2024-02-01
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small
AZURE_OPENAI_CHAT_DEPLOYMENT=gpt-4o

# Use case
CONTEXT_OS_PROFILE=med_diagnosis
MED_SEED_BATCH_ID=med_demo_v1
MED_DB_PATH=use_cases/med_diagnosis/data/med.db

# Platform
SESSION_DB_PATH=data/sessions.db
SESSION_CONTEXT_WINDOW=5
DEFAULT_K_VECTOR=30
DEFAULT_EXPAND_HOPS=2
DEFAULT_TOKEN_BUDGET=6144
DEFAULT_ID100_TARGET=1.0
```

Without Neo4j or Azure, leave the defaults — the app runs in hash-fallback mode against the local SQLite database.

### Seed the clinical database

```bash
cd backend
source .venv/bin/activate          # Windows: .venv\Scripts\activate

python use_cases/med_diagnosis/ingestion/seed.py
python use_cases/med_diagnosis/ingestion/harvest.py
python use_cases/med_diagnosis/ingestion/load.py   # skip if no Neo4j
```

Or on Windows:

```cmd
scripts\load_med_diagnosis.bat
```

### Start the backend

```bash
cd backend
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m uvicorn main.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## Frontend setup

Copy the example env file:

```bash
cp frontend/.env.example frontend/.env   # Windows: copy frontend\.env.example frontend\.env
```

Then install and run:

```bash
cd frontend
npm install
npm run dev
```

---

## Running without Neo4j

The app works fully without Neo4j:

- **Basic mode** uses hash-fallback embeddings (no real vector search; empty hits)
- **SQL generation** uses a mock LLM (simple `SELECT` statements)
- All SQL runs against the real SQLite `med.db`

Configure Azure OpenAI in `backend/.env` for production-quality answers.

---

## Chat modes

| Mode | Description |
|------|-------------|
| **Basic** | Naive vector RAG — single embedding call, no graph anchor, no BVCS |
| **Optimized** | Full 11-stage ContextOS pipeline — graph anchor, BVCS scoring, ID-100 pruning |
| **Cypher** | Text-to-Cypher against the primary Neo4j knowledge graph |
| **Compare** | Side-by-side Basic vs Optimized with dual pipeline panels |

---

## API endpoints

```
GET  /api/use-cases/med-diagnosis/health
POST /api/use-cases/med-diagnosis/chat
POST /api/use-cases/med-diagnosis/chat/stream   (SSE)
POST /api/use-cases/med-diagnosis/chat/reset
GET  /api/use-cases/med-diagnosis/chat/sessions
GET  /api/use-cases/med-diagnosis/chat/sessions/{id}/transcript
DELETE /api/use-cases/med-diagnosis/chat/sessions/{id}
GET  /api/use-cases/med-diagnosis/chat/runs/{run_id}
GET  /api/use-cases/med-diagnosis/chat/runs/{run_id}/sql
GET  /api/use-cases/med-diagnosis/chat/runs/{run_id}/kg
PUT  /api/use-cases/med-diagnosis/neo4j/target
```

---

## Example questions

- How many patients have Type 2 diabetes with HbA1c above 9%?
- List patients with abnormal creatinine in the last 30 days
- How many active prescriptions for metformin across all patients?
- Show diagnosis counts by ICD-10 code
- Which patients have both hypertension and chronic kidney disease?
- What is the average HbA1c for diabetic patients?

---

## Project structure

```
ContextOs/
├── backend/
│   ├── context_engine/              # 11-stage pipeline package
│   ├── context_platform/            # Session + WorkingContext layer
│   ├── main/                        # FastAPI app entry point
│   ├── profiles/                    # med_diagnosis.yaml
│   ├── use_cases/med_diagnosis/     # Routes, engine, agents, ingestion
│   ├── data/                        # sessions.db (auto-created)
│   ├── .env                         # Local config (not committed)
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── use-cases/med-diagnosis/ # UI components
│       └── shared/api/client.ts     # API + SSE client
└── scripts/
    └── load_med_diagnosis.bat       # Windows ingestion helper
```

Generated artifacts (`*.db`, `harvested.json`, `.venv`, `node_modules`) are excluded via `.gitignore`.
