from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..agent.graph import run_agent

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=schemas.ChatResponse)
def chat(payload: schemas.ChatRequest, db: Session = Depends(get_db)):
    """
    Main entry point for the conversational side of the Log Interaction screen.
    Persists the turn, runs the LangGraph agent (which may call one or more tools),
    and returns the assistant's reply plus which tools fired.
    """
    # persist the user's message
    db.add(models.ChatMessage(session_id=payload.session_id, role="user", content=payload.message))
    db.commit()

    history_rows = (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.session_id == payload.session_id)
        .order_by(models.ChatMessage.created_at.asc())
        .all()
    )
    history = [{"role": r.role, "content": r.content} for r in history_rows if r.role in ("user", "assistant")]

    result = run_agent(payload.message, history=history[:-1])  # exclude the message we just added; passed separately

    db.add(
        models.ChatMessage(
            session_id=payload.session_id,
            role="assistant",
            content=result["reply"],
            tool_name=",".join(result["tool_calls"]) if result["tool_calls"] else None,
        )
    )
    db.commit()

    return schemas.ChatResponse(
        session_id=payload.session_id,
        reply=result["reply"],
        tool_calls=result["tool_calls"],
    )
