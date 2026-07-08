from datetime import datetime
from typing import List, Optional, Literal
from pydantic import BaseModel, ConfigDict


class SampleItem(BaseModel):
    name: str
    qty: int = 1


class HCPBase(BaseModel):
    name: str
    specialty: Optional[str] = None
    hospital: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class HCPCreate(HCPBase):
    pass


class HCPOut(HCPBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    created_at: datetime


class InteractionBase(BaseModel):
    hcp_id: str
    interaction_type: Literal["Meeting", "Call", "Email", "Event"] = "Meeting"
    interaction_date: Optional[datetime] = None
    attendees: List[str] = []
    topics_discussed: Optional[str] = None
    materials_shared: List[str] = []
    samples_distributed: List[SampleItem] = []
    sentiment: Literal["Positive", "Neutral", "Negative"] = "Neutral"
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None


class InteractionCreate(InteractionBase):
    pass


class InteractionUpdate(BaseModel):
    """All fields optional — only supplied fields are updated (used by Edit Interaction tool)."""

    interaction_type: Optional[Literal["Meeting", "Call", "Email", "Event"]] = None
    interaction_date: Optional[datetime] = None
    attendees: Optional[List[str]] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[List[str]] = None
    samples_distributed: Optional[List[SampleItem]] = None
    sentiment: Optional[Literal["Positive", "Neutral", "Negative"]] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None


class InteractionOut(InteractionBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    ai_suggested_followups: List[str] = []
    source: str
    created_at: datetime
    updated_at: datetime


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    tool_calls: List[str] = []
    interaction: Optional[InteractionOut] = None
