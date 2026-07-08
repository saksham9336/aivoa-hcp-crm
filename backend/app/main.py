import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import interactions, hcps, chat

load_dotenv()

app = FastAPI(
    title="AI-First HCP CRM API",
    description="Backend for the Log HCP Interaction screen — form + LangGraph chat agent.",
    version="1.0.0",
)

origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    # Creates tables if they don't exist yet. For production use Alembic migrations instead.
    Base.metadata.create_all(bind=engine)


@app.get("/api/health")
def health():
    return {"status": "ok"}


app.include_router(hcps.router)
app.include_router(interactions.router)
app.include_router(chat.router)
