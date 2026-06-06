"""
ComplianceIQ — GST Updates Crawler
====================================
Crawls GST Council decisions and CBIC notifications.
URL: https://www.gst.gov.in/ and https://cbic-gst.gov.in/
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional

from playwright.async_api import Page

from backend.services.crawler.base import BaseCrawler, CrawledDocument
from backend.utils.logging import logger


class GSTCrawler(BaseCrawler):
    REGULATOR_CODE = "GST"
    REGULATOR_NAME = "Goods and Services Tax (GST/CBIC)"
    BASE_URL = "https://cbic-gst.gov.in"

    NOTIFICATIONS_URL = "https://cbic-gst.gov.in/gst-goods-services-tax-law.html"
    CIRCULARS_URL = "https://cbic-gst.gov.in/gst-circulars.html"

    async def fetch_document_list(self, page: Page) -> list[CrawledDocument]:
        """Navigate to GST/CBIC notifications page."""
        documents: list[CrawledDocument] = []

        try:
            await page.goto(self.CIRCULARS_URL, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(3000)

            links = await page.query_selector_all(
                "table a, .content a, a[href*='pdf'], .list-group-item"
            )
            logger.info(f"[GST] Found {len(links)} potential document links")

            for link in links[:50]:
                try:
                    title = (await link.inner_text()).strip()
                    if len(title) < 10:
                        continue

                    href = await link.get_attribute("href")
                    if not href or href == "#":
                        continue
                    if not href.startswith("http"):
                        href = f"https://cbic-gst.gov.in{href}"

                    doc_id = re.sub(r"[^a-zA-Z0-9]", "-", title)[:50]

                    doc = CrawledDocument(
                        title=title,
                        source_url=href,
                        regulator_code=self.REGULATOR_CODE,
                        source_document_id=f"GST-{doc_id}",
                        pdf_url=href if href.endswith(".pdf") else None,
                        document_type="Circular",
                    )
                    documents.append(doc)

                except Exception as e:
                    logger.warning(f"[GST] Failed to parse link: {e}")
                    continue

        except Exception as e:
            logger.error(f"[GST] Failed to fetch document list: {e}")
            raise

        return documents

    async def fetch_document_content(
        self, page: Page, doc: CrawledDocument
    ) -> Optional[str]:
        """Fetch content for a GST document."""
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
            logger.error(f"[GST] Failed to fetch content for '{doc.title}': {e}")
            return None
