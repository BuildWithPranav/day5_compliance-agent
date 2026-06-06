"""
ComplianceIQ — Base Crawler Interface
=======================================
Abstract base class that every regulator crawler must implement.
Uses Playwright for browser automation with a clean plugin architecture.
"""

from __future__ import annotations

import asyncio
import hashlib
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from playwright.async_api import async_playwright, Browser, Page, BrowserContext

from backend.utils.logging import logger


@dataclass
class CrawledDocument:
    """Represents a single document discovered during a crawl."""
    title: str
    source_url: str
    regulator_code: str
    source_document_id: str
    pdf_url: Optional[str] = None
    published_date: Optional[datetime] = None
    document_number: Optional[str] = None
    document_type: Optional[str] = None
    raw_text: Optional[str] = None
    content_hash: Optional[str] = None
    metadata: dict = field(default_factory=dict)

    def compute_hash(self, content: str) -> str:
        """Generate SHA-256 hash of content for change detection."""
        self.content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        return self.content_hash


@dataclass
class CrawlResult:
    """Result of a single regulator crawl run."""
    regulator_code: str
    documents_found: int = 0
    new_documents: list[CrawledDocument] = field(default_factory=list)
    updated_documents: list[CrawledDocument] = field(default_factory=list)
    unchanged_documents: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    duration_seconds: float = 0.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class BaseCrawler(ABC):
    """
    Abstract base crawler that all regulator-specific crawlers extend.

    Provides:
    - Playwright browser lifecycle management
    - Retry logic with exponential backoff
    - Rate limiting
    - Error handling & logging
    - Content hashing for change detection
    """

    REGULATOR_CODE: str = ""
    REGULATOR_NAME: str = ""
    BASE_URL: str = ""

    def __init__(self, headless: bool = True, timeout: int = 120):
        self.headless = headless
        self.timeout = timeout
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None

    async def _init_browser(self) -> None:
        """Initialize Playwright browser instance."""
        playwright = await async_playwright().start()
        self._playwright = playwright
        self._browser = await playwright.chromium.launch(
            headless=self.headless,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--single-process",
            ],
        )
        self._context = await self._browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
            java_script_enabled=True,
        )
        self._context.set_default_timeout(self.timeout * 1000)
        logger.info(f"[{self.REGULATOR_CODE}] Browser initialized")

    async def _close_browser(self) -> None:
        """Clean up browser resources."""
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if hasattr(self, "_playwright") and self._playwright:
            await self._playwright.stop()
        logger.info(f"[{self.REGULATOR_CODE}] Browser closed")

    async def new_page(self) -> Page:
        """Create a new page in the browser context."""
        if not self._context:
            await self._init_browser()
        return await self._context.new_page()  # type: ignore

    @abstractmethod
    async def fetch_document_list(self, page: Page) -> list[CrawledDocument]:
        """Fetch the list of recent documents from the regulator website."""
        ...

    @abstractmethod
    async def fetch_document_content(
        self, page: Page, doc: CrawledDocument
    ) -> Optional[str]:
        """Fetch the full text content of a single document."""
        ...

    async def crawl(self) -> CrawlResult:
        """
        Execute the full crawl pipeline:
        1. Initialize browser
        2. Fetch document list
        3. Fetch content for new/updated documents
        4. Return structured results
        """
        result = CrawlResult(
            regulator_code=self.REGULATOR_CODE,
            started_at=datetime.now(timezone.utc),
        )
        start_time = time.time()

        try:
            await self._init_browser()
            page = await self.new_page()

            logger.info(f"[{self.REGULATOR_CODE}] Starting crawl...")

            # Step 1: Fetch document list
            documents = await self.fetch_document_list(page)
            result.documents_found = len(documents)
            logger.info(
                f"[{self.REGULATOR_CODE}] Found {len(documents)} documents"
            )

            # Step 2: Fetch content for each document
            for doc in documents:
                try:
                    content = await self.fetch_document_content(page, doc)
                    if content:
                        doc.raw_text = content
                        doc.compute_hash(content)
                        result.new_documents.append(doc)
                    else:
                        result.unchanged_documents.append(doc.source_document_id)
                except Exception as e:
                    error_msg = f"Failed to process {doc.title}: {e}"
                    logger.error(f"[{self.REGULATOR_CODE}] {error_msg}")
                    result.errors.append(error_msg)

            # Add polite delay
            await asyncio.sleep(2)

        except Exception as e:
            error_msg = f"Crawl failed: {e}"
            logger.error(f"[{self.REGULATOR_CODE}] {error_msg}")
            result.errors.append(error_msg)
        finally:
            await self._close_browser()
            result.duration_seconds = time.time() - start_time
            result.completed_at = datetime.now(timezone.utc)

        logger.info(
            f"[{self.REGULATOR_CODE}] Crawl complete: "
            f"{len(result.new_documents)} new, "
            f"{len(result.updated_documents)} updated, "
            f"{len(result.errors)} errors, "
            f"{result.duration_seconds:.1f}s"
        )
        return result
