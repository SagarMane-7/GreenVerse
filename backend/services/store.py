"""Shared transactional storage: Supabase PostgreSQL in production, SQLite in dev/tests."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

def utcnow():
    return datetime.now(timezone.utc).isoformat()

SCHEMA_VERSION = 2

SCHEMA_SQL = '''
-- ── Farms ──
CREATE TABLE IF NOT EXISTS farms (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  farm_name TEXT NOT NULL,
  owner_name TEXT,
  crop_type TEXT,
  crop_variety TEXT,
  country TEXT,
  state TEXT,
  district TEXT,
  village TEXT,
  latitude REAL,
  longitude REAL,
  area_value REAL,
  area_unit TEXT DEFAULT 'hectares',
  plantation_date TEXT,
  description TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'ACTIVE'
);
CREATE INDEX IF NOT EXISTS idx_farms_owner ON farms(owner_id);

-- ── Legacy projects (keep for backward compat) ──
CREATE TABLE IF NOT EXISTS mrv_projects (
  id TEXT PRIMARY KEY, owner_id TEXT NOT NULL, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mrv_audits (
  id TEXT PRIMARY KEY, project_id TEXT NOT NULL,
  data TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS audit_project ON mrv_audits(project_id);
CREATE TABLE IF NOT EXISTS mrv_reviews (
  id INTEGER PRIMARY KEY, audit_id TEXT NOT NULL,
  reviewer_id TEXT NOT NULL, decision TEXT NOT NULL, reason TEXT NOT NULL,
  created_at TEXT NOT NULL, reviewer_user_id TEXT, rationale TEXT, reviewed_at TEXT);
CREATE TABLE IF NOT EXISTS mrv_listings (
  id TEXT PRIMARY KEY, data TEXT NOT NULL);

-- ── Farm Evidence ──
CREATE TABLE IF NOT EXISTS farm_evidence (
  id TEXT PRIMARY KEY,
  farm_id TEXT NOT NULL REFERENCES farms(id),
  owner_id TEXT NOT NULL,
  evidence_type TEXT NOT NULL DEFAULT 'IMAGE',
  role TEXT NOT NULL CHECK(role IN ('BASELINE','CURRENT')),
  original_filename TEXT,
  stored_path TEXT NOT NULL,
  mime_type TEXT,
  file_size INTEGER,
  width INTEGER,
  height INTEGER,
  sha256 TEXT NOT NULL,
  perceptual_hash TEXT,
  metadata_json TEXT,
  created_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'UPLOADED'
);
CREATE INDEX IF NOT EXISTS idx_evidence_farm ON farm_evidence(farm_id);

-- ── Analysis Results ──
CREATE TABLE IF NOT EXISTS analysis_results (
  id TEXT PRIMARY KEY,
  farm_id TEXT NOT NULL REFERENCES farms(id),
  baseline_evidence_id TEXT REFERENCES farm_evidence(id),
  current_evidence_id TEXT REFERENCES farm_evidence(id),
  analysis_type TEXT NOT NULL DEFAULT 'RGB_BASED',
  result_json TEXT NOT NULL,
  evidence_quality_score REAL,
  evidence_completeness REAL,
  status TEXT NOT NULL DEFAULT 'ANALYZING',
  created_at TEXT NOT NULL,
  completed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_analysis_farm ON analysis_results(farm_id);

-- ── Reviews ──
CREATE TABLE IF NOT EXISTS reviews (
  id TEXT PRIMARY KEY,
  analysis_id TEXT NOT NULL REFERENCES analysis_results(id),
  reviewer_id TEXT NOT NULL,
  decision TEXT NOT NULL CHECK(decision IN ('APPROVED','REJECTED','CHANGES_REQUESTED')),
  remarks TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_reviews_analysis ON reviews(analysis_id);

-- ── Carbon Methodologies ──
CREATE TABLE IF NOT EXISTS carbon_methodologies (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  version TEXT NOT NULL,
  vegetation_type TEXT,
  crop_type TEXT,
  region TEXT,
  formula_config TEXT NOT NULL,
  source_reference TEXT,
  effective_date TEXT,
  active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL
);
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
CREATE INDEX IF NOT EXISTS idx_methodology_estimates_owner ON methodology_estimates(owner_user_id, audit_id);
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
CREATE TABLE IF NOT EXISTS sandbox_mrv_batches (
  id TEXT PRIMARY KEY,
  audit_id TEXT NOT NULL UNIQUE REFERENCES mrv_audits(id),
  project_id TEXT NOT NULL REFERENCES mrv_projects(id),
  farm_id TEXT NOT NULL REFERENCES farms(id),
  estimate_id TEXT NOT NULL REFERENCES methodology_estimates(id),
  owner_user_id TEXT NOT NULL,
  issued_by TEXT NOT NULL,
  evidence_code TEXT NOT NULL,
  demo_quantity REAL NOT NULL CHECK(demo_quantity > 0),
  is_sandbox INTEGER NOT NULL DEFAULT 1 CHECK(is_sandbox = 1),
  asset_type TEXT NOT NULL DEFAULT 'SANDBOX_MRV_UNIT' CHECK(asset_type = 'SANDBOX_MRV_UNIT'),
  network TEXT NOT NULL DEFAULT 'SEPOLIA' CHECK(network = 'SEPOLIA'),
  certified INTEGER NOT NULL DEFAULT 0 CHECK(certified = 0),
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
CREATE TABLE IF NOT EXISTS sandbox_marketplace_listings (
  id TEXT PRIMARY KEY,
  sandbox_batch_id TEXT NOT NULL REFERENCES sandbox_mrv_batches(id),
  created_by TEXT NOT NULL,
  demo_quantity REAL NOT NULL CHECK(demo_quantity > 0),
  demo_quantity_available REAL NOT NULL CHECK(demo_quantity_available >= 0),
  demo_price REAL NOT NULL CHECK(demo_price >= 0),
  demo_currency TEXT NOT NULL CHECK(demo_currency IN ('USD','INR')),
  status TEXT NOT NULL DEFAULT 'ACTIVE',
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sandbox_listings_status ON sandbox_marketplace_listings(status, created_at);

-- ── Credit Batches ──
CREATE TABLE IF NOT EXISTS credit_batches (
  id TEXT PRIMARY KEY,
  analysis_id TEXT NOT NULL REFERENCES analysis_results(id),
  methodology_id TEXT NOT NULL REFERENCES carbon_methodologies(id),
  farm_id TEXT NOT NULL REFERENCES farms(id),
  project_id TEXT,
  audit_id TEXT,
  owner_user_id TEXT,
  quantity_tco2e REAL,
  available_quantity REAL NOT NULL DEFAULT 0,
  retired_quantity REAL NOT NULL DEFAULT 0,
  issued_at TEXT,
  estimated_tco2e REAL,
  approved_tco2e REAL,
  status TEXT NOT NULL DEFAULT 'PENDING',
  approved_by TEXT,
  approved_at TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_credits_farm ON credit_batches(farm_id);

-- ── Marketplace Listings ──
CREATE TABLE IF NOT EXISTS marketplace_listings (
  id TEXT PRIMARY KEY,
  credit_batch_id TEXT NOT NULL REFERENCES credit_batches(id),
  seller_id TEXT NOT NULL,
  quantity_total REAL NOT NULL,
  quantity_available REAL NOT NULL,
  price_usd REAL NOT NULL,
  status TEXT NOT NULL DEFAULT 'ACTIVE',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_listings_seller ON marketplace_listings(seller_id);

-- ── Orders ──
CREATE TABLE IF NOT EXISTS orders (
  id TEXT PRIMARY KEY,
  listing_id TEXT NOT NULL REFERENCES marketplace_listings(id),
  buyer_id TEXT NOT NULL,
  quantity REAL NOT NULL,
  price_usd REAL NOT NULL,
  price_local REAL,
  currency TEXT DEFAULT 'USD',
  fx_rate REAL,
  fx_source TEXT,
  status TEXT NOT NULL DEFAULT 'CREATED',
  idempotency_key TEXT UNIQUE,
  provider_order_id TEXT,
  payment_id TEXT,
  created_at TEXT NOT NULL,
  completed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_orders_buyer ON orders(buyer_id);

-- ── Blockchain Transactions ──
CREATE TABLE IF NOT EXISTS blockchain_transactions (
  id TEXT PRIMARY KEY,
  credit_batch_id TEXT REFERENCES credit_batches(id),
  chain_id INTEGER NOT NULL,
  contract_address TEXT NOT NULL,
  wallet_address TEXT,
  tx_hash TEXT,
  block_number INTEGER,
  gas_used INTEGER,
  submitted_at TEXT,
  confirmed_at TEXT,
  status TEXT NOT NULL DEFAULT 'PENDING',
  token_id TEXT,
  tx_type TEXT NOT NULL DEFAULT 'MINT',
  idempotency_key TEXT UNIQUE,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_blockchain_batch ON blockchain_transactions(credit_batch_id);

-- ── Retirements ──
CREATE TABLE IF NOT EXISTS retirements (
  id TEXT PRIMARY KEY,
  credit_batch_id TEXT NOT NULL REFERENCES credit_batches(id),
  owner_id TEXT NOT NULL,
  quantity REAL NOT NULL,
  beneficiary TEXT,
  reason TEXT,
  blockchain_tx_id TEXT REFERENCES blockchain_transactions(id),
  retired_at TEXT NOT NULL,
  created_at TEXT NOT NULL,
  blockchain_status TEXT NOT NULL DEFAULT 'NOT_CONFIGURED',
  status TEXT NOT NULL DEFAULT 'RETIRED_OFFCHAIN',
  idempotency_key TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_retirements_owner ON retirements(owner_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_retirements_idempotency ON retirements(owner_id, credit_batch_id, idempotency_key);

-- ── FX Cache ──
CREATE TABLE IF NOT EXISTS fx_cache (
  base_currency TEXT NOT NULL,
  target_currency TEXT NOT NULL,
  rate REAL NOT NULL,
  provider TEXT NOT NULL,
  fetched_at TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  PRIMARY KEY(base_currency, target_currency)
);

-- ── Audit Log ──
CREATE TABLE IF NOT EXISTS audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id TEXT,
  action TEXT NOT NULL,
  entity_type TEXT,
  entity_id TEXT,
  details TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_log_user ON audit_log(user_id);

-- ── Sequence counters ──
CREATE TABLE IF NOT EXISTS sequences (
  name TEXT PRIMARY KEY,
  value INTEGER NOT NULL DEFAULT 0
);
INSERT OR IGNORE INTO sequences(name, value) VALUES ('farm', 0);
INSERT OR IGNORE INTO sequences(name, value) VALUES ('evidence', 0);

-- ── Legacy receipts ──
CREATE TABLE IF NOT EXISTS mrv_receipts (
  tx_hash TEXT NOT NULL, chain_id INTEGER NOT NULL,
  requested_by TEXT NOT NULL, data TEXT NOT NULL,
  PRIMARY KEY(tx_hash, chain_id, requested_by));
CREATE TABLE IF NOT EXISTS mrv_orders (
  id TEXT PRIMARY KEY, owner_id TEXT NOT NULL,
  request_key TEXT NOT NULL, data TEXT NOT NULL,
  UNIQUE(owner_id, request_key));
'''

@contextmanager
def database():
    from services.persistence import backend_name, postgres_database
    if backend_name() == 'supabase':
        with postgres_database() as conn:
            yield conn
        return
    default_db_path = str(Path(__file__).resolve().parents[1] / 'data/greenverse.sqlite3')
    path = Path(os.getenv('GREENVERSE_DB_PATH') or default_db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA journal_mode=WAL')
    try:
        conn.executescript(SCHEMA_SQL)
        from services.schema import initialize_local
        initialize_local(conn)
        review_columns = {row['name'] for row in conn.execute('PRAGMA table_info(mrv_reviews)')}
        for column in ('reviewer_user_id', 'rationale', 'reviewed_at'):
          if column not in review_columns:
            conn.execute(f'ALTER TABLE mrv_reviews ADD COLUMN {column} TEXT')
        batch_columns = {row['name'] for row in conn.execute('PRAGMA table_info(credit_batches)')}
        for column, kind in {'project_id': 'TEXT', 'audit_id': 'TEXT', 'owner_user_id': 'TEXT',
                   'quantity_tco2e': 'REAL', 'available_quantity': 'REAL NOT NULL DEFAULT 0',
                   'retired_quantity': 'REAL NOT NULL DEFAULT 0', 'issued_at': 'TEXT'}.items():
          if column not in batch_columns:
            conn.execute(f'ALTER TABLE credit_batches ADD COLUMN {column} {kind}')
        conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_credit_batch_audit ON credit_batches(audit_id) WHERE audit_id IS NOT NULL')
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def next_sequence(conn, name):
    """Atomically increment and return next sequence value."""
    row = conn.execute('UPDATE sequences SET value = value + 1 WHERE name=? RETURNING value', (name,)).fetchone()
    return row['value']

def generate_farm_id(conn):
    seq = next_sequence(conn, 'farm')
    return f"GRV-FARM-{seq:06d}"

def generate_evidence_id(conn):
    from datetime import datetime, timezone
    seq = next_sequence(conn, 'evidence')
    year = datetime.now(timezone.utc).year
    return f"GRV-EVD-{year}-{seq:06d}"

def log_action(conn, user_id, action, entity_type=None, entity_id=None, details=None):
    conn.execute(
        'INSERT INTO audit_log(user_id, action, entity_type, entity_id, details, created_at) VALUES (?,?,?,?,?,?)',
        (user_id, action, entity_type, entity_id,
         json.dumps(details) if details else None, utcnow()))

# ── Legacy compat ──
def project_for_user(project_id, user):
    from fastapi import HTTPException
    with database() as conn:
        row = conn.execute('SELECT * FROM mrv_projects WHERE id=?', (project_id,)).fetchone()
    if not row or (row['owner_id'] != user['id'] and user['role'] not in ('reviewer', 'admin')):
        raise HTTPException(404, {'code': 'PROJECT_NOT_FOUND', 'message': 'Project unavailable.'})
    return json.loads(row['data'])

def update_project_status(project_id, status):
    with database() as conn:
        row = conn.execute('SELECT data FROM mrv_projects WHERE id=?', (project_id,)).fetchone()
        if not row:
            return False
        project = json.loads(row['data'])
        project['status'] = status
        conn.execute('UPDATE mrv_projects SET data=? WHERE id=?',
                     (json.dumps(project, allow_nan=False), project_id))
    return True

def audit_for_user(audit_id, user):
    from fastapi import HTTPException
    with database() as conn:
        row = conn.execute('SELECT * FROM mrv_audits WHERE id=?', (audit_id,)).fetchone()
    if not row:
        raise HTTPException(404, {'code': 'AUDIT_NOT_FOUND', 'message': 'Audit unavailable.'})
    project_for_user(row['project_id'], user)
    return json.loads(row['data'])
