from fastapi import APIRouter

from app.api.v1 import data, strategies, backtests, analytics, health

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(data.router, prefix="/data", tags=["data"])
api_router.include_router(strategies.router, prefix="/strategies", tags=["strategies"])
api_router.include_router(backtests.router, prefix="/backtests", tags=["backtests"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
