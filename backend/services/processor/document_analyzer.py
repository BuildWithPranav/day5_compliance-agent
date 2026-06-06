"""
ComplianceIQ — Document Analyzer Service
==========================================
Uses Claude Sonnet to analyze regulatory documents and extract
structured compliance intelligence.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional

import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from backend.config import settings
from backend.models.document import Document, DocumentStatus, SeverityLevel
from backend.schemas.document import DocumentAnalysisResult
from backend.services.processor.prompt_templates import (
    DOCUMENT_ANALYSIS_SYSTEM_PROMPT,
    DOCUMENT_ANALYSIS_USER_PROMPT,
)
from backend.utils.logging import logger


class DocumentAnalyzer:
    """
    Analyzes regulatory documents using Claude Sonnet.
    Extracts summaries, deadlines, severity, action items, and industry mappings.
    """

    def __init__(self) -> None:
        self.client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = settings.LLM_MODEL
        self.max_tokens = settings.LLM_MAX_TOKENS
        self.temperature = settings.LLM_TEMPERATURE

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((anthropic.APIConnectionError, anthropic.RateLimitError)),
    )
    async def _call_claude(self, system_prompt: str, user_prompt: str) -> str:
        """Make a call to Claude with retry logic."""
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return response.content[0].text

    async def analyze_document(self, document: Document) -> Optional[DocumentAnalysisResult]:
        """
        Analyze a regulatory document and extract structured intelligence.

        Args:
            document: The Document ORM object with raw_text populated.

        Returns:
            DocumentAnalysisResult with extracted fields, or None on failure.
        """
        if not document.raw_text:
            logger.warning(f"Document {document.id} has no raw_text, skipping analysis")
            return None

        # Truncate content to fit within context window
        content = document.raw_text[:15000]  # Leave room for prompt

        regulator_name = document.regulator.code if document.regulator else "Unknown"

        user_prompt = DOCUMENT_ANALYSIS_USER_PROMPT.format(
            regulator=regulator_name,
            doc_number=document.document_number or "N/A",
            published_date=document.published_date or "N/A",
            doc_type=document.document_type or "N/A",
            content=content,
        )

        try:
            logger.info(f"Analyzing document: {document.title[:60]}...")
            response_text = await self._call_claude(
                system_prompt=DOCUMENT_ANALYSIS_SYSTEM_PROMPT,
                user_prompt=user_prompt,
            )

            # Parse JSON response
            analysis = self._parse_json_response(response_text)
            if not analysis:
                logger.error(f"Failed to parse analysis for document {document.id}")
                return None

            result = DocumentAnalysisResult(**analysis)
            logger.info(
                f"Analysis complete for '{document.title[:40]}': "
                f"severity={result.severity.value}, "
                f"actions={len(result.required_actions)}"
            )
            return result

        except Exception as e:
            logger.error(f"Failed to analyze document {document.id}: {e}")
            return None

    async def process_pending_documents(self, limit: int = 50) -> list[Document]:
        """
        Process all documents with status 'raw' or 'processing'.
        Returns list of successfully processed document IDs.
        """
        from sqlalchemy import select
        from backend.database import async_session_factory

        processed: list[Document] = []

        async with async_session_factory() as session:
            result = await session.execute(
                select(Document)
                .where(Document.status.in_([DocumentStatus.RAW, DocumentStatus.PROCESSING]))
                .order_by(Document.created_at.desc())
                .limit(limit)
            )
            documents = result.scalars().all()

            logger.info(f"Found {len(documents)} pending documents to process")

            for doc in documents:
                doc.status = DocumentStatus.PROCESSING
                await session.flush()

                analysis = await self.analyze_document(doc)
                if analysis:
                    # Update document with analysis results
                    doc.summary = analysis.summary
                    doc.severity = analysis.severity
                    doc.deadline = self._parse_date_str(analysis.deadline)
                    doc.effective_date = self._parse_date_str(analysis.effective_date)
                    doc.affected_industries = analysis.affected_industries
                    doc.required_actions = analysis.required_actions
                    doc.penalty_risk = analysis.penalty_risk
                    doc.document_type = analysis.document_type or doc.document_type
                    doc.status = DocumentStatus.PROCESSED
                    processed.append(doc)
                    logger.info(f"Processed document: {doc.title[:50]}")
                else:
                    doc.status = DocumentStatus.FAILED
                    logger.warning(f"Failed to process document: {doc.title[:50]}")

            await session.commit()

        return processed

    @staticmethod
    def _parse_json_response(text: str) -> Optional[dict]:
        """Extract and parse JSON from the LLM response."""
        # Try direct parse
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Try to find JSON in the text
            import re
            json_match = re.search(r"\{[\s\S]*\}", text)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass
            return None

    @staticmethod
    def _parse_date_str(date_str: Optional[str]) -> Optional[datetime]:
        """Parse a date string from LLM output."""
        if not date_str or date_str.lower() in ("null", "none", "n/a"):
            return None
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%B %d, %Y", "%d %B %Y"):
            try:
                return datetime.strptime(date_str.strip(), fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        return None
