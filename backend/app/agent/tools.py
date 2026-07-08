"""
LangGraph tools available to the HCP Interaction Agent.

Each tool is a thin wrapper around normal DB/service logic so that the LangGraph
agent can call it the same way a human would use the UI. Every tool returns a
plain dict so it can be serialized straight back into the chat response.
"""

import json
from datetime import datetime
from typing import Optional, List

from langchain_core.tools import tool
from sqlalchemy.orm import Session

from .. import models
from ..database import SessionLocal
from .llm import get_llm


def _db() -> Session:
    return SessionLocal()


# ---------------------------------------------------------------------------
# Tool 1: Log Interaction
# ---------------------------------------------------------------------------
@tool
def log_interaction(raw_text: str, hcp_name: str) -> str:
    """
    Log a new HCP interaction from free-text (e.g. a rep's chat message or voice-note
    transcript). Uses the LLM to extract structured entities (topics discussed, materials
    shared, samples distributed, sentiment, outcomes, follow-ups) from the raw text, then
    saves a new Interaction row linked to the given HCP.

    Args:
        raw_text: The free-text description of what happened during the interaction.
        hcp_name: Name of the HCP the interaction was with. If the HCP does not already
            exist in the database, a new HCP record is created automatically.
    """
    db = _db()
    try:
        hcp = db.query(models.HCP).filter(models.HCP.name.ilike(hcp_name)).first()
        if not hcp:
            hcp = models.HCP(name=hcp_name)
            db.add(hcp)
            db.commit()
            db.refresh(hcp)

        extraction = _extract_entities(raw_text)

        interaction = models.Interaction(
            hcp_id=hcp.id,
            interaction_type=extraction.get("interaction_type", "Meeting"),
            interaction_date=datetime.utcnow(),
            attendees=extraction.get("attendees", []),
            topics_discussed=extraction.get("topics_discussed", raw_text),
            materials_shared=extraction.get("materials_shared", []),
            samples_distributed=extraction.get("samples_distributed", []),
            sentiment=extraction.get("sentiment", "Neutral"),
            outcomes=extraction.get("outcomes", ""),
            follow_up_actions=extraction.get("follow_up_actions", ""),
            ai_suggested_followups=extraction.get("suggested_followups", []),
            source="chat",
            raw_input=raw_text,
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        return json.dumps(
            {
                "status": "success",
                "interaction_id": interaction.id,
                "hcp": hcp.name,
                "summary": extraction.get("topics_discussed", raw_text),
                "sentiment": interaction.sentiment,
                "suggested_followups": interaction.ai_suggested_followups,
            }
        )
    finally:
        db.close()


def _extract_entities(raw_text: str) -> dict:
    """Use the Groq LLM to turn free text into structured interaction fields."""
    llm = get_llm()
    prompt = f"""You are a life-sciences CRM assistant. Extract structured data from the
field rep's note below. Respond ONLY with valid JSON, no prose, matching this schema:

{{
  "interaction_type": "Meeting" | "Call" | "Email" | "Event",
  "attendees": [string],
  "topics_discussed": string,
  "materials_shared": [string],
  "samples_distributed": [{{"name": string, "qty": number}}],
  "sentiment": "Positive" | "Neutral" | "Negative",
  "outcomes": string,
  "follow_up_actions": string,
  "suggested_followups": [string]
}}

Field rep note: \"\"\"{raw_text}\"\"\"
"""
    result = llm.invoke(prompt)
    text = result.content if hasattr(result, "content") else str(result)
    try:
        start = text.find("{")
        end = text.rfind("}") + 1
        return json.loads(text[start:end])
    except (ValueError, json.JSONDecodeError):
        # Fall back to a minimal structure if the model didn't return clean JSON
        return {
            "interaction_type": "Meeting",
            "attendees": [],
            "topics_discussed": raw_text,
            "materials_shared": [],
            "samples_distributed": [],
            "sentiment": "Neutral",
            "outcomes": "",
            "follow_up_actions": "",
            "suggested_followups": [],
        }


# ---------------------------------------------------------------------------
# Tool 2: Edit Interaction
# ---------------------------------------------------------------------------
@tool
def edit_interaction(interaction_id: str, updates_json: str) -> str:
    """
    Edit an already-logged interaction. Accepts a JSON string of fields to update
    (any subset of: interaction_type, topics_discussed, materials_shared,
    samples_distributed, sentiment, outcomes, follow_up_actions, attendees).
    Only the fields present in updates_json are changed; everything else is left as-is.

    Args:
        interaction_id: The ID of the interaction to update.
        updates_json: A JSON string, e.g. '{"sentiment": "Positive", "outcomes": "Agreed to trial"}'.
    """
    db = _db()
    try:
        interaction = (
            db.query(models.Interaction)
            .filter(models.Interaction.id == interaction_id)
            .first()
        )
        if not interaction:
            return json.dumps({"status": "error", "message": "Interaction not found"})

        try:
            updates = json.loads(updates_json)
        except json.JSONDecodeError:
            return json.dumps({"status": "error", "message": "updates_json was not valid JSON"})

        allowed_fields = {
            "interaction_type",
            "topics_discussed",
            "materials_shared",
            "samples_distributed",
            "sentiment",
            "outcomes",
            "follow_up_actions",
            "attendees",
        }
        for field, value in updates.items():
            if field in allowed_fields:
                setattr(interaction, field, value)

        interaction.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(interaction)

        return json.dumps({"status": "success", "interaction_id": interaction.id, "updated_fields": list(updates.keys())})
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 3: Search HCP History
# ---------------------------------------------------------------------------
@tool
def search_hcp_history(hcp_name: str, limit: int = 5) -> str:
    """
    Retrieve the most recent logged interactions for a given HCP, so the rep or the
    agent can recall context before/during a visit (e.g. "what did we last discuss
    with Dr. Sharma?").

    Args:
        hcp_name: Name (or partial name) of the HCP to search for.
        limit: Maximum number of past interactions to return, most recent first.
    """
    db = _db()
    try:
        hcp = db.query(models.HCP).filter(models.HCP.name.ilike(f"%{hcp_name}%")).first()
        if not hcp:
            return json.dumps({"status": "error", "message": f"No HCP found matching '{hcp_name}'"})

        interactions = (
            db.query(models.Interaction)
            .filter(models.Interaction.hcp_id == hcp.id)
            .order_by(models.Interaction.interaction_date.desc())
            .limit(limit)
            .all()
        )
        history = [
            {
                "id": i.id,
                "date": i.interaction_date.isoformat() if i.interaction_date else None,
                "type": i.interaction_type,
                "topics": i.topics_discussed,
                "sentiment": i.sentiment,
                "outcomes": i.outcomes,
            }
            for i in interactions
        ]
        return json.dumps({"status": "success", "hcp": hcp.name, "history": history})
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 4: Suggest Follow-up Actions
# ---------------------------------------------------------------------------
@tool
def suggest_followups(interaction_summary: str) -> str:
    """
    Given a summary of what happened in an interaction, ask the LLM to propose
    concrete next-step follow-up actions for the field rep (e.g. schedule a
    follow-up meeting, send literature, add HCP to an event invite list).

    Args:
        interaction_summary: A short summary/description of the interaction.
    """
    llm = get_llm()
    prompt = f"""Based on this pharma field-rep interaction summary, suggest 2-4 concrete,
short, actionable follow-up steps a sales rep should take next. Respond ONLY with a
JSON array of strings.

Summary: \"\"\"{interaction_summary}\"\"\"
"""
    result = llm.invoke(prompt)
    text = result.content if hasattr(result, "content") else str(result)
    try:
        start = text.find("[")
        end = text.rfind("]") + 1
        followups = json.loads(text[start:end])
    except (ValueError, json.JSONDecodeError):
        followups = ["Schedule a follow-up check-in within 2 weeks"]
    return json.dumps({"status": "success", "suggested_followups": followups})


# ---------------------------------------------------------------------------
# Tool 5: Log Sample Distribution (compliance-sensitive, tracked separately)
# ---------------------------------------------------------------------------
@tool
def log_sample_distribution(interaction_id: str, samples_json: str) -> str:
    """
    Record which product samples were distributed to an HCP during an interaction.
    Kept as its own tool (rather than folded into log_interaction) because sample
    drops are regulated and often need separate audit trails / signatures.

    Args:
        interaction_id: The ID of the interaction the samples were distributed during.
        samples_json: JSON array string, e.g. '[{"name": "OncoBoost 50mg", "qty": 10}]'.
    """
    db = _db()
    try:
        interaction = (
            db.query(models.Interaction)
            .filter(models.Interaction.id == interaction_id)
            .first()
        )
        if not interaction:
            return json.dumps({"status": "error", "message": "Interaction not found"})

        try:
            samples = json.loads(samples_json)
        except json.JSONDecodeError:
            return json.dumps({"status": "error", "message": "samples_json was not valid JSON"})

        existing = interaction.samples_distributed or []
        interaction.samples_distributed = existing + samples
        interaction.updated_at = datetime.utcnow()
        db.commit()

        return json.dumps({"status": "success", "interaction_id": interaction.id, "samples_added": samples})
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Tool 6: Schedule Follow-up Meeting (bonus — beyond the required 5)
# ---------------------------------------------------------------------------
@tool
def schedule_followup_meeting(hcp_name: str, when_description: str, notes: str = "") -> str:
    """
    Create a lightweight follow-up task/reminder tied to an HCP (e.g. "in 2 weeks",
    "next Monday"). This does not book a calendar event directly but logs the
    follow-up intent so it shows up in the rep's task list.

    Args:
        hcp_name: The HCP this follow-up relates to.
        when_description: Natural-language timing, e.g. "in 2 weeks".
        notes: Optional extra context for the follow-up.
    """
    db = _db()
    try:
        hcp = db.query(models.HCP).filter(models.HCP.name.ilike(f"%{hcp_name}%")).first()
        if not hcp:
            return json.dumps({"status": "error", "message": f"No HCP found matching '{hcp_name}'"})

        latest = (
            db.query(models.Interaction)
            .filter(models.Interaction.hcp_id == hcp.id)
            .order_by(models.Interaction.interaction_date.desc())
            .first()
        )
        if latest:
            current = latest.ai_suggested_followups or []
            latest.ai_suggested_followups = current + [f"Follow up {when_description}: {notes}".strip()]
            db.commit()

        return json.dumps(
            {
                "status": "success",
                "hcp": hcp.name,
                "follow_up": when_description,
                "notes": notes,
            }
        )
    finally:
        db.close()


ALL_TOOLS = [
    log_interaction,
    edit_interaction,
    search_hcp_history,
    suggest_followups,
    log_sample_distribution,
    schedule_followup_meeting,
]
