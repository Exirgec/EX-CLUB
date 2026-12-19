-- Candidate schema; apply only to an authorized EX BOX database.
CREATE TABLE IF NOT EXISTS receipts (
  job_key TEXT PRIMARY KEY NOT NULL,
  payload TEXT NOT NULL,
  sha256 TEXT NOT NULL CHECK(length(sha256)=64),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
