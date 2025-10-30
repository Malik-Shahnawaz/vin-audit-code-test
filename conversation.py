"""
Conversation Models
Database models for chat conversations and messages
"""

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel, CompanyMixin, SoftDeleteMixin
from app.models.enums import ConversationStatus


class Conversation(BaseModel, CompanyMixin, SoftDeleteMixin):
    """
    Conversation model for storing chat sessions (company-scoped).
    """

    __tablename__ = "conversations"

    title = Column(String(500), nullable=True)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)

    status = Column(
        String(50), default=ConversationStatus.ACTIVE, nullable=False, index=True
    ) 

    message_count = Column(Integer, default=0, nullable=False)

    last_message_at = Column(DateTime, nullable=True, index=True)

    checkpoint_id = Column(String(255), nullable=True, index=True)

    conversation_metadata = Column(JSON, nullable=True)

    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )

    # Indexes
    __table_args__ = (
        Index("idx_conversations_company_user", "company_id", "user_id"),
        Index("idx_conversations_status", "status"),
    )

    def __repr__(self) -> str:
        return (
            f"<Conversation(id={self.id}, user_id={self.user_id}, messages={self.message_count})>"
        )


class Message(BaseModel, CompanyMixin):
    """
    Message model for storing individual chat messages (company-scoped).
    """

    __tablename__ = "messages"

    conversation_id = Column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    role = Column(String(50), nullable=False, index=True)  
    content = Column(Text, nullable=False)

    message_index = Column(Integer, nullable=False)

    tool_calls = Column(JSON, nullable=True)  
    tool_results = Column(JSON, nullable=True)  

    citations = Column(JSON, nullable=True) 
    confidence_score = Column(Float, nullable=True)

    prompt_tokens = Column(Integer, nullable=True)
    completion_tokens = Column(Integer, nullable=True)
    total_tokens = Column(Integer, nullable=True)

    conversation = relationship("Conversation", back_populates="messages")

    __table_args__ = (
        Index("idx_messages_conversation", "conversation_id", "message_index"),
        Index("idx_messages_company_conversation", "company_id", "conversation_id"),
        Index("idx_messages_role", "role"),
    )

    def __repr__(self) -> str:
        return f"<Message(id={self.id}, conversation_id={self.conversation_id}, role={self.role})>"


class ConversationSummary(BaseModel, CompanyMixin):
    """
    Conversation summary model for storing condensed conversation history.
    """

    __tablename__ = "conversation_summaries"

    conversation_id = Column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    summary_text = Column(Text, nullable=False)

    messages_summarized = Column(Integer, nullable=False)
    summary_index = Column(Integer, nullable=False)  # Which summary in sequence

    summary_metadata = Column(JSON, nullable=True)

    conversation = relationship("Conversation", backref="summaries")

    __table_args__ = (Index("idx_summaries_conversation", "conversation_id", "summary_index"),)

    def __repr__(self) -> str:
        return f"<ConversationSummary(id={self.id}, conversation_id={self.conversation_id})>"


class AgentCheckpoint(BaseModel, CompanyMixin):
    """
    LangGraph agent checkpoint storage for state persistence.
    """

    __tablename__ = "agent_checkpoints"

    checkpoint_id = Column(String(255), nullable=False, unique=True, index=True)
    conversation_id = Column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    checkpoint_data = Column(JSON, nullable=False)  # Serialized agent state

    step_number = Column(Integer, nullable=False)
    checkpoint_metadata = Column(JSON, nullable=True)

    conversation = relationship("Conversation", backref="checkpoints")

    __table_args__ = (
        Index("idx_checkpoints_conversation", "conversation_id", "step_number"),
        Index("idx_checkpoints_id", "checkpoint_id"),
    )

    def __repr__(self) -> str:
        return f"<AgentCheckpoint(id={self.id}, checkpoint_id={self.checkpoint_id})>"
