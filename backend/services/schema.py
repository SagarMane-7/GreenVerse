"""Additive dev schema. PostgreSQL uses the checked-in Supabase migration."""
EXTRA_SQL = '''
CREATE TABLE IF NOT EXISTS holdings (
 owner_id TEXT NOT NULL, credit_batch_id TEXT NOT NULL REFERENCES credit_batches(id),
 quantity REAL NOT NULL CHECK(quantity >= 0), retired REAL NOT NULL DEFAULT 0 CHECK(retired >= 0),
 PRIMARY KEY(owner_id, credit_batch_id));
CREATE TABLE IF NOT EXISTS operation_keys (
 owner_id TEXT NOT NULL, request_key TEXT NOT NULL, operation TEXT NOT NULL,
 payload TEXT NOT NULL, result TEXT NOT NULL, PRIMARY KEY(owner_id, request_key));
CREATE TABLE IF NOT EXISTS rewards (
 user_id TEXT PRIMARY KEY, points INTEGER NOT NULL DEFAULT 0 CHECK(points >= 0), updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reward_events (
 id TEXT PRIMARY KEY, user_id TEXT NOT NULL, action TEXT NOT NULL, entity_id TEXT NOT NULL,
 points INTEGER NOT NULL, created_at TEXT NOT NULL, UNIQUE(user_id, action, entity_id));
CREATE TABLE IF NOT EXISTS payments (
 id TEXT PRIMARY KEY, order_id TEXT NOT NULL UNIQUE REFERENCES orders(id),
 provider_payment_id TEXT NOT NULL UNIQUE, data TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS evidence_submissions (
 id TEXT PRIMARY KEY, evidence_code TEXT NOT NULL UNIQUE, farm_id TEXT NOT NULL REFERENCES farms(id),
 audit_id TEXT NOT NULL UNIQUE REFERENCES mrv_audits(id), owner_id TEXT NOT NULL,
 data TEXT NOT NULL, created_at TEXT NOT NULL);
'''

ADDITIONS = {
 'farms': {'farm_code': 'TEXT', 'area_hectares': 'REAL', 'crop_type_source': "TEXT DEFAULT 'USER_PROVIDED'", 'project_id': 'TEXT'},
 'methodology_estimates': {'validation_status': "TEXT NOT NULL DEFAULT 'NOT_REQUESTED'"},
 'retirements': {'blockchain_status': "TEXT DEFAULT 'NOT_CONFIGURED'", 'status': "TEXT DEFAULT 'RETIRED_OFFCHAIN'", 'idempotency_key': "TEXT DEFAULT ''"},
}

def initialize_local(conn):
    conn.executescript(EXTRA_SQL)
    for table, columns in ADDITIONS.items():
        present = {r['name'] for r in conn.execute(f'PRAGMA table_info({table})')}
        for column, kind in columns.items():
            if column not in present:
                conn.execute(f'ALTER TABLE {table} ADD COLUMN {column} {kind}')
    conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS farms_code ON farms(farm_code)')
    conn.commit()
