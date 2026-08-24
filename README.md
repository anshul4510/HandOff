# Handoff: Workflow Risk & Process Intelligence Platform

[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-16.3-black.svg)](https://nextjs.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791.svg)](https://www.postgresql.org/)
[![Redis](https://img.shields.io/badge/Redis-7.0-red.svg)](https://redis.io/)
[![XGBoost](https://img.shields.io/badge/XGBoost-2.1-orange.svg)](https://xgboost.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 1. Project Overview

### Description
**Handoff** is an enterprise-grade, machine-learning-driven workflow intelligence platform designed to eliminate hidden bottlenecks and prevent Service Level Agreement (SLA) breaches in software and IT operations. Modern issue-tracking platforms (such as Jira, Linear, and ServiceNow) capture static ticket states but fail to forecast delays dynamically as issues transition through complex workflows.

Handoff transforms raw, unstructured changelogs into an event-sourced timeline, evaluates multi-dimensional risk factors at point-in-time snapshots, and serves real-time predictions with explainable root-cause attributions.

### Objectives & Key Features
- **Proactive SLA-Breach Prevention**: Evaluates the probability ($0.0 - 1.0$) of a ticket breaching delivery thresholds before handoff delays compound.
- **Continuous Resolution-Time Estimation**: Dynamically forecasts remaining days to resolution using cost-sensitive gradient boosting.
- **Root-Cause Explainability via TreeSHAP**: Deconstructs every risk score into human-interpretable contributing factors (e.g., status ping-pong, reassignment fatigue, time in triage).
- **Semantic Similar-Issue Retrieval**: Encodes ticket text into dense semantic vector embeddings to surface historically relevant issues and known resolution paths.
- **Workflow Bottleneck Analytics**: Scans changelog transitions to highlight workflow stages causing the highest friction across projects.
- **Real-Time WebSocket Updates**: Pushes live risk reassessments immediately to connected frontend clients upon ticket lifecycle transitions.
- **Role-Based Access Control (RBAC)**: Enforces strict permissions across `MEMBER`, `MANAGER`, and `ADMIN` tiers using stateless JWT authentication.

---

## 2. Architecture Overview

Handoff is structured around a decoupled microservice-ready topology spanning a Next.js frontend, an asynchronous FastAPI application, a Celery task queue backed by Redis, a normalized PostgreSQL relational engine, and an offline ML/NLP intelligence layer.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                             Client Layer                                    │
│                 Next.js 16 (React / Tailwind CSS / Lucide)                  │
└───────────────────────┬─────────────────────────────▲───────────────────────┘
                        │ HTTP REST Requests          │ WebSocket Stream
                        ▼                             │
┌─────────────────────────────────────────────────────┴───────────────────────┐
│                           API Gateway / Server                              │
│              FastAPI (JWT Auth, RBAC Middleware, Rate Limiter)              │
├───────────────────────┬─────────────────────────────┬───────────────────────┤
│    Inference Engine   │     Analytics Service       │  Connection Manager   │
└───────────┬───────────┴─────────────┬───────────────┴───────────▲───────────┘
            │                         │                           │
            │ In-Memory Cache (TTL)   │                           │
            ▼                         ▼                           │
┌─────────────────────────┐ ┌───────────────────┐ ┌───────────────┴───────────┐
│       Redis Cache       │ │ PostgreSQL Rel.DB │ │   Celery Background Queue │
│ (Predictions & Limiter) │ │ (Schema & Events) │ │ (Data ETL, Batch Predict) │
└───────────▲─────────────┘ └───────────────────┘ └───────────────────────────┘
            │
┌───────────┴─────────────────────────────────────────────────────────────────┐
│                             ML & Vector Store                               │
│        XGBoost Classifiers/Regressors + Sentence-Transformers Embeddings    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Package Diagram
The system packages are separated strictly by operational boundary and responsibility:

```mermaid
graph TD
    subgraph ClientPkg["Package: frontend"]
        UIApp["app/ (Routes & Pages)"]
        UIComp["components/ (Cards, Tables, Charts)"]
        UISvc["services/ (API Client & Auth State)"]
        UIHook["hooks/ (WebSocket Risk Stream)"]
    end

    subgraph ServerPkg["Package: backend.app"]
        APIRouters["api/ (Routes & Role Bindings)"]
        AuthMiddleware["auth/ (JWT, Hasher, RBAC)"]
        Services["services/ (Inference, Similarity, Cache)"]
        Repositories["repositories/ (SQLAlchemy CRUD)"]
        DBModels["models/ (ORM Base & Schemas)"]
        WSHub["websocket/ (Connection Manager)"]
    end

    subgraph MLPkg["Package: ml"]
        Preprocessing["preprocessing/ (Event Rebuilders)"]
        FeatureEng["training/ (Snapshot Features)"]
        ModelStore["models/ (Trained Joblib Weights)"]
        VectorIdx["inference/ (Sentence Transformers)"]
    end

    UIApp --> UISvc
    UIApp --> UIHook
    UISvc --> APIRouters
    UIHook --> WSHub
    APIRouters --> AuthMiddleware
    AuthMiddleware --> Services
    Services --> Repositories
    Services --> WSHub
    Services --> ModelStore
    Services --> VectorIdx
    Repositories --> DBModels
```

*Explanation*: The client depends exclusively on `services/` and `hooks/` to interface with the server. Inside `backend.app`, routers delegate authorization to `auth/` and business operations to `services/`, ensuring persistence models (`models/`) and storage layers (`repositories/`) remain encapsulated.

---

## 3. System Design Diagrams

### Activity Diagram: Issue Risk Prediction Lifecycle
Illustrates the decision workflow when an issue's risk score is requested by a user or triggered by an automated system event.

```mermaid
flowchart TD
    Start([Client Requests Risk Prediction]) --> CheckAuth{Is JWT Token Valid & Role Authorized?}
    CheckAuth -- No --> Deny[Return HTTP 401 / 403] --> End([Terminated])
    CheckAuth -- Yes --> CheckCache{Key 'risk:issue_id' in Redis?}
    CheckCache -- Yes (Hit) --> ReturnCache[Load Cached Prediction JSON] --> FormatResponse
    CheckCache -- No (Miss) --> QueryDB[(Query Issue & Event Timeline from PostgreSQL)]
    QueryDB --> CheckEvents{Events Found?}
    CheckEvents -- No --> BuildDefault[Generate Initial Triage Features] --> RunML
    CheckEvents -- Yes --> BuildSnapshot[Reconstruct Point-in-Time Features at T] --> RunML
    RunML[Execute XGBoost Classifier & Regressor] --> CalcSHAP[Compute TreeSHAP Feature Attributions]
    CalcSHAP --> PersistDB[(Save Prediction to DB Table)]
    PersistDB --> SetCache[Write to Redis with 1-Hour TTL]
    SetCache --> CheckWS{Active WebSockets for issue_id?}
    CheckWS -- Yes --> Broadcast[Broadcast Update to Connected Clients] --> FormatResponse
    CheckWS -- No --> FormatResponse[Build Standardized API Response Payload]
    ReturnCache --> FormatResponse
    FormatResponse --> Deliver([Deliver HTTP 200 Response])
```

### Use Case Diagram: User Roles & Interactions
Defines the functional permissions mapped across `MEMBER`, `MANAGER`, and `ADMIN` actors.

```mermaid
flowchart LR
    subgraph Actors
        Member["Member (Engineer / Analyst)"]
        Manager["Manager (Team Lead / Triage)"]
        Admin["Admin (DevOps / System Admin)"]
    end

    subgraph HandoffSystem["Handoff Platform Scope"]
        UC1[Authenticate & Refresh JWT]
        UC2[View Dashboard & Summary Analytics]
        UC3[Inspect Issue Details & Event Logs]
        UC4[Query ML Risk & SHAP Attributions]
        UC5[Search Semantically Similar Issues]
        UC6[Receive Live Risk Updates via WebSocket]
        UC7[Create New Issues & Assign Tickets]
        UC8[View Model Version & Training Metrics]
        UC9[Trigger Celery ETL & Batch Predictions]
        UC10[Configure System Rate Limits & Roles]
    end

    Member --> UC1
    Member --> UC2
    Member --> UC3
    Member --> UC4
    Member --> UC5
    Member --> UC6

    Manager --> UC1
    Manager --> UC2
    Manager --> UC3
    Manager --> UC4
    Manager --> UC5
    Manager --> UC6
    Manager --> UC7
    Manager --> UC8

    Admin --> UC1
    Admin --> UC2
    Admin --> UC3
    Admin --> UC4
    Admin --> UC5
    Admin --> UC6
    Admin --> UC7
    Admin --> UC8
    Admin --> UC9
    Admin --> UC10
```

### Sequence Diagram: Synchronous Inference & Asynchronous Real-Time Push
Traces message flow across boundaries during a live prediction computation.

```mermaid
sequenceDiagram
    autonumber
    actor User as User Browser
    participant API as FastAPI Router
    participant Auth as RBAC Dependency
    participant Cache as Redis Service
    participant Svc as Inference Service
    participant DB as PostgreSQL DB
    participant ML as XGBoost Engine
    participant WS as WebSocket Hub

    User->>API: GET /api/issues/{id}/risk (Authorization: Bearer <JWT>)
    API->>Auth: Validate JWT & verify_role(['MEMBER', 'MANAGER', 'ADMIN'])
    Auth-->>API: User Context Verified
    API->>Cache: get(f"risk:{issue_id}")
    alt Cache Hit
        Cache-->>API: Return Cached Result
        API-->>User: 200 OK (PredictionResponse)
    else Cache Miss
        API->>Svc: predict_issue_risk(issue_id)
        Svc->>DB: SELECT * FROM issue_events WHERE issue_id = id ORDER BY timestamp ASC
        DB-->>Svc: Event Log Dataset
        Svc->>Svc: compute_features_at_snapshot(events)
        Svc->>ML: predict_proba(X), predict(X), explain_tree(X)
        ML-->>Svc: Risk Score (0.84), Level (HIGH), Est. Days (18.2), SHAP Factors
        Svc->>DB: INSERT INTO predictions (id, issue_id, risk_score, contributing_factors, ...)
        Svc->>Cache: setex(f"risk:{issue_id}", 3600, payload)
        opt Active WebSocket Connections Exist
            Svc->>WS: broadcast_to_issue(issue_id, payload)
            WS-->>User: WebSocket Frame: {"event": "RISK_UPDATED", "data": {...}}
        end
        Svc-->>API: Formatted Prediction Object
        API-->>User: 200 OK (PredictionResponse)
    end
```

### Class Diagram: Domain & Persistence Model
Depicts the core entities, field types, and relational associations within the database.

```mermaid
classDiagram
    class User {
        +UUID id
        +String email
        +String password_hash
        +String full_name
        +UserRole role
        +Boolean is_active
        +DateTime created_at
        +verify_password(plain_text) Boolean
    }

    class Project {
        +UUID id
        +String key
        +String name
        +DateTime created_at
    }

    class Issue {
        +UUID id
        +String external_issue_id
        +UUID project_id
        +String title
        +String description
        +String priority
        +String issue_type
        +String current_status
        +String assignee
        +DateTime created_at
        +DateTime resolved_at
    }

    class IssueEvent {
        +UUID id
        +UUID issue_id
        +String event_type
        +String previous_value
        +String new_value
        +DateTime timestamp
        +JSONB metadata_
    }

    class Prediction {
        +UUID id
        +UUID issue_id
        +Float risk_score
        +RiskLevel risk_level
        +Float predicted_resolution_time
        +JSONB contributing_factors
        +UUID model_version_id
        +DateTime created_at
    }

    class ModelVersion {
        +UUID id
        +String model_name
        +String version
        +DateTime training_date
        +String dataset_version
        +String feature_version
        +JSONB metrics
    }

    Project "1" -- "0..*" Issue : contains
    Issue "1" -- "0..*" IssueEvent : tracks_lifecycle
    Issue "1" -- "0..*" Prediction : evaluated_by
    ModelVersion "1" -- "0..*" Prediction : produces
```

---

## 4. Installation & Setup

### Prerequisites
- **Python**: Version 3.12 or higher
- **Node.js**: Version 20.x LTS or higher (with `npm` or `pnpm`)
- **PostgreSQL**: Version 15 or 16
- **Redis**: Version 7.x
- **Git**: For source version control

### Step-by-Step Installation

#### 1. Clone the Repository
```bash
git clone https://github.com/your-org/handoff.git
cd handoff
```

#### 2. Configure Python Virtual Environment
```bash
# On Linux / macOS:
python3 -m venv .venv
source .venv/bin/activate

# On Windows (PowerShell):
python -m venv .venv
.venv\Scripts\Activate.ps1
```

#### 3. Install Python Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

#### 4. Configure Environment Variables
Copy the sample environment file and adjust credentials:
```bash
cp .env.example .env
```
Ensure `.env` contains:
```ini
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/handoff
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=generate_a_random_32_byte_hex_string_here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=240
NEXT_PUBLIC_API_URL=http://localhost:8000/api
NEXT_PUBLIC_WS_URL=ws://localhost:8000/api/ws
```

#### 5. Initialize Database & Run Migrations
```bash
cd backend
alembic upgrade head
cd ..
```

#### 6. Install Frontend Dependencies
```bash
cd frontend
npm install
cd ..
```

---

## 5. Usage

### 1. Run Data ETL & Train ML Models (Offline Pipeline)
To download the dataset, build the event store, construct point-in-time features, and serialize the models:
```bash
# 1. Ingest raw Apache Jira data
python scripts/import_dataset.py

# 2. Reconstruct event timelines from changelog
python scripts/generate_features.py

# 3. Build semantic embedding vector index
python scripts/build_embeddings_index.py
```

### 2. Launch Backend API Server
```bash
# Start FastAPI with live reload on port 8000
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 3. Launch Frontend Web Dashboard
```bash
cd frontend
npm run dev
```
Open your browser at `http://localhost:3000`.

### 4. Running the Test Suite
The automated test suite uses an in-memory SQLite database and custom compilers to execute across ML, Backend, and Integration modules:
```bash
# Run all unit, integration, and ML tests
pytest -v tests/
```

### 5. Running Locust Load Tests
```bash
# Run headless benchmark (10 concurrent users, 20 seconds duration)
locust -f tests/load/locustfile.py --headless -u 10 -r 2 -t 20s --host http://127.0.0.1:8000
```

---

## 6. Performance Measurement & Execution Timing

### How Execution Timing Works
Handoff instruments every incoming HTTP request using an asynchronous middleware (`RateLimitMiddleware` & Logger in `backend/app/main.py`). The system captures high-precision wall-clock time before passing execution to router handlers and records the exact latency upon dispatching the response.

### 1. Extracting Execution Time from Logs
Server console logs output execution duration with microsecond precision on every request:
```text
INFO:     127.0.0.1:54321 - "GET /api/dashboard/summary HTTP/1.1" 200 OK
INFO:app.main:Path: /api/dashboard/summary | Method: GET | Status: 200 | Latency: 0.0048s
INFO:app.main:Path: /api/issues/550e8400-e29b-41d4-a716-446655440000/risk | Method: GET | Status: 200 | Latency: 0.0215s
```

### 2. Displaying Execution Time in API Headers
Every HTTP response automatically attaches a custom `X-Process-Time` header indicating server-side execution duration:
```http
HTTP/1.1 200 OK
content-type: application/json
x-process-time: 0.00512
```

### 3. Code Implementation Snippet: Granular Function Timing
To measure specific database queries or model inference operations independently, developers can use the following standard Python timer pattern:

```python
import time
import logging

logger = logging.getLogger("handoff.timing")

def measure_inference_execution(model, feature_vector):
    """
    Measures and logs exact model forward-pass time in milliseconds.
    """
    start_time = time.perf_counter()
    
    # 1. Execute prediction
    prediction = model.predict_proba(feature_vector)
    
    # 2. Stop timer
    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    
    logger.info(f"Model Inference Completed in {elapsed_ms:.2f} ms")
    return prediction, elapsed_ms
```

### 4. Client-Side Request Timing (Frontend)
The frontend API client (`frontend/services/api.ts`) records network + server round-trip timing:

```typescript
export async function fetchWithTiming<T>(endpoint: string): Promise<{ data: T; durationMs: number }> {
  const start = performance.now();
  const response = await fetch(`${API_BASE}${endpoint}`, { headers: getAuthHeaders() });
  const data = await response.json();
  const durationMs = performance.now() - start;
  
  console.debug(`[API Timing] ${endpoint} took ${durationMs.toFixed(2)}ms`);
  return { data, durationMs };
}
```

---

## 7. Project Structure

```text
HandOff/
├── .github/                   # CI/CD workflows and automated actions
├── backend/                   # Core FastAPI Application
│   ├── alembic/               # Database migration environment and version scripts
│   ├── alembic.ini            # Alembic database configuration
│   └── app/
│       ├── api/               # API route definitions (issues, auth, dashboard, etc.)
│       ├── auth/              # JWT issuance, hashing, and RBAC dependencies
│       ├── core/              # Global application settings and config
│       ├── db/                # Session factory and database engine setup
│       ├── middleware/        # Rate limiting and execution timing middleware
│       ├── models/            # SQLAlchemy database ORM entities
│       ├── repositories/      # Data access layer and SQL queries
│       ├── schemas/           # Pydantic request/response validation schemas
│       ├── services/          # Inference, SHAP, Caching, and similarity services
│       ├── websocket/         # In-memory real-time connection manager
│       ├── workers/           # Celery application and task definitions
│       ├── dependencies.py    # Common FastAPI dependency injections
│       └── main.py            # FastAPI entry point, CORS, and routing registry
├── docs/                      # Technical Documentation
│   ├── api.md                 # Full REST API endpoint reference and RBAC requirements
│   ├── architecture.md        # System design, caching, and WebSocket decisions
│   ├── interview_prep.md      # Grounded answers to 16 system design questions
│   ├── ml.md                  # Detailed ML methodology, splits, and SHAP explainability
│   └── performance_metrics.md # Locust load-testing findings and empirical metrics
├── frontend/                  # Next.js 16 Web Dashboard
│   ├── app/                   # App Router pages (Dashboard, Issues, Analytics, Login)
│   ├── components/            # Reusable UI components (Sidebar, Card, Charts)
│   ├── hooks/                 # Custom React hooks (useIssueRiskSocket)
│   ├── services/              # Client-side API fetch layer and token management
│   ├── types/                 # TypeScript interfaces and data models
│   ├── next.config.ts         # Next.js configuration
│   └── package.json           # Frontend package dependencies and scripts
├── ml/                        # Machine Learning Pipeline & Artifacts
│   ├── data/                  # Local datasets, event stores (git-ignored)
│   ├── evaluation/            # Model performance comparison and metric scripts
│   ├── inference/             # Sentence-transformers and vector retrieval
│   ├── models/                # Serialized model binaries (.joblib)
│   ├── preprocessing/         # Raw changelog event rebuilders
│   └── training/              # XGBoost training and hyperparameter tuning
├── scripts/                   # CLI Administration and Pipeline Scripts
│   ├── build_embeddings_index.py # Builds Qdrant sentence embeddings
│   ├── generate_features.py      # Reconstructs events and generates snapshot features
│   ├── import_dataset.py         # Downloads Apache Jira dataset from kagglehub
│   └── load_processed_data.py    # Seeds PostgreSQL database from processed data
├── tests/                     # Automated Test Suites
│   ├── backend/               # Unit and API route tests (Auth, Endpoints)
│   ├── integration/           # E2E pipeline integration tests (Issue -> Predict -> WS)
│   ├── load/                  # Locust load test scenarios (locustfile.py)
│   ├── ml/                    # ML tests (Temporal leakage guards, shape invariants)
│   └── conftest.py            # Pytest fixtures, mock DB, and SQLite JSON compiler
├── .env.example               # Template for environment configuration
├── .gitignore                 # Comprehensive git exclusion rules
├── LICENSE                    # MIT Open-Source License
├── requirements.txt           # Python dependency manifest
└── README.md                  # Project overview and system documentation
```

---

## 8. Configuration & Hyperparameters

| Name | Description | Default Value | Type | Range / Options |
| :--- | :--- | :--- | :--- | :--- |
| `DATABASE_URL` | PostgreSQL connection DSN string | `postgresql://...` | String | Valid PostgreSQL URI |
| `REDIS_URL` | Redis instance connection URI | `redis://localhost:6379/0` | String | Valid Redis URI |
| `SECRET_KEY` | Symmetric key for signing JWT tokens | `*random*` | String | 32+ character string |
| `ALGORITHM` | Cryptographic algorithm for JWT encoding | `HS256` | String | `HS256`, `RS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Lifetime of issued authentication tokens | `240` | Integer | `15` to `1440` |
| `DELAY_PERCENTILE_THRESHOLD` | Percentile cutoff for defining `is_delayed = 1` | `75.0` | Float | `50.0` to `95.0` (110.65 days) |
| `XGB_CLASSIFIER_N_ESTIMATORS` | Maximum decision trees for XGBoost classifier | `300` | Integer | `50` to `1000` |
| `XGB_CLASSIFIER_MAX_DEPTH` | Maximum tree depth for risk classification | `6` | Integer | `3` to `12` |
| `XGB_CLASSIFIER_LEARNING_RATE`| Step size shrinkage to prevent overfitting | `0.05` | Float | `0.01` to `0.3` |
| `XGB_SCALE_POS_WEIGHT` | Balancing multiplier for minority delayed class | `7.32` | Float | Calculated dynamically ($N_{neg} / N_{pos}$) |
| `XGB_REGRESSOR_N_ESTIMATORS` | Maximum decision trees for regression model | `400` | Integer | `50` to `1000` |
| `XGB_REGRESSOR_MAX_DEPTH` | Maximum tree depth for remaining days regression | `5` | Integer | `3` to `10` |
| `EMBEDDING_MODEL_NAME` | Pretrained sentence transformer model for vector search | `all-MiniLM-L6-v2` | String | HuggingFace model identifier |
| `SIMILARITY_TOP_K` | Number of nearest neighbors to retrieve | `5` | Integer | `1` to `50` |
| `CACHE_TTL_PREDICTIONS` | Time-to-live for cached ML risk inferences in Redis | `3600` | Integer | `60` to `86400` seconds |
| `RATE_LIMIT_PER_MINUTE` | Maximum allowed API requests per IP in fixed window | `120` | Integer | `10` to `1000` |

---

## 9. Metrics & Evaluation

### Evaluation Methodology
All predictive models were evaluated using a strict **Chronological Hold-Out Test Split** (training on historical issues, testing on the most recent 15% future issues) to prevent temporal leakage.

| Metric | Description | Formula | Use Case in Handoff |
| :--- | :--- | :--- | :--- |
| **Recall (Sensitivity)** | Proportion of actual delayed issues correctly flagged | $\frac{TP}{TP + FN}$ | **Primary Target**: Catching $>93\%$ of at-risk tickets before SLA breach. |
| **F1 Score** | Harmonic mean of precision and recall | $2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$ | Balancing false alarms against missed SLA breaches under class imbalance. |
| **ROC-AUC** | Area under the Receiver Operating Characteristic curve | $\int_0^1 \text{TPR}(\text{FPR}^{-1}(t)) dt$ | Assessing global ranking ability across all risk thresholds ($0.6861$). |
| **MAE (Mean Absolute Error)**| Average magnitude of errors in days | $\frac{1}{n} \sum_{i=1}^n \|y_i - \hat{y}_i\|$ | Measuring remaining resolution time error ($36.17$ days). |
| **RMSE** | Square root of mean squared prediction errors | $\sqrt{\frac{1}{n} \sum_{i=1}^n (y_i - \hat{y}_i)^2}$ | Penalizing large forecast outliers heavily ($44.62$ days). |
| **Cosine Similarity** | Angular distance between issue embedding vectors | $\frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\| \|\mathbf{v}\|}$ | Ranking semantic relevance for historical similar issues. |
| **Latency (p50 / p95)** | Request round-trip execution duration | 50th / 95th Percentile | Benchmarking backend API throughput and caching speed. |

---

## 10. Resume Points & ATS Optimization

Use these pre-formatted, metrics-backed bullet points tailored for high ATS (Applicant Tracking System) parsing scores across Software Engineering, Backend, Full-Stack, and Machine Learning roles.

### Option 1: Full-Stack / Software Engineering Focus
```text
Handoff — Process Intelligence & SLA Risk Forecasting Platform
Next.js 16, TypeScript, FastAPI, PostgreSQL, Redis, Celery, WebSockets, Docker, Pytest

• Architected an end-to-end workflow risk platform ingesting 107,120+ historical Jira issues and reconstructing 199,998 event logs into an event-sourced audit timeline.
• Built high-performance asynchronous REST and WebSocket microservices using FastAPI and Next.js, serving live ML risk evaluations with <6ms auth middleware latency.
• Engineered a two-tier caching and distributed background processing layer using Redis and Celery, reducing heavy inference latency on repeated reads.
• Implemented stateless JWT authentication with Role-Based Access Control (RBAC) across 3 privilege tiers (Member, Manager, Admin) and protected endpoints with token-bucket rate limiting.
• Established a rigorous automated testing framework (Pytest, HTTPX, Locust) with in-memory SQLite isolation, achieving 100% pass rate across ML and API suites.
```

### Option 2: Machine Learning & MLOps Focus
```text
Handoff — ML-Driven Workflow Risk & Predictive Intelligence Engine
Python, XGBoost, TreeSHAP, Sentence-Transformers, Pandas, NumPy, Scikit-learn, PostgreSQL

• Designed an offline ML pipeline predicting ticket SLA-breach probability (0.6861 ROC-AUC, 93.8% Recall) and remaining resolution time (36.17 MAE) on heavily skewed time-to-resolve distributions.
• Developed a point-in-time snapshot generator enforcing zero temporal leakage across chronological train/val/test splits, validated via automated regression tests.
• Integrated TreeSHAP local interpretability layer to deconstruct model predictions into actionable root-cause factor attributions on the live frontend.
• Built a semantic search engine using pretrained Sentence-Transformers (all-MiniLM-L6-v2) to map ticket descriptions into dense vector embeddings for cosine similarity retrieval.
• Handled severe class imbalance via cost-sensitive learning (scale_pos_weight = 7.32), successfully capturing >93% of at-risk tickets before SLA threshold breaches.
```

### Option 3: Backend & Distributed Systems Focus
```text
Handoff — Distributed Workflow Intelligence & Real-Time Analytics Backend
FastAPI, Python 3.12, PostgreSQL, Redis, Celery, SQLAlchemy, Alembic, OAuth2/JWT

• Developed a scalable backend system processing 200k+ workflow events with normalized PostgreSQL schema, UUID primary keys, and indexed JSONB fields for flexible ML payloads.
• Created real-time push notification architecture using ASGI WebSockets and in-memory connection pooling, streaming risk reassessments to active clients without polling.
• Optimized complex workflow bottleneck aggregations across ticket transitions using Redis TTL caching and Alembic database version control.
• Conducted empirical load testing using Locust, benchmarking authentication middleware throughput, rate limiter resilience, and CPU-intensive bcrypt hashing algorithms.
```

### ATS Keywords & Core Competencies Matrix
| Category | ATS Keywords & Technical Proficiencies |
| :--- | :--- |
| **Languages** | Python 3.12, TypeScript, JavaScript (ES6+), SQL, HTML5/CSS3 |
| **Backend & Web** | FastAPI, Uvicorn, ASGI, RESTful APIs, WebSockets, Pydantic, OAuth2, JWT, RBAC, Middleware |
| **Frontend** | Next.js 16 (App Router), React 19, Tailwind CSS, Recharts, Responsive UI, Lucide Icons |
| **Databases & Cache** | PostgreSQL 16, SQLAlchemy 2.0 ORM, Alembic Migrations, Redis 7.0 (In-Memory Caching, Token Bucket) |
| **Asynchronous & Queues**| Celery, Event-Driven Architecture, Task Queues, Message Brokers, Background Workers |
| **Machine Learning / AI**| XGBoost, Gradient Boosting, TreeSHAP, Sentence-Transformers, Scikit-Learn, Pandas, NumPy, Vector Search, Cosine Similarity, Feature Engineering, Temporal Leakage Prevention |
| **Testing & Tooling** | Pytest, Test-Driven Development (TDD), Fixtures, Mocking, HTTPX, Locust (Load Testing), Git, GitHub |

---

## 11. Dependencies

### Core Backend & Web Framework
- **FastAPI** (`0.115.x`): High-performance ASGI REST and WebSocket API.
- **Uvicorn** (`0.30.x`): Lightning-fast ASGI web server.
- **Pydantic** (`2.8.x`): Strict data parsing, coercion, and validation.
- **python-multipart** (`0.0.32`): Form-data parsing for OAuth2 password authentication.
- **email-validator** (`2.3.x`): Robust email schema verification.

### Database, Caching & Asynchronous Tasks
- **SQLAlchemy** (`2.0.x`): Python SQL toolkit and Object-Relational Mapper.
- **Alembic** (`1.13.x`): Database schema migrations management.
- **psycopg2-binary** (`2.9.x`): PostgreSQL database adapter.
- **Redis** (`5.0.x`): High-throughput in-memory cache and key-value store.
- **Celery** (`5.3.x`): Distributed task queue for asynchronous background jobs.

### Machine Learning & Data Science
- **XGBoost** (`2.1.x`): Optimized distributed gradient boosting library.
- **scikit-learn** (`1.5.x`): Classical baselines, metrics, and data preprocessors.
- **SHAP** (`0.45.x`): TreeSHAP explainer for local feature attribution.
- **sentence-transformers** (`3.0.x`): Pretrained NLP dense text embedding models.
- **pandas** (`2.2.x`) & **numpy** (`1.26.x`): High-speed tabular data manipulation.
- **pyarrow** & **fastparquet**: High-performance Parquet format readers/writers.

### Security & Authentication
- **PyJWT** (`2.8.x`): JSON Web Token encoding, decoding, and expiration logic.
- **passlib[bcrypt]** (`1.7.x`): One-way password hashing using Blowfish cipher.

### Testing & Quality Assurance
- **pytest** (`9.1.x`) & **pytest-asyncio**: Automated testing framework.
- **httpx** (`0.28.x`): Asynchronous HTTP client for API integration tests.
- **Locust** (`2.46.x`): Python-native distributed user load testing framework.

### Frontend
- **Next.js** (`16.3.x`) & **React** (`19.x`): Production React framework with App Router.
- **Tailwind CSS** (`4.x`): Utility-first CSS styling and layout.
- **Recharts** (`2.15.x`): Composable visualization charting library.
- **Lucide React**: Clean, lightweight icon suite.

---

## 12. Contributing Guidelines

We welcome contributions from the open-source community. To ensure smooth collaboration:

1. **Fork the Repository**: Create your own branch from `main` (`git checkout -b feature/your-feature-name`).
2. **Follow Coding Standards**:
   - Python code must adhere to PEP 8 style standards (type hints encouraged).
   - TypeScript code must pass ESLint checks without errors (`npm run lint`).
3. **Add Tests**: Any new endpoint, feature transformation, or service must be accompanied by corresponding `pytest` cases under `tests/`.
4. **Guard Against Leakage**: When altering ML feature logic, verify that `tests/ml/test_features.py` passes to ensure no temporal leakage is introduced.
5. **Submit a Pull Request**: Provide a clear, detailed PR summary explaining the motivation, architectural changes, and verification steps.

---

## 13. License

This project is licensed under the **MIT License**. See the [LICENSE](LICENSE) file for complete details.

