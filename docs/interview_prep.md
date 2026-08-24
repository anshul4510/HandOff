# Interview Preparation: 16 System Design Questions

This document answers the 16 core interview questions defined in the original project specification, grounded entirely in what was actually implemented and measured during the development of Handoff.

---

### Data Pipeline & Storage (Phases 1-3)

**1. How did you handle the raw Jira JSON data, and why did you restructure it into events?**
I used Pandas to extract the raw Apache Jira dataset (107,120 issues) via kagglehub. The raw dataset presented issues as static snapshots, which is useless for predicting *when* a bottleneck occurs. I flattened and reconstructed the changelogs into an event-sourced timeline (199,998 workflow events) tracking `previous_value` and `new_value`, mapping directly to the `issue_events` PostgreSQL table.

**2. What database did you choose for the backend, and why?**
I chose **PostgreSQL**. The relational structure perfectly models the 1-to-many relationship between issues and events. I leveraged PostgreSQL's `JSONB` columns heavily for storing flexible metadata (like SHAP contributing factors and model metrics) without requiring constant DDL migrations, blending relational rigidity with document-store flexibility.

**3. Explain the temporal leakage problem in feature engineering and how you prevented it.**
If a model training on an issue from Jan 1st accidentally sees features based on an event from Jan 5th, it will "cheat." I prevented this by enforcing a strict chronological split (grouping snapshots by `issue_first_seen`) and implementing a rigorous Python generator that yields features strictly where `event.timestamp <= snapshot.timestamp`. I validated this via an explicit `pytest` regression test.

**4. How did you manage dataset versioning or updates?**
I utilized the `kagglehub` caching mechanism for the raw data. In the PostgreSQL layer, the `model_versions` table explicitly tracks the `dataset_version` and `feature_version` alongside the generated weights, ensuring every prediction can trace back to the exact code state that produced it.

---

### Machine Learning (Phases 4-6)

**5. Why did you choose XGBoost over a simpler (Logistic Regression) or more complex (Deep Learning) model?**
My Phase 5 experiments proved XGBoost was the right middle ground. Linear models struggled with the heavily skewed, non-linear resolution time distribution (R² of -0.02), whereas XGBoost captured the tail effectively (R² of 0.02, dropping MAE by 2.5 days). Deep Learning would have been overkill for tabular, ~20-dimensional feature data.

**6. How did you define a "delayed" issue?**
I analyzed the historical resolution times and defined a hard threshold at the 75th percentile (**110.65 days**). Any issue taking longer was labeled `is_delayed = 1`. This safely defined the severe long-tail behavior we wanted to alert on.

**7. How do you explain the model's predictions to a non-technical user?**
I integrated the `shap` library to calculate SHAP values on the XGBoost classifier. The backend translates these into human-readable feature importances (e.g., "Time since creation") and surfaces them directly in the UI's risk panel.

**8. How does the similar-issue search work under the hood?**
I used the `sentence-transformers` library (`all-MiniLM-L6-v2`) to generate dense vector embeddings from the issue summaries. Instead of cramming these into Postgres, I stored them in a dedicated Qdrant vector index, mapping the Qdrant point IDs back to the PostgreSQL `issue_id`s for retrieval.

---

### Backend & API (Phases 7-9)

**9. Why FastAPI instead of Django or Flask?**
FastAPI's asynchronous nature (`async def`) and native Pydantic typing were crucial. I needed a backend that could seamlessly handle I/O-bound tasks (database queries) while leaning heavily on Dependency Injection for clean JWT auth roles without the monolithic overhead of Django.

**10. Walk me through the architecture of a single API request (e.g., getting an issue's risk score).**
A user requests `GET /api/issues/{id}/risk`. 
1. The `get_current_user` dependency intercepts the request, verifies the JWT, and ensures the user is a `MEMBER` or above.
2. The endpoint checks Redis. If a cached prediction for that exact issue state exists, it returns it instantly.
3. If not, the API queries Postgres for the issue's event history.
4. The inference service recalculates the features, runs the XGBoost `predict_proba()`, generates SHAP values, caches the result in Redis, saves it to PostgreSQL, and returns the payload.

**11. Where did you use caching, and what specific problem did it solve?**
I used Redis specifically for the `/risk` and `/analytics/bottlenecks` endpoints. XGBoost inference and SHAP calculation are computationally expensive; scanning the entire `issue_events` table for bottlenecks is database-heavy. Caching these avoids repeated CPU/I/O spikes.

**12. Why did you include Celery? What tasks are running in the background?**
I included Celery to offload tasks that would block the FastAPI event loop. Specifically, I set up the foundation for heavy aggregation jobs and bulk vector indexing to run entirely offline, communicating via the Redis message broker.

---

### Frontend & Real-Time (Phases 10-11)

**13. Why Next.js for the frontend?**
Next.js provides a robust React framework with excellent routing. It allowed me to rapidly scaffold the dashboard, issue lists, and detail pages while cleanly separating API fetching logic into a dedicated service layer.

**14. How did you implement WebSockets, and why didn't you just use polling?**
I implemented WebSockets specifically for pushing live ML predictions. I built an in-memory `ConnectionManager` mapping issue IDs to open sockets. When a background process updates an issue's risk, it broadcasts the payload instantly, triggering a CSS animation on the frontend. Polling would have hammered the API unnecessarily.

---

### Security, Testing, & Scaling (Phases 12-14)

**15. How is the API secured?**
I built a custom JWT layer relying on `passlib[bcrypt]` for password hashing. `RateLimitMiddleware` inherently protects the `/login` endpoint. Every API route uses a `RequireRole` dependency restricting access to `MEMBER`, `MANAGER`, or `ADMIN` roles.

**16. What is the biggest bottleneck in your system right now, and how would you fix it at 100x scale?**
The biggest bottleneck is the Analytics endpoints scanning the raw `issue_events` table in PostgreSQL. At 100x scale, Postgres would buckle under these aggregations. I would fix this by introducing a dedicated OLAP database (like ClickHouse) or using Celery to materialize these views overnight. Additionally, my in-memory WebSocket manager would need to be replaced with Redis Pub/Sub to support horizontal Uvicorn scaling.
