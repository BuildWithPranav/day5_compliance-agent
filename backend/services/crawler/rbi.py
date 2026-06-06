"""
ComplianceIQ — RBI Notifications Crawler
==========================================
Crawls the Reserve Bank of India notifications and circulars.
URL: https://www.rbi.org.in/scripts/BS_ViewbullType.aspx?Id=0
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional

from playwright.async_api import Page

from backend.services.crawler.base import BaseCrawler, CrawledDocument
from backend.utils.logging import logger


class RBICrawler(BaseCrawler):
    REGULATOR_CODE = "RBI"
    REGULATOR_NAME = "Reserve Bank of India"
    BASE_URL = "https://www.rbi.org.in"

    NOTIFICATIONS_URL = "https://www.rbi.org.in/scripts/BS_ViewBullType.aspx?Id=0"
    CIRCULARS_URL = "https://www.rbi.org.in/scripts/BS_ViewBullType.aspx?Id=32"

    async def fetch_document_list(self, page: Page) -> list[CrawledDocument]:
        """Navigate to RBI notifications page and extract documents."""
        documents: list[CrawledDocument] = []

        try:
            await page.goto(
                self.NOTIFICATIONS_URL,
                wait_until="domcontentloaded",
                timeout=60000,
            )
            await page.wait_for_selector(
                "table#bulltypetable, table.table, .content-box",
                timeout=30000,
            )

            # Extract links from the notifications table
            links = await page.query_selector_all("table a[href*='BS_View'], table a[href*='Notification']")
            logger.info(f"[RBI] Found {len(links)} notification links")

            for link in links[:50]:
                try:
                    title = (await link.inner_text()).strip()
                    if len(title) < 5:
                        continue

                    href = await link.get_attribute("href")
                    if href and not href.startswith("http"):
                        href = f"https://www.rbi.org.in{href}"

                    # Try to find the date from the parent row
                    parent_row = await link.evaluate_handle(
                        "el => el.closest('tr') || el.parentElement"
                    )
                    date_text = ""
                    if parent_row:
                        row_text = await parent_row.inner_text()  # type: ignore
                        date_text = self._extract_date_from_text(row_text)

                    published_date = self._parse_date(date_text) if date_text else None

                    doc_id = re.sub(r"[^a-zA-Z0-9]", "-", title)[:50]

                    doc = CrawledDocument(
                        title=title,
                        source_url=href or self.NOTIFICATIONS_URL,
                        regulator_code=self.REGULATOR_CODE,
                        source_document_id=f"RBI-{doc_id}",
                        published_date=published_date,
                        document_type="Notification",
                    )
                    documents.append(doc)

                except Exception as e:
                    logger.warning(f"[RBI] Failed to parse link: {e}")
                    continue

        except Exception as e:
            logger.error(f"[RBI] Failed to fetch document list: {e}")
            raise

        return documents

    async def fetch_document_content(
        self, page: Page, doc: CrawledDocument
    ) -> Optional[str]:
        """Fetch the full content of an RBI notification."""
        try:
            await page.goto(doc.source_url, wait_until="domcontentloaded", timeout=30000)

            # Look for the main content area
            content_selectors = [
                ".content-box-inner",
                "#content-box",
                ".main-content",
                "article",
                "#contentarea",
            ]
            for selector in content_selectors:
                content_el = await page.query_selector(selector)
                if content_el:
                    text = await content_el.inner_text()
                    if text.strip():
                        return text.strip()

            # Fallback: extract all paragraph text
            paragraphs = await page.query_selector_all("p, td.content")
            text_parts = []
            for p in paragraphs:
                p_text = (await p.inner_text()).strip()
                if len(p_text) > 20:
                    text_parts.append(p_text)

            return "\n\n".join(text_parts) if text_parts else None

        except Exception as e:
            logger.error(f"[RBI] Failed to fetch content for '{doc.title}': {e}")
            return None

    @staticmethod
    def _extract_date_from_text(text: str) -> str:
        """Extract date-like patterns from text."""
        pattern = r"\d{1,2}[\-\/]\d{1,2}[\-\/]\d{2,4}|\d{1,2}\s+\w{3,9}\s+\d{4}"
        matches = re.findall(pattern, text)
        return matches[0] if matches else ""

    @staticmethod
    def _parse_date(date_str: str) -> Optional[datetime]:
        """Parse date strings."""
        formats = [
            "%d %b %Y", "%d-%b-%Y", "%d/%m/%Y",
            "%B %d, %Y", "%d %B %Y", "%Y-%m-%d",
            "%d-%m-%Y", "%d/%m/%y",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        return None
