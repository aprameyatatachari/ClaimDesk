-- Claims, policies, garages, documents, estimates, photos and audit events.

CREATE TABLE policies (
    policy_id TEXT PRIMARY KEY,
    policy_no TEXT NOT NULL UNIQUE,
    reg_no TEXT NOT NULL,
    reg_no_normalized TEXT NOT NULL,
    holder_first_name TEXT NOT NULL,
    city TEXT NOT NULL,
    make_model TEXT NOT NULL,
    first_registration_date TEXT NOT NULL,
    idv_inr INTEGER NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    zero_dep_addon INTEGER NOT NULL CHECK (zero_dep_addon IN (0, 1)),
    ncb_percent INTEGER NOT NULL,
    base_od_premium_inr INTEGER NOT NULL
);

CREATE INDEX idx_policies_lookup ON policies (policy_no, reg_no_normalized);

CREATE TABLE garages (
    garage_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    network INTEGER NOT NULL CHECK (network IN (0, 1))
);

CREATE TABLE claims (
    claim_id TEXT PRIMARY KEY,
    policy_id TEXT NOT NULL REFERENCES policies (policy_id),
    garage_id TEXT NOT NULL REFERENCES garages (garage_id),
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

CREATE INDEX idx_claims_queue ON claims (status, created_at);
CREATE INDEX idx_claims_policy ON claims (policy_id, created_at);

CREATE TABLE claim_documents (
    claim_id TEXT NOT NULL REFERENCES claims (claim_id) ON DELETE CASCADE,
    document_type TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'declared' CHECK (source IN ('declared', 'derived')),
    PRIMARY KEY (claim_id, document_type)
);

CREATE TABLE estimate_lines (
    claim_id TEXT NOT NULL REFERENCES claims (claim_id) ON DELETE CASCADE,
    line_no INTEGER NOT NULL,
    item TEXT NOT NULL,
    part_type TEXT NOT NULL,
    amount_paise INTEGER NOT NULL CHECK (amount_paise >= 0),
    PRIMARY KEY (claim_id, line_no)
);

CREATE TABLE claim_photos (
    photo_id TEXT PRIMARY KEY,
    claim_id TEXT NOT NULL REFERENCES claims (claim_id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    media_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    content BLOB NOT NULL,
    uploaded_at TEXT NOT NULL
);

CREATE INDEX idx_claim_photos_claim ON claim_photos (claim_id, uploaded_at);

CREATE TABLE claim_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL REFERENCES claims (claim_id) ON DELETE CASCADE,
    occurred_at TEXT NOT NULL,
    actor TEXT NOT NULL,
    event_type TEXT NOT NULL,
    from_status TEXT,
    to_status TEXT,
    public_message TEXT,
    internal_note TEXT
);

CREATE INDEX idx_claim_events_claim ON claim_events (claim_id, occurred_at, event_id);

CREATE TABLE customer_sessions (
    session_id TEXT PRIMARY KEY,
    policy_id TEXT NOT NULL REFERENCES policies (policy_id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);

CREATE INDEX idx_customer_sessions_expiry ON customer_sessions (expires_at);

CREATE TABLE app_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
