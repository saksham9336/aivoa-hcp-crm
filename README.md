# AI-First HCP CRM — Log Interaction Module

An AI-first CRM module for pharma/life-sciences field representatives to log,
edit, and recall interactions with Healthcare Professionals (HCPs) — either
through a **structured form** or a **conversational chat interface** powered
by a **LangGraph** agent running on **Groq's `gemma2-9b-it`** model.

## 1. What this project does

Field reps meet HCPs constantly and hate filling long forms. This module lets
them log an interaction two ways, both writing to the same backend record:

1. **Structured form** — fill in HCP, interaction type, topics, materials,
   samples, sentiment, outcomes, and follow-ups directly.
2. **Conversational chat** — type (or paste a voice-note transcript like)
   *"Met Dr. Sharma, discussed OncoBoost Phase III data, she was positive and
   asked for the trial PDF, left 10 samples of OncoBoost 50mg"* and the
   LangGraph agent extracts all of that into the same structured record,
   confirms it back in plain language, and suggests next-step follow-ups.

## 2. Architecture

```
frontend (React + Redux Toolkit)
   │  REST calls (axios)
   ▼
backend (FastAPI)
   ├── /api/hcps          → search/create HCPs (autocomplete)
   ├── /api/interactions  → CRUD for the structured form path
   └── /api/chat          → drives the LangGraph agent
           │
           ▼
   LangGraph Agent (backend/app/agent/graph.py)
           │  bound to 6 tools, backed by Groq LLM (gemma2-9b-it)
           ▼
   Tools (backend/app/agent/tools.py) → read/write MySQL/Postgres via SQLAlchemy
```

The chat and the form are two views of the **same** underlying `Interaction`
table — whatever the rep says in chat is reflected in structured fields the
same way manual form entry would be, and vice versa.

## 3. LangGraph AI Agent & Tools

### Role of the agent
The LangGraph agent sits behind the chat panel of the Log Interaction screen.
It interprets the rep's natural-language message, decides which tool(s) to
call, executes them against the database, and replies with a short
confirmation plus any AI-suggested follow-ups. It is implemented as a small
state graph with two nodes — `agent` (calls the LLM, bound to tools) and
`tools` (executes whichever tool the LLM asked for) — looping until the LLM
responds with plain text instead of a tool call.

### The 6 tools (5 required + 1 bonus)

| Tool | Purpose |
|---|---|
| **`log_interaction`** *(required)* | Takes the rep's raw free text and an HCP name. Uses the Groq LLM to extract structured entities — interaction type, attendees, topics discussed, materials shared, samples distributed, sentiment, outcomes, and suggested follow-ups — via a JSON-schema prompt, then creates the HCP (if new) and saves a new `Interaction` row. |
| **`edit_interaction`** *(required)* | Takes an `interaction_id` and a JSON object of fields to change (e.g. `{"sentiment": "Positive"}`). Only the supplied fields are updated; everything else is left untouched. |
| **`search_hcp_history`** | Looks up the most recent logged interactions for a given HCP so the rep (or the agent) can recall context, e.g. "what did we discuss with Dr. Sharma last time?" |
| **`suggest_followups`** | Given an interaction summary, asks the LLM to propose 2–4 concrete next-step actions (schedule a follow-up, send literature, add to an event list, etc.). |
| **`log_sample_distribution`** | Records product samples distributed during a specific interaction as its own auditable action — sample drops are regulated and often need a separate trail from the general interaction log. |
| **`schedule_followup_meeting`** *(bonus)* | Creates a lightweight follow-up reminder tied to an HCP with a natural-language timing description (e.g. "in 2 weeks"), attached to their most recent interaction. |

All tools return JSON strings so the LangGraph tool-calling loop and the
FastAPI layer can consume them uniformly.

## 4. Tech stack

- **Frontend:** React 18, Redux Toolkit, axios, Google Inter font
- **Backend:** Python, FastAPI, SQLAlchemy
- **AI Agent Framework:** LangGraph
- **LLM:** Groq — `gemma2-9b-it` (primary), `llama-3.3-70b-versatile` (optional, for heavier reasoning)
- **Database:** PostgreSQL or MySQL (SQLite fallback for quick local testing)

## 5. Project structure

```
aivoa-hcp-crm/
├── backend/
│   ├── app/
│   │   ├── agent/
│   │   │   ├── graph.py       # LangGraph state graph definition
│   │   │   ├── tools.py       # 6 LangGraph tools
│   │   │   └── llm.py         # Groq LLM client wrapper
│   │   ├── routers/
│   │   │   ├── hcps.py
│   │   │   ├── interactions.py
│   │   │   └── chat.py
│   │   ├── database.py
│   │   ├── models.py          # SQLAlchemy models
│   │   ├── schemas.py         # Pydantic schemas
│   │   └── main.py            # FastAPI app entrypoint
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── LogInteractionForm.jsx
│   │   │   ├── HCPSearchField.jsx
│   │   │   └── ChatAssistant.jsx
│   │   ├── store/              # Redux Toolkit slices
│   │   │   ├── store.js
│   │   │   ├── interactionSlice.js
│   │   │   ├── chatSlice.js
│   │   │   └── hcpSlice.js
│   │   ├── api.js
│   │   ├── App.jsx
│   │   ├── index.js
│   │   └── index.css
│   ├── public/index.html
│   ├── package.json
│   └── .env.example
├── db/
│   └── schema.sql              # Reference SQL schema (tables auto-created by SQLAlchemy too)
└── README.md
```

## 6. How to run

### Prerequisites
- Python 3.10+
- Node.js 18+
- PostgreSQL or MySQL running locally (or use SQLite for a quick local test — see below)
- A Groq API key from https://console.groq.com/keys

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env:
#   GROQ_API_KEY=your_key_here
#   DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/hcp_crm
#   (or, for a zero-setup local test: DATABASE_URL=sqlite:///./hcp_crm.db)

uvicorn app.main:app --reload --port 8000
```

The API will be live at `http://localhost:8000`. Interactive docs (Swagger UI)
are available at `http://localhost:8000/docs`. Tables are created
automatically on startup.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
# .env should point to your backend, e.g.:
#   REACT_APP_API_BASE_URL=http://localhost:8000

npm start
```

The app will be live at `http://localhost:3000`.

### Try it out
1. Open `http://localhost:3000`.
2. **Form path:** search/select or type a new HCP name, fill in the fields, click **Log Interaction**.
3. **Chat path:** in the right-hand AI Assistant panel, type something like
   *"Met Dr. Sharma today, discussed OncoBoost Phase III efficacy data, she seemed
   positive and asked for the trial PDF, left 10 samples of OncoBoost 50mg"* and
   hit Enter — the agent will log it and reply with a confirmation and suggested follow-ups.

## 7. Notes on the AI-first design philosophy

This module is built with the mindset that **structured data entry should be
optional, not mandatory** — a rep should be able to describe what happened in
their own words while driving, walking to their car, or between visits, and
the system should do the structuring for them. The chat interface and the
form are kept as two synchronized views over one data model so that neither
path is a second-class citizen: data logged via chat is fully editable in the
form, and vice versa.
