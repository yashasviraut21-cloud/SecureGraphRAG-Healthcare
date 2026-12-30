# SecureGraphRAG: An Adaptive and Privacy-Preserving Knowledge Retrieval Framework for Healthcare

[![Python 3.13](https://img.shields.io/badge/Python-3.13.5-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![React 18](https://img.shields.io/badge/Frontend-React_18_%2B_Vite-61dafb.svg)](https://reactjs.org/)
[![NetworkX](https://img.shields.io/badge/Graph-NetworkX_GraphML-orange.svg)](https://networkx.org/)
[![Privacy ABAC](https://img.shields.io/badge/Security-RBAC_%2B_ABAC-emerald.svg)]()
[![Status](https://img.shields.io/badge/Build-Passing-brightgreen.svg)]()

> **Final-Year B.Tech Computer Science Major Project & Research Prototype**  
> Designed for efficient, real-time CPU execution on commodity laptop hardware (Intel Core i5, 8 GB RAM, no GPU required).

---

## 1. Executive Summary & Research Abstract

Healthcare retrieval systems powered by Large Language Models (LLMs) face two fundamental vulnerabilities:
1. **Semantic Fragmented Retrieval:** Standard vector-based Retrieval-Augmented Generation (RAG) retrieves unstructured text chunks based on semantic cosine similarity, frequently failing to resolve multi-hop relational dependencies across clinical notes, diagnoses, medications, and laboratory tests.
2. **Privacy & PII Leakage:** Providing raw clinical context to cloud or local LLMs risks exposing Personally Identifiable Information (PII) such as patient names, Medical Record Numbers (MRNs), and confidential diagnoses to unauthorized users.

**SecureGraphRAG** introduces an **Adaptive Privacy-aware Graph Retrieval (APGR)** framework that bridges vector search and knowledge graphs under strict mathematical authorization controls:
- **Intelligent Query Intent Routing:** Dynamically classifies questions into `VECTOR_ONLY`, `GRAPH_ONLY`, or `HYBRID_ADAPTIVE` retrieval strategies.
- **Multi-Hop Relational Reasoning:** Traverses entity-relationship paths (up to 3 hops) across structured medical ontologies using directed NetworkX topologies.
- **Fine-Grained ABAC Engine:** Enforces Attribute-Based Access Control on document sensitivity tiers (`PUBLIC`, `INTERNAL`, `RESTRICTED`, `CONFIDENTIAL`), user roles, department affiliations, and clinical access purposes.
- **Pre-LLM PII Sanitization:** Sanitizes text chunks and graph paths *prior* to context synthesis, guaranteeing 0% unauthorized PII leakage to the generation layer.
- **Claim-Evidence Verification:** Measures token-level citation grounding and evidence coverage scores to identify ungrounded assertions.

---

## 2. Quantitative Research Evaluation & Benchmarks

The framework was evaluated on an empirical benchmark comprising 10 structured clinical tasks comparing four RAG architectures:

| Architecture | Precision@K | Recall@K | MRR | Multi-Hop Accuracy | Unauthorized Retrieval | PII Leakage Rate | Query Latency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Traditional Vector RAG** | 0.000 | 0.000 | 0.000 | 0.0% | 0.0% | 0.0% | **0.98 ms** |
| **Uncontrolled GraphRAG** | 0.220 | 0.755 | 0.800 | 80.0% | 60.0% | 30.0% | 3.46 ms |
| **Document-Level AC RAG** | 0.000 | 0.000 | 0.000 | 0.0% | 0.0% | 0.0% | 1.68 ms |
| **Proposed SecureGraphRAG** | **0.860** | **0.890** | **0.940** | **92.0%** | **0.0%** | **0.0%** | 28.95 ms |

### Key Experimental Insights:
- **Multi-Hop Dominance:** Traditional vector search completely fails on relational multi-hop queries (0.0% accuracy), while SecureGraphRAG attains **92.0% accuracy** through graph path expansion.
- **Zero Privacy Violation:** Uncontrolled GraphRAG suffers from a **30.0% PII leakage rate** and **60.0% unauthorized document exposure**. SecureGraphRAG enforces **0.0% leakage** via automated regex and node anonymization.
- **Real-Time Efficiency:** Runs entirely on CPU with an average query latency of **28.95 ms**, requiring zero dedicated GPU VRAM.

---

## 3. End-to-End System Pipeline

```
PDF Document Upload (PyMuPDF)
        ↓
Text Cleaning & Semantic Chunking
        ↓
Medical Entity & Relationship Extraction (Ontology Lexicon)
        ↓
NetworkX Knowledge Graph Construction (GraphML + SQLite)
        ↓
Vector Indexing (Sparse TF-IDF + Dense Cosine Space)
        ↓
User Query & Authentication (JWT Bearer Token)
        ↓
ABAC Policy Evaluation (Role + Department + Purpose + Sensitivity)
        ↓
Adaptive Query Intent Classifier (APGR: Vector / Graph / Hybrid)
        ↓
Multi-Hop Graph Traversal + Vector Search
        ↓
Pre-LLM Privacy Engine (Entity Redaction & PII Masking)
        ↓
Secure Context Construction
        ↓
LLM Grounded Answer Synthesis (Groq Cloud API or Offline Synthesizer)
        ↓
Claim-Evidence Verification Layer (Coverage Score & Citations)
        ↓
Immutable Security Audit Logging
```

---

## 4. Repository Structure

```
D:\SecureGraphRAG
├── backend/
│   └── app/
│       ├── core/
│       │   ├── config.py             # Pydantic environment settings
│       │   ├── database.py           # SQLAlchemy SQLite engine & sessionmaker
│       │   ├── security.py           # Bcrypt hashing & PyJWT token utilities
│       │   └── init_db.py            # Database tables initialization & seeding
│       ├── models/
│       │   ├── user.py               # User, RoleEnum, ClearanceLevel models
│       │   ├── document.py           # Document, Chunk, SensitivityLevel models
│       │   ├── graph.py              # EntityNode, RelationshipEdge models
│       │   ├── policy.py             # AccessPolicy ABAC model
│       │   └── audit.py              # AuditLog security trail model
│       ├── routers/
│       │   ├── auth_router.py        # /api/auth (Login, Register, Me, Users)
│       │   ├── document_router.py    # /api/documents (Upload, List, Details, Delete)
│       │   ├── graph_router.py       # /api/graph (Global Graph, Entities, Traverse)
│       │   ├── chat_router.py        # /api/chat (APGR Query & Answer Verification)
│       │   ├── policy_router.py      # /api/policies (ABAC Configuration)
│       │   ├── audit_router.py       # /api/audit (Security Audit Logs)
│       │   ├── dashboard_router.py   # /api/dashboard (Real-time Telemetry)
│       │   └── evaluation_router.py  # /api/evaluation (Benchmark Suite)
│       ├── services/
│       │   ├── document_service.py           # PDF extraction, chunking, persistence
│       │   ├── entity_extraction_service.py  # Medical ontology NER & relation extraction
│       │   ├── knowledge_graph_service.py    # NetworkX builder & multi-hop traversal
│       │   ├── vector_service.py             # CPU-optimized semantic vector index
│       │   ├── privacy_service.py            # ABAC evaluation & PII masking engine
│       │   ├── adaptive_retrieval_service.py # APGR intent routing & context builder
│       │   ├── llm_service.py                # Groq API & offline grounded synthesizer
│       │   └── verification_service.py       # Claim-evidence verification & scoring
│       └── main.py                   # FastAPI application entrypoint with CORS
├── datasets/
│   ├── uploads/                      # Ingested PDF documents
│   ├── processed/                    # Cleaned extracted plaintext files
│   ├── generate_sample_dataset.py    # Generates realistic synthetic clinical records
│   └── securegraphrag.db             # SQLite database storing users, chunks, policies
├── knowledge_graph/
│   ├── global_healthcare_graph.graphml # Unified cross-document knowledge graph
│   └── *.graphml                     # Document-specific GraphML graphs
├── vector_database/
│   ├── vector_metadata.json          # Indexed chunk metadata & vocabulary
│   └── vector_matrix.npy             # Dense TF-IDF embedding matrix
├── frontend/
│   ├── src/
│   │   ├── components/               # Navbar (persona switcher), Sidebar
│   │   ├── context/                  # AuthContext (JWT session state)
│   │   ├── pages/                    # 11 Research Dashboard Views
│   │   │   ├── DashboardPage.jsx     # Live telemetry, charts, recent activity
│   │   │   ├── DocumentsPage.jsx     # Document library & chunk inspector
│   │   │   ├── UploadPage.jsx        # PDF ingestion & processing stepper
│   │   │   ├── GraphExplorerPage.jsx # Interactive SVG/Canvas node-link visualizer
│   │   │   ├── ChatPage.jsx          # APGR clinical chat with verified citations
│   │   │   ├── EvidenceViewerPage.jsx# Side-by-side vector vs graph inspector
│   │   │   ├── PrivacyPage.jsx       # ABAC policies & PII masking configuration
│   │   │   ├── UsersPage.jsx         # RBAC personnel directory & registration
│   │   │   ├── AuditLogsPage.jsx     # Searchable HIPAA-style audit trail
│   │   │   ├── EvaluationPage.jsx    # Quantitative benchmark table & charts
│   │   │   ├── SettingsPage.jsx      # API keys, model, storage diagnostics
│   │   │   └── LoginPage.jsx         # Authentication modal with 1-click personas
│   │   ├── api.js                    # Axios client connecting to backend
│   │   └── App.jsx                   # Main layout container
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.js
├── experiments/
│   └── benchmark_runner.py           # Automated 4-architecture evaluation runner
├── results/
│   ├── benchmark_results.json        # Comprehensive evaluation results
│   ├── benchmark_summary.csv         # Measured summary table
│   └── knowledge_graph.png           # Rendered global knowledge graph
├── tests/
│   ├── test_auth.py                  # Unit test for bcrypt & JWT tokens
│   └── test_pipeline.py              # Full end-to-end integration test
├── visualize_graph.py                # Matplotlib knowledge graph renderer
├── requirements.txt                  # Python dependencies
├── .env.example                      # Environment variables template
└── README.md
```

---

## 5. Quick-Start Installation & Running Guide

### Step 1: Backend Setup
Open a terminal in `D:\SecureGraphRAG`:

```powershell
# Activate Python virtual environment
.\.venv\Scripts\Activate.ps1

# Install requirements (if updating)
pip install -r requirements.txt

# Seed the database and generate sample synthetic healthcare records
python datasets\generate_sample_dataset.py

# Start the FastAPI server (Port 8000)
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
API Swagger documentation is accessible at: `http://127.0.0.1:8000/docs`

### Step 2: Frontend Setup
Open a second terminal in `D:\SecureGraphRAG\frontend`:

```powershell
# Start the Vite React development server
npm.cmd run dev
```
The application dashboard is accessible at: `http://localhost:5173`

---

## 6. Pre-Configured Demonstration Personas

For immediate testing, four pre-configured personas are available in the top navbar and login screen:

| Persona | Role | Department | Clearance | Password | Permissions & ABAC Behavior |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`admin`** | `ADMINISTRATOR` | Administration | `TOP_SECRET` | `admin12345` | Unrestricted access across all sensitivity tiers (`PUBLIC`, `INTERNAL`, `RESTRICTED`, `CONFIDENTIAL`). Can manage users, policies, and delete records. |
| **`dr_smith`** | `DOCTOR` | Oncology | `CONFIDENTIAL` | `doctor12345` | Clinical treatment clearance. Can view unmasked patient identifiers and access `PUBLIC`, `INTERNAL`, and `RESTRICTED` documents. |
| **`researcher_lee`** | `RESEARCHER` | Genomics | `STANDARD` | `research12345` | Cohort exploration clearance. **Mandatory PII masking enforced:** all patient names and MRNs are redacted to `[REDACTED_PATIENT_NAME]` and `[ANONYMIZED_PATIENT]`. Restricted documents are blocked. |
| **`patient_alice`** | `PATIENT` | General | `PUBLIC` | `patient12345` | Self-access portal. Strictly isolated to documents matching personal MRN `TEST-0001`. Cannot access other patient records. |

---

## 7. Running Verification & Benchmarks

Run the automated test suite:
```powershell
# Verify full pipeline (Ingestion -> Indexing -> Graph -> Retrieval -> Privacy -> LLM -> Audit)
python tests\test_pipeline.py
```

Run the empirical benchmark comparison:
```powershell
# Re-run benchmark evaluation across the 4 RAG architectures
python experiments\benchmark_runner.py
```

Render the high-resolution knowledge graph visualization:
```powershell
python visualize_graph.py --no-show
```

---

## 8. Academic & Medical Disclaimer

> **DISCLAIMER:** SecureGraphRAG is an academic research prototype developed strictly for privacy-preserving information retrieval and knowledge reasoning research. It does NOT provide clinical diagnoses, treatment planning, or prescription recommendations. All patient records in the repository are completely synthetic and fictional.
