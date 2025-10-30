"""
Document Models
Database models for document storage and management
"""

from pgvector.sqlalchemy import Vector
from sqlalchemy import Column, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.config import settings
from app.models.base import BaseModel, CompanyMixin, SoftDeleteMixin
from app.models.enums import ProcessingStatus, StorageType


class Document(BaseModel, CompanyMixin, SoftDeleteMixin):
    """
    Document model for storing uploaded documents (company-scoped).
    """

    __tablename__ = "File"

    filename = Column(String(500), nullable=False)
    original_filename = Column(String(500), nullable=False)
    file_type = Column(String(50), nullable=False, index=True)
    file_size = Column(Integer, nullable=False)  # Size in bytes
    file_hash = Column(String(64), nullable=False, index=True)  # SHA-256

    storage_path = Column(String(1000), nullable=False)
    storage_type = Column(String(50), default=StorageType.LOCAL)  # local or s3

    page_count = Column(Integer, nullable=True)
    word_count = Column(Integer, nullable=True)
    
    processing_status = Column(
        String(50), default=ProcessingStatus.PENDING, nullable=False, index=True
    )  
    processing_error = Column(Text, nullable=True)

    uploaded_by = Column(UUID(as_uuid=True), nullable=False, index=True)

    folder_id = Column(String(255), nullable=True, index=True)
    description = Column(Text, nullable=True)

    version = Column(Integer, default=1, nullable=False)

    deleted_by = Column(UUID(as_uuid=True), nullable=True)

    total_chunks = Column(Integer, nullable=True)

    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_documents_company_status", "company_id", "processing_status"),
        Index("idx_documents_company_type", "company_id", "file_type"),
        Index("idx_documents_hash", "file_hash"),
        Index("idx_documents_company_folder", "company_id", "folder_id"),
    )

    def __repr__(self) -> str:
        return (
            f"<Document(id={self.id}, filename={self.filename}, status={self.processing_status})>"
        )


class DocumentChunk(BaseModel, CompanyMixin):
    """
    Document chunk model for storing text chunks with embeddings (company-scoped).
    """

    __tablename__ = "FileChunk"

    document_id = Column(
        UUID(as_uuid=True),
        ForeignKey("File.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    chunk_index = Column(Integer, nullable=False)
    chunk_text = Column(Text, nullable=False)
    chunk_size = Column(Integer, nullable=False)  # Character count

    page_number = Column(Integer, nullable=True)
    start_char = Column(Integer, nullable=True)
    end_char = Column(Integer, nullable=True)

    embedding = Column(Vector(settings.VECTOR_DIMENSIONS), nullable=True)


    document = relationship("Document", back_populates="chunks")

    __table_args__ = (
        Index("idx_chunks_document", "document_id", "chunk_index"),
        Index("idx_chunks_company_document", "company_id", "document_id"),
        # HNSW index for vector similarity search
        Index(
            "idx_chunks_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={
                "m": settings.HNSW_M,
                "ef_construction": settings.HNSW_EF_CONSTRUCTION,
            },
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    def __repr__(self) -> str:
        return f"<DocumentChunk(id={self.id}, document_id={self.document_id}, index={self.chunk_index})>"
