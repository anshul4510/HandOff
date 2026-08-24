# Handoff Architecture

## Database Schema (Phase 7)

The core persistence layer for Handoff is a PostgreSQL database. It stores issues, workflow events, machine learning predictions, and analytics data. The schema is highly normalized and relies heavily on PostgreSQL-specific features like `UUID` primary keys, `JSONB` for flexible data structures (like prediction contributing factors and event metadata), and Enums for strict type control on roles and statuses.

### ER Diagram

```mermaid
erDiagram
    projects ||--o{ issues : "contains"
    issues ||--o{ issue_events : "tracks"
    issues ||--o{ predictions : "has"
    issues ||--o{ alerts : "triggers"
    issues ||--o| issue_embeddings : "represented_by"
    model_versions ||--o{ predictions : "generates"

    users {
        uuid id PK
        string email UK
        string hashed_password
        enum role
        datetime created_at
    }

    projects {
        uuid id PK
        string key UK
        string name
        datetime created_at
    }

    issues {
        uuid id PK
        string external_issue_id UK
        uuid project_id FK
        string title
        text description
        string priority
        string issue_type
        string current_status
        string assignee
        datetime created_at
        datetime resolved_at
    }

    issue_events {
        uuid id PK
        uuid issue_id FK
        string event_type
        text previous_value
        text new_value
        datetime timestamp
        jsonb metadata_
    }

    workflow_stages {
        uuid id PK
        string name UK
        string category
    }

    model_versions {
        uuid id PK
        string model_name
        string version
        datetime training_date
        string dataset_version
        string feature_version
        jsonb metrics
    }

    predictions {
        uuid id PK
        uuid issue_id FK
        float risk_score
        enum risk_level
        float predicted_resolution_time
        jsonb contributing_factors
        uuid model_version_id FK
        datetime created_at
    }

    issue_embeddings {
        uuid id PK
        uuid issue_id FK
        string embedding_model_version
        string vector_store_id
        datetime updated_at
    }

    alerts {
        uuid id PK
        uuid issue_id FK
        string alert_type
        datetime triggered_at
        float threshold_value
        enum status
    }
```

### Design Decisions

1. **UUIDs for Primary Keys**: Selected to avoid auto-incrementing ID collision and enumeration attacks.
2. **PostgreSQL JSONB**: Used for `issue_events.metadata_`, `predictions.contributing_factors`, and `model_versions.metrics`. This allows the ML pipelines to evolve feature sets and metric reporting without requiring DDL schema migrations, while still supporting indexing and structured queries.
3. **Chronological Tracking**: The `issue_events` table explicitly tracks `previous_value` and `new_value`, mapping directly to Jira's changelog structure (processed in Phase 2). This is critical for computing workflow bottlenecks (Phase 21).
4. **Vector DB Loose Coupling**: The `issue_embeddings` table does *not* store vectors in PostgreSQL. Instead, it maintains a pointer (`vector_store_id`) to an external vector database (like Qdrant or FAISS). This allows the application to cleanly separate relational queries from semantic similarity searches.

## Caching and Background Processing (Phase 9)

To handle the latency of heavy machine learning inference and complex analytics, Handoff introduces **Redis** and **Celery**. 

### Redis Usage
Redis is employed strictly where computations are demonstrably expensive:
1. **Prediction Caching**: Endpoint `/api/issues/{id}/risk` relies heavily on reconstructing the issue event timeline and evaluating XGBoost models + SHAP explainers. Redis caches these results keyed by the issue ID and model version, drastically reducing inference cost on repeated hits.
2. **Analytics Caching**: Bottlenecks and resolution distributions scan the entire changelog (`issue_events`). These are cached with a short TTL (e.g., 1 hour) so dashboard loads remain instantaneous without stale data becoming a problem.
3. **Rate Limiting**: A fixed-window token bucket in Redis protects expensive ML endpoints (`/risk`) from exhaustion or abuse.

### Celery Usage
Celery (with Redis acting as both the message broker and result backend) handles genuinely asynchronous, non-interactive tasks:
1. **Data Pipeline execution**: Triggering dataset downloads, cleaning, and offline feature engineering (Phase 2/3 scripts).
2. **Vector Indexing**: Background processing for text embeddings.
3. **Scheduled Aggregations**: Precomputing analytics overnight or periodically.
By isolating these from the FastAPI request cycle, the core API remains responsive under heavy load.

## Real-Time Updates (Phase 11)

To demonstrate real-time process intelligence, Handoff implements targeted WebSocket updates, specifically focusing on **live delay-risk predictions**.

### Architecture
- **Connection Management**: A lightweight, in-memory `ConnectionManager` manages active WebSocket connections keyed by `issue_id`. By avoiding Redis Pub/Sub, the system remains simple and avoids unnecessary infrastructural dependencies for a single-instance deployment.
- **Trigger**: When an issue's risk is re-evaluated by the `inference.py` service (e.g., triggered by a Celery background job processing a new Jira webhook event), the new prediction is explicitly broadcast to any connected clients viewing that issue.
- **Frontend Fallback**: The React hook `useIssueRiskSocket` features exponential backoff reconnection. If the WebSocket server is entirely unreachable, the UI gracefully falls back to the static REST fetch performed on page load.
- **UI Feedback**: When a risk update arrives, the frontend transitions the risk panel's background color with an animated highlight, explicitly showing the real-time evaluation to the user.

## Authentication and Authorization (Phase 12)

Handoff implements a pragmatic, secure-by-default JSON Web Token (JWT) authentication strategy deliberately scoped to avoid enterprise bloat while providing real protection.

### Roles and Routing Map
- **`MEMBER`**: Grants read-only access to `/api/issues`, `/api/dashboard`, `/api/analytics`, and the WebSocket channels.
- **`MANAGER`**: Inherits `MEMBER`, plus grants access to issue creation (`POST /api/issues`) and model evaluation analytics (`/api/models`).
- **`ADMIN`**: Inherits `MANAGER`, plus grants access to trigger heavy backend Celery jobs (`/api/jobs`).

### Technical Details
- **Password Storage**: `passlib[bcrypt]` is used for hashing passwords. No plaintext storage.
- **JWT Lifecycles**: The `/api/auth/login` endpoint issues stateless access tokens valid for 4 hours.
- **WebSocket Auth**: WebSockets authenticate the initial handshake via a `?token=` query parameter because native browser WebSocket APIs do not support appending custom HTTP headers.
- **Brute Force Protection**: The `RateLimitMiddleware` inherently protects the `/api/auth/login` endpoint alongside the main API.
