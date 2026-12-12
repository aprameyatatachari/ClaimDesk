-- Customer decisions and uploaded document files.

-- The customer's answer to the R6 no-claim-bonus advisory, once given.
ALTER TABLE claims ADD COLUMN ncb_decision TEXT;

-- Uploaded document files. claim_documents stays the per-type checklist;
-- this table holds the actual bytes, one current file per document type.
CREATE TABLE claim_document_files (
    file_id TEXT PRIMARY KEY,
    claim_id TEXT NOT NULL REFERENCES claims (claim_id) ON DELETE CASCADE,
    document_type TEXT NOT NULL,
    filename TEXT NOT NULL,
    media_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    content BLOB NOT NULL,
    uploaded_at TEXT NOT NULL
);

CREATE INDEX idx_claim_document_files_claim
    ON claim_document_files (claim_id, document_type, uploaded_at);
