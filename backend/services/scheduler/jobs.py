"""
ComplianceIQ — Scheduled Jobs
================================
APScheduler-based job definitions for:
- Periodic crawling (every 6 hours)
- Document processing (every 30 minutes)
- Notification dispatch (every 5 minutes)
- Deadline monitoring (every hour)
- Weekly digest generation
- Knowledge base reindexing (daily)
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

from backend.config import settings
from backend.utils.logging import logger

scheduler = AsyncIOScheduler(timezone="Asia/Kolkata")


async def job_crawl_regulators() -> None:
    """Crawl all enabled regulators for new documents."""
    logger.info("=" * 60)
    logger.info("SCHEDULED JOB: Crawling regulators")
    logger.info("=" * 60)
    try:
        from backend.services.crawler.manager import CrawlerManager
        manager = CrawlerManager()
        results = await manager.run_crawl()
        for r in results:
            logger.info(f"  {r.regulator}: {r.status} ({r.new_documents} new docs)")
    except Exception as e:
        logger.error(f"Crawl job failed: {e}")


async def job_process_documents() -> None:
    """Process all pending (raw) documents through the analysis pipeline."""
    logger.info("SCHEDULED JOB: Processing documents")
    try:
        from backend.services.processor.document_analyzer import DocumentAnalyzer
        from backend.services.processor.industry_mapper import IndustryMapper

        # Step 1: Analyze documents
        analyzer = DocumentAnalyzer()
        processed = await analyzer.process_pending_documents(limit=20)

        # Step 2: Map to clients and create alerts
        mapper = IndustryMapper()
        for doc in processed:
            clients = await mapper.map_document_to_clients(doc)
            await mapper.create_alerts_and_deadlines(doc, clients)

        logger.info(f"Processed {len(processed)} documents")
    except Exception as e:
        logger.error(f"Process job failed: {e}")


async def job_dispatch_notifications() -> None:
    """Send all pending notifications."""
    logger.info("SCHEDULED JOB: Dispatching notifications")
    try:
        from backend.services.notification.dispatcher import NotificationDispatcher
        dispatcher = NotificationDispatcher()
        count = await dispatcher.dispatch_pending_alerts()
        logger.info(f"Dispatched {count} notifications")
    except Exception as e:
        logger.error(f"Notification dispatch job failed: {e}")


async def job_update_deadline_statuses() -> None:
    """Update deadline statuses (upcoming → due_soon → overdue)."""
    logger.info("SCHEDULED JOB: Updating deadline statuses")
    try:
        from sqlalchemy import select, update
        from backend.database import async_session_factory
        from backend.models.deadline import Deadline, DeadlineStatus

        now = datetime.now(timezone.utc)

        async with async_session_factory() as session:
            # Mark overdue
            await session.execute(
                update(Deadline)
                .where(
                    Deadline.due_date < now,
                    Deadline.status.in_([DeadlineStatus.UPCOMING, DeadlineStatus.DUE_SOON]),
                    Deadline.is_completed == False,  # noqa: E712
                )
                .values(status=DeadlineStatus.OVERDUE)
            )

            # Mark due soon (within 7 days)
            seven_days = now + timedelta(days=7)
            await session.execute(
                update(Deadline)
                .where(
                    Deadline.due_date.between(now, seven_days),
                    Deadline.status == DeadlineStatus.UPCOMING,
                    Deadline.is_completed == False,  # noqa: E712
                )
                .values(status=DeadlineStatus.DUE_SOON)
            )

            await session.commit()

        logger.info("Deadline statuses updated")
    except Exception as e:
        logger.error(f"Deadline status update failed: {e}")


async def job_reindex_knowledge_base() -> None:
    """Re-index new documents into the vector store."""
    logger.info("SCHEDULED JOB: Reindexing knowledge base")
    try:
        from backend.services.rag.knowledge_base import ComplianceKnowledgeBase
        kb = ComplianceKnowledgeBase()
        count = await kb.index_processed_documents()
        logger.info(f"Indexed {count} new documents")
    except Exception as e:
        logger.error(f"Knowledge base reindex failed: {e}")


async def job_weekly_digest() -> None:
    """Generate and send weekly compliance digests."""
    logger.info("SCHEDULED JOB: Weekly digest generation")
    try:
        from backend.services.notification.email import EmailService
        from backend.services.notification.dispatcher import NotificationDispatcher
        from backend.database import async_session_factory
        from backend.models.client import Client
        from sqlalchemy import select

        email_service = EmailService()
        async with async_session_factory() as session:
            result = await session.execute(
                select(Client).where(Client.is_active == True)  # noqa: E712
            )
            clients = result.scalars().all()

            for client in clients:
                # Build digest data (simplified)
                digest_data = {
                    "compliance_score": client.compliance_score,
                    "alerts": [],
                    "deadlines": [],
                }
                await email_service.send_weekly_digest(
                    to_email=client.email,
                    client_name=client.name,
                    summary_data=digest_data,
                )

        logger.info(f"Weekly digests sent to {len(clients)} clients")
    except Exception as e:
        logger.error(f"Weekly digest job failed: {e}")


def setup_scheduler() -> None:
    """Configure and start the scheduler with all jobs."""

    # Crawl regulators every 6 hours
    scheduler.add_job(
        job_crawl_regulators,
        trigger=IntervalTrigger(hours=settings.CRAWL_INTERVAL_HOURS),
        id="crawl_regulators",
        name="Crawl Regulator Websites",
        replace_existing=True,
    )

    # Process documents every 30 minutes
    scheduler.add_job(
        job_process_documents,
        trigger=IntervalTrigger(minutes=30),
        id="process_documents",
        name="Process Pending Documents",
        replace_existing=True,
    )

    # Dispatch notifications every 5 minutes
    scheduler.add_job(
        job_dispatch_notifications,
        trigger=IntervalTrigger(minutes=5),
        id="dispatch_notifications",
        name="Dispatch Pending Notifications",
        replace_existing=True,
    )

    # Update deadline statuses every hour
    scheduler.add_job(
        job_update_deadline_statuses,
        trigger=IntervalTrigger(hours=1),
        id="update_deadlines",
        name="Update Deadline Statuses",
        replace_existing=True,
    )

    # Reindex knowledge base daily at 2 AM IST
    scheduler.add_job(
        job_reindex_knowledge_base,
        trigger=CronTrigger(hour=2, minute=0),
        id="reindex_kb",
        name="Reindex Knowledge Base",
        replace_existing=True,
    )

    # Weekly digest every Monday at 9 AM IST
    scheduler.add_job(
        job_weekly_digest,
        trigger=CronTrigger(day_of_week="mon", hour=9, minute=0),
        id="weekly_digest",
        name="Weekly Compliance Digest",
        replace_existing=True,
    )

    logger.info("Scheduler configured with 6 recurring jobs")


def start_scheduler() -> None:
    """Start the scheduler."""
    setup_scheduler()
    scheduler.start()
    logger.info("Scheduler started")


def stop_scheduler() -> None:
    """Gracefully stop the scheduler."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
