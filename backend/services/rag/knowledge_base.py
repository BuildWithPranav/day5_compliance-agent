"""
ComplianceIQ — RAG Knowledge Base (LlamaIndex + ChromaDB)
==========================================================
Manages the vector store for compliance document retrieval.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from llama_index.core import (
    Document as LlamaDocument,
    Settings,
    StorageContext,
    VectorStoreIndex,
    load_index_from_storage,
)
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore
import chromadb

from backend.config import settings
from backend.utils.logging import logger


class ComplianceKnowledgeBase:
    """
    Manages the ChromaDB-backed vector store for compliance documents.
    Handles indexing, updating, and deletion of document embeddings.
    """

    def __init__(self) -> None:
        self._chroma_client: Optional[chromadb.PersistentClient] = None
        self._vector_store: Optional[ChromaVectorStore] = None
        self._index: Optional[VectorStoreIndex] = None
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize the vector store and LlamaIndex settings."""
        if self._initialized:
            return

        try:
            # Configure LlamaIndex global settings
            embed_model = OpenAIEmbedding(
                model=settings.EMBEDDING_MODEL,
                api_key=settings.OPENAI_API_KEY,
            )
            Settings.embed_model = embed_model
            Settings.chunk_size = 1024
            Settings.chunk_overlap = 200

            # Initialize ChromaDB
            persist_dir = Path(settings.CHROMA_PERSIST_DIR)
            persist_dir.mkdir(parents=True, exist_ok=True)

            self._chroma_client = chromadb.PersistentClient(path=str(persist_dir))
            chroma_collection = self._chroma_client.get_or_create_collection(
                name=settings.CHROMA_COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )

            self._vector_store = ChromaVectorStore(chroma_collection=chroma_collection)

            # Try to load existing index, create new if empty
            try:
                storage_context = StorageContext.from_defaults(
                    vector_store=self._vector_store
                )
                self._index = VectorStoreIndex.from_vector_store(
                    vector_store=self._vector_store,
                )
                logger.info(
                    f"Loaded existing index with {chroma_collection.count()} documents"
                )
            except Exception:
                self._index = VectorStoreIndex(
                    vector_store=self._vector_store,
                )
                logger.info("Created new empty vector index")

            self._initialized = True
            logger.info("Knowledge base initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize knowledge base: {e}")
            raise

    async def index_document(
        self,
        doc_id: str,
        title: str,
        content: str,
        metadata: dict,
    ) -> None:
        """
        Index a single compliance document into the vector store.

        Args:
            doc_id: Unique document identifier
            title: Document title
            content: Full text content
            metadata: Additional metadata (regulator, severity, etc.)
        """
        if not self._initialized:
            await self.initialize()

        try:
            llama_doc = LlamaDocument(
                text=content,
                doc_id=doc_id,
                metadata={
                    "title": title,
                    **metadata,
                },
                excluded_llm_metadata_keys=["title"],
                metadata_template="{key}: {value}",
                text_template=(
                    "Document Title: {title}\n"
                    "Regulator: {metadata_key_regulator}\n"
                    "Severity: {metadata_key_severity}\n"
                    "---\n"
                    "{content}"
                ),
            )

            # Split into nodes and insert
            splitter = SentenceSplitter(
                chunk_size=1024,
                chunk_overlap=200,
            )
            nodes = splitter.get_nodes_from_documents([llama_doc])

            for node in nodes:
                node.metadata = {**metadata, "title": title}

            self._index.insert_nodes(nodes)  # type: ignore
            logger.info(f"Indexed document: {doc_id} ({len(nodes)} chunks)")

        except Exception as e:
            logger.error(f"Failed to index document {doc_id}: {e}")
            raise

    async def index_processed_documents(self) -> int:
        """
        Find all processed documents not yet indexed and index them.
        Returns count of newly indexed documents.
        """
        from sqlalchemy import select
        from backend.database import async_session_factory
        from backend.models.document import Document, DocumentStatus

        if not self._initialized:
            await self.initialize()

        indexed_count = 0

        async with async_session_factory() as session:
            # Find processed documents that haven't been indexed yet
            result = await session.execute(
                select(Document).where(
                    Document.status == DocumentStatus.PROCESSED,
                    Document.summary.isnot(None),
                )
            )
            documents = result.scalars().all()

            for doc in documents:
                try:
                    content = doc.raw_text or doc.summary or ""
                    if not content.strip():
                        continue

                    metadata = {
                        "regulator": doc.regulator.code if doc.regulator else "Unknown",
                        "severity": doc.severity.value if doc.severity else "informational",
                        "published_date": str(doc.published_date) if doc.published_date else "",
                        "document_number": doc.document_number or "",
                        "doc_type": doc.document_type or "",
                        "affected_industries": json.dumps(doc.affected_industries or []),
                    }

                    await self.index_document(
                        doc_id=str(doc.id),
                        title=doc.title,
                        content=content,
                        metadata=metadata,
                    )
                    indexed_count += 1

                except Exception as e:
                    logger.error(f"Failed to index document {doc.id}: {e}")
                    continue

        logger.info(f"Indexed {indexed_count} documents into knowledge base")
        return indexed_count

    async def delete_document(self, doc_id: str) -> None:
        """Remove a document from the vector store."""
        if not self._initialized:
            await self.initialize()

        try:
            self._index.delete_ref_doc(doc_id, delete_from_docstore=True)  # type: ignore
            logger.info(f"Deleted document from index: {doc_id}")
        except Exception as e:
            logger.error(f"Failed to delete document {doc_id}: {e}")

    def get_collection_stats(self) -> dict:
        """Get statistics about the vector store collection."""
        if not self._chroma_client:
            return {"total_documents": 0, "status": "not_initialized"}

        try:
            collection = self._chroma_client.get_collection(settings.CHROMA_COLLECTION_NAME)
            return {
                "total_documents": collection.count(),
                "collection_name": settings.CHROMA_COLLECTION_NAME,
                "status": "active",
            }
        except Exception:
            return {"total_documents": 0, "status": "error"}
