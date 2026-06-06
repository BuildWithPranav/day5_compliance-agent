"""
ComplianceIQ — RAG Query Engine
=================================
Handles natural language queries against the compliance knowledge base.
Uses Claude Sonnet for answer generation with retrieved context.
"""

from __future__ import annotations

from typing import Optional

import anthropic
from llama_index.core import VectorStoreIndex
from llama_index.core.retrievers import VectorIndexRetriever
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.response_synthesizers import ResponseMode
from tenacity import retry, stop_after_attempt, wait_exponential

from backend.config import settings
from backend.schemas.query import QueryRequest, QueryResponse
from backend.services.rag.knowledge_base import ComplianceKnowledgeBase
from backend.services.processor.prompt_templates import (
    QUERY_ANSWERING_SYSTEM_PROMPT,
    QUERY_ANSWERING_USER_PROMPT,
)
from backend.utils.logging import logger


class ComplianceQueryEngine:
    """
    Handles natural language queries about compliance regulations.
    Combines RAG retrieval with Claude-powered answer generation.
    """

    def __init__(self, knowledge_base: ComplianceKnowledgeBase) -> None:
        self.kb = knowledge_base
        self.claude_client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    async def answer_query(self, request: QueryRequest) -> QueryResponse:
        """
        Answer a compliance-related question using RAG.

        Steps:
        1. Retrieve relevant documents from vector store
        2. Build context from retrieved documents
        3. Generate answer using Claude
        """
        # Ensure KB is initialized
        if not self.kb._initialized:
            await self.kb.initialize()

        # Step 1: Retrieve relevant documents
        sources = await self._retrieve_documents(request.question, request.top_k)

        if not sources:
            return QueryResponse(
                question=request.question,
                answer="I couldn't find any relevant regulatory documents to answer your question. "
                       "Please try rephrasing or check if the relevant regulations have been indexed.",
                sources=[],
                confidence=0.0,
            )

        # Step 2: Build context
        context_text = self._build_context(sources)

        # Step 3: Get industry context if client specified
        industry = await self._get_client_industry(request.client_id) if request.client_id else "All Industries"

        # Step 4: Generate answer using Claude
        answer = await self._generate_answer(
            question=request.question,
            context=context_text,
            industry=industry,
        )

        # Calculate confidence based on retrieval scores
        confidence = min(1.0, len(sources) / request.top_k)

        return QueryResponse(
            question=request.question,
            answer=answer,
            sources=[self._format_source(s) for s in sources],
            confidence=confidence,
        )

    async def _retrieve_documents(
        self, query: str, top_k: int = 5
    ) -> list[dict]:
        """Retrieve relevant documents from the vector store."""
        try:
            if not self.kb._index:
                return []

            retriever = VectorIndexRetriever(
                index=self.kb._index,
                similarity_top_k=top_k,
            )

            nodes = retriever.retrieve(query)
            sources = []

            for node in nodes:
                sources.append({
                    "text": node.node.text,
                    "score": node.score if hasattr(node, "score") else 0.0,
                    "metadata": node.node.metadata,
                    "doc_id": node.node.doc_id,
                })

            logger.info(f"Retrieved {len(sources)} documents for query: {query[:50]}")
            return sources

        except Exception as e:
            logger.error(f"Document retrieval failed: {e}")
            return []

    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=1, min=2, max=15),
    )
    async def _generate_answer(
        self, question: str, context: str, industry: str
    ) -> str:
        """Generate an answer using Claude with the retrieved context."""
        user_prompt = QUERY_ANSWERING_USER_PROMPT.format(
            question=question,
            context=context[:12000],  # Limit context size
            industry=industry,
        )

        response = await self.claude_client.messages.create(
            model=settings.LLM_MODEL,
            max_tokens=2048,
            temperature=0.2,
            system=QUERY_ANSWERING_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        return response.content[0].text

    @staticmethod
    def _build_context(sources: list[dict]) -> str:
        """Build a formatted context string from retrieved sources."""
        parts = []
        for i, source in enumerate(sources, 1):
            metadata = source.get("metadata", {})
            parts.append(
                f"--- Document {i} ---\n"
                f"Title: {metadata.get('title', 'Unknown')}\n"
                f"Regulator: {metadata.get('regulator', 'Unknown')}\n"
                f"Severity: {metadata.get('severity', 'N/A')}\n"
                f"Date: {metadata.get('published_date', 'N/A')}\n"
                f"Content:\n{source.get('text', '')}\n"
            )
        return "\n\n".join(parts)

    @staticmethod
    def _format_source(source: dict) -> dict:
        """Format a source for API response."""
        metadata = source.get("metadata", {})
        return {
            "title": metadata.get("title", "Unknown"),
            "regulator": metadata.get("regulator", "Unknown"),
            "severity": metadata.get("severity", "N/A"),
            "relevance_score": round(source.get("score", 0.0), 3),
            "document_id": source.get("doc_id", ""),
        }

    @staticmethod
    async def _get_client_industry(client_id: Optional[str]) -> str:
        """Fetch the industry for a specific client."""
        if not client_id:
            return "All Industries"
        try:
            from backend.database import async_session_factory
            from backend.models.client import Client
            from sqlalchemy import select
            import uuid

            async with async_session_factory() as session:
                result = await session.execute(
                    select(Client).where(Client.id == uuid.UUID(client_id))
                )
                client = result.scalar_one_or_none()
                return client.industry.value if client else "All Industries"
        except Exception:
            return "All Industries"
