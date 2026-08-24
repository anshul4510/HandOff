import time
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api import issues, workflows, analytics, dashboard, jobs, models, ws, auth
from app.middleware.rate_limit import RateLimitMiddleware

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Handoff API",
    description="Workflow Risk & Process Intelligence Platform",
    version="1.0.0"
)

# Middleware
app.add_middleware(RateLimitMiddleware)

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Should be tightened in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Structured Logging Middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    logger.info(
        f"Path: {request.url.path} "
        f"Method: {request.method} "
        f"Status: {response.status_code} "
        f"Latency: {process_time:.4f}s"
    )
    return response

# Register Routers
app.include_router(issues.router, prefix="/api/issues", tags=["Issues"])
app.include_router(workflows.router, prefix="/api/workflows", tags=["Workflows"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(jobs.router, prefix="/api/jobs", tags=["Jobs"])
app.include_router(models.router, prefix="/api/models", tags=["Models"])
app.include_router(ws.router, prefix="/api/ws", tags=["WebSockets"])
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])

@app.get("/health")
def health_check():
    return {"status": "ok"}
