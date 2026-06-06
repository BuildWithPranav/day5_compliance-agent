"""
ComplianceIQ — API Router
===========================
Aggregates all endpoint routers into a single API router.
"""

from fastapi import APIRouter

from backend.api.endpoints.auth import router as auth_router
from backend.api.endpoints.crawl import router as crawl_router
from backend.api.endpoints.documents import router as documents_router
from backend.api.endpoints.alerts import router as alerts_router
from backend.api.endpoints.deadlines import router as deadlines_router
from backend.api.endpoints.clients import router as clients_router
from backend.api.endpoints.query import router as query_router
from backend.api.endpoints.dashboard import router as dashboard_router

api_router = APIRouter(prefix="/api")

api_router.include_router(auth_router)
api_router.include_router(crawl_router)
api_router.include_router(documents_router)
api_router.include_router(alerts_router)
api_router.include_router(deadlines_router)
api_router.include_router(clients_router)
api_router.include_router(query_router)
api_router.include_router(dashboard_router)
