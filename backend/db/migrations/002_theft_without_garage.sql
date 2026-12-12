-- Theft claims have no repairing garage: the vehicle is missing, so the
-- garage is optional. Rebuild the table because SQLite cannot drop NOT NULL.

PRAGMA foreign_keys = OFF;

CREATE TABLE claims_new (
    claim_id TEXT PRIMARY KEY,
    policy_id TEXT NOT NULL REFERENCES policies (policy_id),
    garage_id TEXT REFERENCES garages (garage_id),
    claim_type TEXT NOT NULL,
    incident_date TEXT NOT NULL,
    reported_at TEXT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL,
    status_updated_at TEXT NOT NULL,
    next_action_owner TEXT,
    next_action_type TEXT,
    next_action_text TEXT,
    driver_had_valid_licence INTEGER NOT NULL DEFAULT 1,
    alcohol_involved INTEGER NOT NULL DEFAULT 0,
    commercial_use INTEGER NOT NULL DEFAULT 0,
    incident_cause TEXT,
    reminders_sent INTEGER NOT NULL DEFAULT 0,
    last_reminder_at TEXT,
    approved_amount_inr INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

INSERT INTO claims_new (
    claim_id, policy_id, garage_id, claim_type, incident_date, reported_at,
    description, status, status_updated_at, next_action_owner, next_action_type,
    next_action_text, driver_had_valid_licence, alcohol_involved, commercial_use,
    incident_cause, reminders_sent, last_reminder_at, approved_amount_inr,
    created_at, updated_at
)
SELECT
    claim_id, policy_id, garage_id, claim_type, incident_date, reported_at,
    description, status, status_updated_at, next_action_owner, next_action_type,
    next_action_text, driver_had_valid_licence, alcohol_involved, commercial_use,
    incident_cause, reminders_sent, last_reminder_at, approved_amount_inr,
    created_at, updated_at
FROM claims;

DROP TABLE claims;
ALTER TABLE claims_new RENAME TO claims;

-- Existing databases may have imported a garage for a theft claim.
UPDATE claims SET garage_id = NULL WHERE claim_type = 'theft';

CREATE INDEX idx_claims_queue ON claims (status, created_at);
CREATE INDEX idx_claims_policy ON claims (policy_id, created_at);

PRAGMA foreign_keys = ON;
