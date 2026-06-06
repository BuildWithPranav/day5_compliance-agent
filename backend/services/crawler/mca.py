"""
ComplianceIQ — MCA (Ministry of Corporate Affairs) Crawler
============================================================
Crawls MCA circulars and notifications.
URL: https://www.mca.gov.in/Ministry/notification.html
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional

from playwright.async_api import Page

from backend.services.crawler.base import BaseCrawler, CrawledDocument
from backend.utils.logging import logger


class MCACrawler(BaseCrawler):
    REGULATOR_CODE = "MCA"
    REGULATOR_NAME = "Ministry of Corporate Affairs"
    BASE_URL = "https://www.mca.gov.in"

    CIRCULARS_URL = "https://www.mca.gov.in/Ministry/notification.html"

    async def fetch_document_list(self, page: Page) -> list[CrawledDocument]:
        """Navigate to MCA circulars page."""
        documents: list[CrawledDocument] = []

        try:
            await page.goto(self.CIRCULARS_URL, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(3000)  # Wait for dynamic content

            # MCA uses various link patterns for circulars
            links = await page.query_selector_all(
                "a[href*='circular'], a[href*='notification'], "
                "table.table a, .list-group a, .content a"
            )
            logger.info(f"[MCA] Found {len(links)} potential document links")

            for link in links[:50]:
                try:
                    title = (await link.inner_text()).strip()
                    if len(title) < 10:
                        continue

                    href = await link.get_attribute("href")
                    if not href or href == "#" or href.startswith("javascript"):
                        continue
                    if not href.startswith("http"):
                        href = f"https://www.mca.gov.in{href}"

                    # Try to find date from surrounding context
                    parent = await link.evaluate_handle("el => el.closest('tr') || el.parentElement")
                    row_text = ""
                    try:
                        row_text = await parent.inner_text()  # type: ignore
                    except Exception:
                        pass

                    published_date = self._extract_date(row_text)
                    doc_id = re.sub(r"[^a-zA-Z0-9]", "-", title)[:50]

                    doc = CrawledDocument(
                        title=title,
                        source_url=href,
                        regulator_code=self.REGULATOR_CODE,
                        source_document_id=f"MCA-{doc_id}",
                        pdf_url=href if href.endswith(".pdf") else None,
                        published_date=published_date,
                        document_type="Circular",
                    )
                    documents.append(doc)

                except Exception as e:
                    logger.warning(f"[MCA] Failed to parse link: {e}")
                    continue

        except Exception as e:
            logger.error(f"[MCA] Failed to fetch document list: {e}")
            raise

        return documents

    async def fetch_document_content(
        self, page: Page, doc: CrawledDocument
    ) -> Optional[str]:
        """Fetch content for an MCA document."""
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
                ".content, .main-content, article, #contentarea"
            )
            if content_el:
                return (await content_el.inner_text()).strip()
            return None

        except Exception as e:
            logger.error(f"[MCA] Failed to fetch content for '{doc.title}': {e}")
            return None

    @staticmethod
    def _extract_date(text: str) -> Optional[datetime]:
        patterns = [
            r"(\d{1,2}[\-\/]\d{1,2}[\-\/]\d{2,4})",
            r"(\d{1,2}\s+\w{3,9}\s+\d{4})",
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                date_str = match.group(1)
                for fmt in ("%d-%m-%Y", "%d/%m/%Y", "%d %b %Y", "%d %B %Y", "%Y-%m-%d"):
                    try:
                        return datetime.strptime(date_str, fmt).replace(tzinfo=timezone.utc)
                    except ValueError:
                        continue
        return None
