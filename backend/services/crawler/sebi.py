"""
ComplianceIQ — SEBI Circulars Crawler
=======================================
Crawls the SEBI (Securities and Exchange Board of India) circulars page.
URL: https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecogniseFes=yes&doRecogniseFesInt=Cde&doRecogniseFesId=19559&doRecogniseFesDep=Cde&doRecogniseFesDepInt=&doRecogniseFesDepId=&searchYear=&searchMonth=&searchDate=&sector=&category=&subCategory=&expT=&fromDate=&toDate=&department=&sector=&category=&subCategory=&searchYear=&searchMonth=&searchDate=

Simplified endpoint: https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecogniseFes=yes&doRecogniseFesId=19559
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional

from playwright.async_api import Page

from backend.services.crawler.base import BaseCrawler, CrawledDocument
from backend.utils.logging import logger


class SEBICrawler(BaseCrawler):
    REGULATOR_CODE = "SEBI"
    REGULATOR_NAME = "Securities and Exchange Board of India"
    BASE_URL = "https://www.sebi.gov.in/sebiweb/other/OtherAction.do"

    # Circulars listing page
    CIRCULARS_URL = (
        "https://www.sebi.gov.in/sebiweb/other/OtherAction.do?"
        "doRecogniseFes=yes&doRecogniseFesId=19559"
    )

    async def fetch_document_list(self, page: Page) -> list[CrawledDocument]:
        """Navigate to SEBI circulars page and extract the document list."""
        documents: list[CrawledDocument] = []

        try:
            await page.goto(self.CIRCULARS_URL, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_selector("table.table-condensed", timeout=30000)

            # Extract rows from the circulars table
            rows = await page.query_selector_all("table.table-condensed tbody tr")
            logger.info(f"[SEBI] Found {len(rows)} rows in circulars table")

            for row in rows[:50]:  # Process latest 50 circulars
                try:
                    cells = await row.query_selector_all("td")
                    if len(cells) < 3:
                        continue

                    # Extract title and link
                    link_element = await cells[1].query_selector("a")
                    if not link_element:
                        continue

                    title = (await link_element.inner_text()).strip()
                    href = await link_element.get_attribute("href")
                    if href and not href.startswith("http"):
                        href = f"https://www.sebi.gov.in{href}"

                    # Extract date
                    date_text = (await cells[2].inner_text()).strip()
                    published_date = self._parse_date(date_text)

                    # Extract circular number
                    number_text = (await cells[0].inner_text()).strip()

                    doc = CrawledDocument(
                        title=title,
                        source_url=href or self.CIRCULARS_URL,
                        regulator_code=self.REGULATOR_CODE,
                        source_document_id=f"SEBI-{number_text}",
                        pdf_url=href if href and href.endswith(".pdf") else None,
                        published_date=published_date,
                        document_number=number_text,
                        document_type="Circular",
                    )
                    documents.append(doc)

                except Exception as e:
                    logger.warning(f"[SEBI] Failed to parse row: {e}")
                    continue

        except Exception as e:
            logger.error(f"[SEBI] Failed to fetch document list: {e}")
            raise

        return documents

    async def fetch_document_content(
        self, page: Page, doc: CrawledDocument
    ) -> Optional[str]:
        """Fetch the full content of a SEBI document."""
        try:
            if doc.pdf_url and doc.pdf_url.endswith(".pdf"):
                # For PDF documents, download and extract text
                from backend.utils.pdf import save_and_extract_pdf

                result = await save_and_extract_pdf(doc.pdf_url)
                if result["success"]:
                    doc.pdf_path = result["path"]
                    return result["text"]
                return None

            # For HTML pages, navigate and extract text
            await page.goto(doc.source_url, wait_until="domcontentloaded", timeout=30000)
            content_div = await page.query_selector(".content-area, .main-content, article")
            if content_div:
                text = await content_div.inner_text()
                return text.strip()

            return None

        except Exception as e:
            logger.error(f"[SEBI] Failed to fetch content for '{doc.title}': {e}")
            return None

    @staticmethod
    def _parse_date(date_str: str) -> Optional[datetime]:
        """Parse date strings in various Indian formats."""
        formats = [
            "%d %b %Y", "%d-%b-%Y", "%d/%m/%Y",
            "%B %d, %Y", "%d %B %Y", "%Y-%m-%d",
        ]
        date_str = date_str.strip()
        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        return None
