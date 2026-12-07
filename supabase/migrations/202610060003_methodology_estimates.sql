BEGIN;
SET LOCAL search_path TO greenverse, public;

CREATE TABLE IF NOT EXISTS methodology_estimates (
  id TEXT PRIMARY KEY,
  farm_id TEXT NOT NULL REFERENCES farms(id),
  project_id TEXT NOT NULL REFERENCES mrv_projects(id),
  audit_id TEXT NOT NULL REFERENCES mrv_audits(id),
  evidence_code TEXT NOT NULL,
  methodology_id TEXT NOT NULL REFERENCES carbon_methodologies(id),
  owner_user_id TEXT NOT NULL,
  inputs_json TEXT NOT NULL,
  result_json TEXT NOT NULL,
  status TEXT NOT NULL,
  validation_status TEXT NOT NULL DEFAULT 'NOT_REQUESTED'
    CHECK(validation_status IN ('NOT_REQUESTED','VALIDATION_PENDING','VALIDATED','VALIDATION_REJECTED')),
  created_at TEXT NOT NULL
);
ALTER TABLE methodology_estimates ADD COLUMN IF NOT EXISTS validation_status TEXT NOT NULL DEFAULT 'NOT_REQUESTED'
  CHECK(validation_status IN ('NOT_REQUESTED','VALIDATION_PENDING','VALIDATED','VALIDATION_REJECTED'));
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conrelid='greenverse.methodology_estimates'::regclass
      AND conname='methodology_estimates_project_id_fkey'
  ) THEN
    ALTER TABLE methodology_estimates
      ADD CONSTRAINT methodology_estimates_project_id_fkey
      FOREIGN KEY (project_id) REFERENCES mrv_projects(id);
  END IF;
END $$;
CREATE INDEX IF NOT EXISTS idx_methodology_estimates_owner ON methodology_estimates(owner_user_id, audit_id);
ALTER TABLE methodology_estimates ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON methodology_estimates FROM anon, authenticated;
GRANT ALL ON methodology_estimates TO service_role;

CREATE TABLE IF NOT EXISTS methodology_validations (
  id TEXT PRIMARY KEY,
  methodology_estimate_id TEXT NOT NULL UNIQUE REFERENCES methodology_estimates(id),
  validator_user_id TEXT NOT NULL,
  owner_user_id TEXT NOT NULL,
  decision TEXT NOT NULL CHECK(decision IN ('VALIDATED','REJECTED')),
  rationale TEXT NOT NULL CHECK(length(trim(rationale)) >= 10),
  validated_at TEXT NOT NULL,
  CHECK(validator_user_id <> owner_user_id)
);
ALTER TABLE methodology_validations ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON methodology_validations FROM anon, authenticated;
GRANT ALL ON methodology_validations TO service_role;

COMMIT;