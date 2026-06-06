"""
ComplianceIQ — IRDAI Crawler
==============================
Crawls Insurance Regulatory and Development Authority of India circulars.
URL: https://www.irdai.gov.in/
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional

from playwright.async_api import Page

from backend.services.crawler.base import BaseCrawler, CrawledDocument
from backend.utils.logging import logger


class IRDAICrawler(BaseCrawler):
    REGULATOR_CODE = "IRDAI"
    REGULATOR_NAME = "Insurance Regulatory and Development Authority of India"
    BASE_URL = "https://www.irdai.gov.in"

    CIRCULARS_URL = "https://www.irdai.gov.in/document-detail?documentIdList="

    async def fetch_document_list(self, page: Page) -> list[CrawledDocument]:
        """Navigate to IRDAI circulars page."""
        documents: list[CrawledDocument] = []

        try:
            await page.goto(
                f"{self.BASE_URL}/en/home",
                wait_until="domcontentloaded",
                timeout=60000,
            )
            await page.wait_for_timeout(3000)

            links = await page.query_selector_all(
                "a[href*='circular'], a[href*='notification'], "
                ".document-list a, table a"
            )
            logger.info(f"[IRDAI] Found {len(links)} potential document links")

            for link in links[:50]:
                try:
                    title = (await link.inner_text()).strip()
                    if len(title) < 10:
                        continue

                    href = await link.get_attribute("href")
                    if not href or href == "#":
                        continue
                    if not href.startswith("http"):
                        href = f"{self.BASE_URL}{href}"

                    doc_id = re.sub(r"[^a-zA-Z0-9]", "-", title)[:50]

                    doc = CrawledDocument(
                        title=title,
                        source_url=href,
                        regulator_code=self.REGULATOR_CODE,
                        source_document_id=f"IRDAI-{doc_id}",
                        pdf_url=href if href.endswith(".pdf") else None,
                        document_type="Circular",
                    )
                    documents.append(doc)

                except Exception as e:
                    logger.warning(f"[IRDAI] Failed to parse link: {e}")
                    continue

        except Exception as e:
            logger.error(f"[IRDAI] Failed to fetch document list: {e}")
            raise

        return documents

    async def fetch_document_content(
        self, page: Page, doc: CrawledDocument
    ) -> Optional[str]:
        """Fetch content for an IRDAI document."""
        try:
            if doc.pdf_url:
                from backend.utils.pdf import save_and_extract_pdf
                result = await save_and_extract_pdf(doc.pdf_url)
                if result["success"]:
                    doc.pdf_path = result["path"]
                    return result["text"]
                return None

            await page.goto(doc.source_url, wait_until="domcontentloaded", timeout=30000)
            content_el = await page.query_selector(
                ".content, .main-content, article, .field-item"
            )
            if content_el:
                return (await content_el.inner_text()).strip()
            return None

        except Exception as e:
            logger.error(f"[IRDAI] Failed to fetch content for '{doc.title}': {e}")
            return None
