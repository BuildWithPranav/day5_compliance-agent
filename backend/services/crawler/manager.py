"""
ComplianceIQ — Crawler Manager
================================
Orchestrates all regulator crawlers, manages the crawl lifecycle,
stores results in the database, and triggers downstream processing.
"""

from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import settings
from backend.database import async_session_factory
from backend.models.document import Document, DocumentHistory, DocumentStatus
from backend.models.regulator import Regulator
from backend.schemas.crawl import CrawlStatus
from backend.services.crawler.base import BaseCrawler, CrawlResult, CrawledDocument
from backend.services.crawler.sebi import SEBICrawler
from backend.services.crawler.rbi import RBICrawler
from backend.services.crawler.mca import MCACrawler
from backend.services.crawler.gst import GSTCrawler
from backend.services.crawler.irdai import IRDAICrawler
from backend.utils.logging import logger

# ── Crawler Registry ──
CRAWLERS: dict[str, type[BaseCrawler]] = {
    "SEBI": SEBICrawler,
    "RBI": RBICrawler,
    "MCA": MCACrawler,
    "GST": GSTCrawler,
    "IRDAI": IRDAICrawler,
}


class CrawlerManager:
    """
    Manages the lifecycle of all regulator crawlers.
    - Runs crawls in parallel where possible
    - Stores discovered documents in the database
    - Detects changes via content hashing
    - Triggers document processing pipeline
    """

    def __init__(self) -> None:
        self.results: list[CrawlResult] = []

    async def run_crawl(
        self,
        regulator_codes: Optional[list[str]] = None,
        force: bool = False,
    ) -> list[CrawlStatus]:
        """
        Run crawls for specified regulators (or all enabled ones).
        Returns structured results for each regulator.
        """
        codes = regulator_codes or list(CRAWLERS.keys())
        statuses: list[CrawlStatus] = []

        # Run crawlers concurrently (with semaphore for rate limiting)
        semaphore = asyncio.Semaphore(3)  # Max 3 concurrent crawlers

        async def _run_with_semaphore(code: str) -> CrawlStatus:
            async with semaphore:
                return await self._crawl_single(code, force)

        tasks = [_run_with_semaphore(code) for code in codes if code in CRAWLERS]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Crawl task failed: {result}")
                statuses.append(CrawlStatus(
                    regulator="unknown",
                    status="failed",
                    documents_found=0,
                    new_documents=0,
                    updated_documents=0,
                    errors=[str(result)],
                    duration_seconds=0.0,
                ))
            else:
                statuses.append(result)

        return statuses

    async def _crawl_single(self, regulator_code: str, force: bool = False) -> CrawlStatus:
        """Run a single regulator crawler and store results."""
        crawler_class = CRAWLERS.get(regulator_code)
        if not crawler_class:
            return CrawlStatus(
                regulator=regulator_code,
                status="skipped",
                documents_found=0,
                new_documents=0,
                updated_documents=0,
                errors=[f"No crawler for {regulator_code}"],
                duration_seconds=0.0,
            )

        # Check if crawl is due
        if not force:
            should_crawl = await self._should_crawl(regulator_code)
            if not should_crawl:
                return CrawlStatus(
                    regulator=regulator_code,
                    status="skipped",
                    documents_found=0,
                    new_documents=0,
                    updated_documents=0,
                    errors=[],
                    duration_seconds=0.0,
                )

        crawler = crawler_class(
            headless=True,
            timeout=settings.CRAWL_TIMEOUT_SECONDS,
        )

        try:
            result = await crawler.crawl()
        except Exception as e:
            logger.error(f"[{regulator_code}] Crawl exception: {e}")
            return CrawlStatus(
                regulator=regulator_code,
                status="failed",
                documents_found=0,
                new_documents=0,
                updated_documents=0,
                errors=[str(e)],
                duration_seconds=0.0,
            )

        # Store results in database
        await self._store_results(result)

        # Update regulator last_crawled_at
        await self._update_regulator_timestamp(regulator_code)

        return CrawlStatus(
            regulator=regulator_code,
            status="completed",
            documents_found=result.documents_found,
            new_documents=len(result.new_documents),
            updated_documents=len(result.updated_documents),
            errors=result.errors,
            duration_seconds=result.duration_seconds,
        )

    async def _store_results(self, result: CrawlResult) -> None:
        """Store crawled documents in the database."""
        async with async_session_factory() as session:
            for doc_data in result.new_documents:
                try:
                    # Check if document already exists
                    existing = await session.execute(
                        select(Document).where(
                            Document.source_document_id == doc_data.source_document_id
                        )
                    )
                    existing_doc = existing.scalar_one_or_none()

                    if existing_doc:
                        # Check if content changed
                        if (
                            doc_data.content_hash
                            and existing_doc.raw_text
                            and doc_data.content_hash != existing_doc.raw_text
                        ):
                            # Create history record
                            history = DocumentHistory(
                                document_id=existing_doc.id,
                                version=existing_doc.version,
                                previous_raw_text=existing_doc.raw_text,
                                new_raw_text=doc_data.raw_text,
                                diff_summary="Content updated",
                            )
                            session.add(history)

                            # Update document
                            existing_doc.raw_text = doc_data.raw_text
                            existing_doc.title = doc_data.title
                            existing_doc.version += 1
                            existing_doc.status = DocumentStatus.RAW
                            result.updated_documents.append(doc_data)

                    else:
                        # Create new document
                        regulator_result = await session.execute(
                            select(Regulator).where(Regulator.code == result.regulator_code)
                        )
                        regulator = regulator_result.scalar_one_or_none()

                        if not regulator:
                            logger.warning(
                                f"Regulator {result.regulator_code} not found in DB, skipping"
                            )
                            continue

                        new_doc = Document(
                            regulator_id=regulator.id,
                            title=doc_data.title,
                            source_url=doc_data.source_url,
                            source_document_id=doc_data.source_document_id,
                            pdf_url=doc_data.pdf_url,
                            pdf_path=doc_data.pdf_path,
                            raw_text=doc_data.raw_text,
                            status=DocumentStatus.RAW,
                            published_date=doc_data.published_date,
                            document_number=doc_data.document_number,
                            document_type=doc_data.document_type,
                        )
                        session.add(new_doc)
                        logger.info(
                            f"[{result.regulator_code}] Stored new document: {doc_data.title[:60]}"
                        )

                except Exception as e:
                    logger.error(
                        f"[{result.regulator_code}] Failed to store document "
                        f"'{doc_data.title[:40]}': {e}"
                    )
                    continue

            await session.commit()

    async def _should_crawl(self, regulator_code: str) -> bool:
        """Check if enough time has passed since the last crawl."""
        async with async_session_factory() as session:
            result = await session.execute(
                select(Regulator).where(
                    Regulator.code == regulator_code,
                    Regulator.crawl_enabled == True,  # noqa: E712
                )
            )
            regulator = result.scalar_one_or_none()

            if not regulator:
                return False

            if not regulator.last_crawled_at:
                return True

            hours_since = (
                datetime.now(timezone.utc) - regulator.last_crawled_at
            ).total_seconds() / 3600

            return hours_since >= regulator.crawl_frequency_hours

    async def _update_regulator_timestamp(self, regulator_code: str) -> None:
        """Update the last_crawled_at timestamp for a regulator."""
        async with async_session_factory() as session:
            result = await session.execute(
                select(Regulator).where(Regulator.code == regulator_code)
            )
            regulator = result.scalar_one_or_none()
            if regulator:
                regulator.last_crawled_at = datetime.now(timezone.utc)
                await session.commit()
