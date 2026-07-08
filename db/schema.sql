-- Reference schema for the AI-First HCP CRM.
-- Note: In practice, SQLAlchemy (backend/app/models.py) creates these tables
-- automatically on startup. This file is provided for documentation and for
-- teams that prefer to manage the schema via raw SQL / migrations.

CREATE TABLE IF NOT EXISTS hcps (
    id            VARCHAR(36) PRIMARY KEY,
    name          VARCHAR(255) NOT NULL,
    specialty     VARCHAR(255),
    hospital      VARCHAR(255),
    email         VARCHAR(255),
    phone         VARCHAR(50),
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS interactions (
    id                     VARCHAR(36) PRIMARY KEY,
    hcp_id                 VARCHAR(36) NOT NULL REFERENCES hcps(id),
    interaction_type       VARCHAR(20) DEFAULT 'Meeting',
    interaction_date       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    attendees              JSON,
    topics_discussed       TEXT,
    materials_shared       JSON,
    samples_distributed    JSON,
    sentiment              VARCHAR(20) DEFAULT 'Neutral',
    outcomes               TEXT,
    follow_up_actions      TEXT,
    ai_suggested_followups JSON,
    source                 VARCHAR(10) DEFAULT 'form',
    raw_input               TEXT,
    created_at             TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at             TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id          VARCHAR(36) PRIMARY KEY,
    session_id  VARCHAR(36) NOT NULL,
    role        VARCHAR(20) NOT NULL,
    content     TEXT NOT NULL,
    tool_name   VARCHAR(100),
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_interactions_hcp_id ON interactions(hcp_id);
CREATE INDEX idx_chat_messages_session_id ON chat_messages(session_id);
