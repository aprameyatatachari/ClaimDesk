-- Level 2 automation: decisions, flags and the notification outbox.

ALTER TABLE claims ADD COLUMN estimated_payable_inr INTEGER;
ALTER TABLE claims ADD COLUMN ncb_at_stake_inr INTEGER;
ALTER TABLE claims ADD COLUMN decision_rule TEXT;
ALTER TABLE claims ADD COLUMN decision_reason TEXT;
ALTER TABLE claims ADD COLUMN last_sla_breach_at TEXT;

CREATE TABLE claim_flags (
    claim_id TEXT NOT NULL REFERENCES claims (claim_id) ON DELETE CASCADE,
    flag TEXT NOT NULL,
    reason TEXT NOT NULL,
    PRIMARY KEY (claim_id, flag)
);

CREATE INDEX idx_claim_flags_flag ON claim_flags (flag);

CREATE TABLE notification_outbox (
    notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL REFERENCES claims (claim_id) ON DELETE CASCADE,
    template TEXT NOT NULL,
    recipient TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX idx_notification_outbox_claim ON notification_outbox (claim_id, created_at);
