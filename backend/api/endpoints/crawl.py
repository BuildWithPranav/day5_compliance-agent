"""
ComplianceIQ — Crawl Endpoints
================================
"""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from backend.schemas.crawl import CrawlRequest, CrawlStatus
from backend.utils.logging import logger

router = APIRouter(prefix="/crawl", tags=["Crawler"])


@router.post("/run", response_model=list[CrawlStatus])
async def run_crawl(
    request: CrawlRequest = CrawlRequest(),
    background_tasks: BackgroundTasks = None,
) -> list[CrawlStatus]:
    """Trigger a crawl of regulator websites."""
    from backend.services.crawler.manager import CrawlerManager

    manager = CrawlerManager()
    results = await manager.run_crawl(
        regulator_codes=request.regulator_codes,
        force=request.force,
    )
    return results


@router.post("/trigger", status_code=202)
async def trigger_background_crawl(
    request: CrawlRequest = CrawlRequest(),
    background_tasks: BackgroundTasks = None,
) -> dict:
    """Trigger a background crawl (non-blocking)."""
    from backend.services.crawler.manager import CrawlerManager

    async def _run():
        manager = CrawlerManager()
        await manager.run_crawl(
            regulator_codes=request.regulator_codes,
            force=request.force,
        )

    background_tasks.add_task(_run)
    return {"status": "started", "message": "Crawl started in background"}
