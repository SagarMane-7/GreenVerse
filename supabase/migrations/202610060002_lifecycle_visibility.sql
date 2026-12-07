BEGIN;
SET LOCAL search_path TO greenverse, public;

ALTER TABLE mrv_reviews ADD COLUMN IF NOT EXISTS reviewer_user_id TEXT;
ALTER TABLE mrv_reviews ADD COLUMN IF NOT EXISTS rationale TEXT;
ALTER TABLE mrv_reviews ADD COLUMN IF NOT EXISTS reviewed_at TEXT;

ALTER TABLE credit_batches ADD COLUMN IF NOT EXISTS project_id TEXT;
ALTER TABLE credit_batches ADD COLUMN IF NOT EXISTS audit_id TEXT;
ALTER TABLE credit_batches ADD COLUMN IF NOT EXISTS owner_user_id TEXT;
ALTER TABLE credit_batches ADD COLUMN IF NOT EXISTS quantity_tco2e DOUBLE PRECISION;
ALTER TABLE credit_batches ADD COLUMN IF NOT EXISTS available_quantity DOUBLE PRECISION NOT NULL DEFAULT 0;
ALTER TABLE credit_batches ADD COLUMN IF NOT EXISTS retired_quantity DOUBLE PRECISION NOT NULL DEFAULT 0;
ALTER TABLE credit_batches ADD COLUMN IF NOT EXISTS issued_at TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS idx_credit_batch_audit
  ON credit_batches(audit_id) WHERE audit_id IS NOT NULL;

COMMIT;