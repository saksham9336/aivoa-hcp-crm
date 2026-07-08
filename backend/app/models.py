import uuid
from datetime import datetime

from sqlalchemy import (
    Column,
    String,
    Text,
    DateTime,
    ForeignKey,
    Enum,
    JSON,
)
from sqlalchemy.orm import relationship

from .database import Base


def gen_uuid():
    return str(uuid.uuid4())


class HCP(Base):
    """A Healthcare Professional (doctor) that field reps interact with."""

    __tablename__ = "hcps"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False)
    specialty = Column(String(255), nullable=True)
    hospital = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    interactions = relationship("Interaction", back_populates="hcp")


class Interaction(Base):
    """A single logged interaction between a field rep and an HCP."""

    __tablename__ = "interactions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    hcp_id = Column(String(36), ForeignKey("hcps.id"), nullable=False)

    interaction_type = Column(
        Enum("Meeting", "Call", "Email", "Event", name="interaction_type_enum"),
        default="Meeting",
    )
    interaction_date = Column(DateTime, default=datetime.utcnow)
    attendees = Column(JSON, default=list)  # list[str]
    topics_discussed = Column(Text, nullable=True)

    materials_shared = Column(JSON, default=list)  # list[str]
    samples_distributed = Column(JSON, default=list)  # list[{"name": str, "qty": int}]

    sentiment = Column(
        Enum("Positive", "Neutral", "Negative", name="sentiment_enum"),
        default="Neutral",
    )

    outcomes = Column(Text, nullable=True)
    follow_up_actions = Column(Text, nullable=True)
    ai_suggested_followups = Column(JSON, default=list)  # list[str]

    source = Column(
        Enum("form", "chat", name="source_enum"), default="form"
    )  # how the interaction was logged
    raw_input = Column(Text, nullable=True)  # original free-text/voice note if from chat

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")


class ChatMessage(Base):
    """Stores conversational turns between the rep and the AI assistant, per session."""

    __tablename__ = "chat_messages"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    session_id = Column(String(36), nullable=False, index=True)
    role = Column(Enum("user", "assistant", "tool", name="role_enum"), nullable=False)
    content = Column(Text, nullable=False)
    tool_name = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
