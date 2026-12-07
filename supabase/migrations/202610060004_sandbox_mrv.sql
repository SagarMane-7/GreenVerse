BEGIN;
SET LOCAL search_path TO greenverse, public;

CREATE TABLE IF NOT EXISTS sandbox_mrv_batches (
  id TEXT PRIMARY KEY,
  audit_id TEXT NOT NULL UNIQUE REFERENCES mrv_audits(id),
  project_id TEXT NOT NULL REFERENCES mrv_projects(id),
  farm_id TEXT NOT NULL REFERENCES farms(id),
  estimate_id TEXT NOT NULL REFERENCES methodology_estimates(id),
  owner_user_id TEXT NOT NULL,
  issued_by TEXT NOT NULL,
  evidence_code TEXT NOT NULL,
  demo_quantity DOUBLE PRECISION NOT NULL CHECK(demo_quantity > 0),
  is_sandbox BOOLEAN NOT NULL DEFAULT TRUE CHECK(is_sandbox = TRUE),
  asset_type TEXT NOT NULL DEFAULT 'SANDBOX_MRV_UNIT' CHECK(asset_type = 'SANDBOX_MRV_UNIT'),
  network TEXT NOT NULL DEFAULT 'SEPOLIA' CHECK(network = 'SEPOLIA'),
  certified BOOLEAN NOT NULL DEFAULT FALSE CHECK(certified = FALSE),
  status TEXT NOT NULL DEFAULT 'SANDBOX_ISSUED',
  blockchain_status TEXT NOT NULL DEFAULT 'BLOCKCHAIN_NOT_CONFIGURED',
  chain_id INTEGER NOT NULL DEFAULT 11155111 CHECK(chain_id = 11155111),
  contract_address TEXT,
  testnet_tx_hash TEXT,
  token_batch_reference TEXT,
  confirmation_status TEXT NOT NULL DEFAULT 'NOT_SUBMITTED',
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sandbox_batches_owner ON sandbox_mrv_batches(owner_user_id, created_at);
ALTER TABLE sandbox_mrv_batches ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON sandbox_mrv_batches FROM anon, authenticated;
GRANT ALL ON sandbox_mrv_batches TO service_role;

CREATE TABLE IF NOT EXISTS sandbox_marketplace_listings (
  id TEXT PRIMARY KEY,
  sandbox_batch_id TEXT NOT NULL REFERENCES sandbox_mrv_batches(id),
  created_by TEXT NOT NULL,
  demo_quantity DOUBLE PRECISION NOT NULL CHECK(demo_quantity > 0),
  demo_quantity_available DOUBLE PRECISION NOT NULL CHECK(demo_quantity_available >= 0),
  demo_price DOUBLE PRECISION NOT NULL CHECK(demo_price >= 0),
  demo_currency TEXT NOT NULL CHECK(demo_currency IN ('USD','INR')),
  status TEXT NOT NULL DEFAULT 'ACTIVE',
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sandbox_listings_status ON sandbox_marketplace_listings(status, created_at);
ALTER TABLE sandbox_marketplace_listings ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON sandbox_marketplace_listings FROM anon, authenticated;
GRANT ALL ON sandbox_marketplace_listings TO service_role;

COMMIT;