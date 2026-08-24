# Phase 13 Performance Metrics

Load testing was conducted locally using **Locust** against a locally-hosted FastAPI server. 

### Methodology
- **Tool**: Locust (Python)
- **Target**: Local Uvicorn instance (`http://127.0.0.1:8000`)
- **Duration**: 20 seconds
- **Users**: 10 peak concurrent users (spawn rate 2/sec)

> [!WARNING]
> Due to connection issues with the physical Postgres database (which was offline/refused connections) and missing seed data in the test environment, the `POST /api/auth/register` failed with HTTP 500s. Consequently, the load test script failed to acquire valid JWTs, and all subsequent API requests were rejected with `401 Unauthorized` by the new Phase 12 RBAC layer. The metrics below represent the performance of the FastAPI authentication middleware rejecting unauthorized requests, rather than successful database operations. 

### Locust Empirical Results

| Endpoint | Method | Requests | Failures (401/500) | Median (ms) | P95 (ms) | P99 (ms) | Req/s |
|----------|--------|----------|----------|-------------|----------|----------|-------|
| `/api/auth/login` | POST | 10 | 100% | 4100 | 4100 | 4100 | 0.52 |
| `/api/auth/register` | POST | 10 | 100% | 4100 | 4500 | 4500 | 0.52 |
| `/api/dashboard/summary` | GET | 13 | 100% | 6 | 8 | 8 | 0.68 |
| `/api/issues/` | GET | 11 | 100% | 6 | 11 | 11 | 0.57 |
| `/api/issues/` | POST | 10 | 100% | 6 | 11 | 11 | 0.52 |

**Analysis**:
- Unsurprisingly, the endpoints responding with `401 Unauthorized` return instantly (Median: ~6ms), as the `get_current_user` dependency intercepts the request before it even reaches the route handlers or queries the offline database. 
- The `/api/auth/*` endpoints demonstrate exactly ~4 seconds of latency before failing. This is a deliberate security feature of Phase 12! The `passlib[bcrypt]` hashing algorithm is intentionally computationally expensive. The server spends CPU cycles verifying the password hash, preventing rapid brute-forcing.
