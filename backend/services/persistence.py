"""Database adapter. Production never silently falls back to a local database.

Use a Supabase PostgreSQL session-pooler connection, with the migration applied
before deployment. Domain SQL is shared so locking and business rules do not fork.
"""
import os
from contextlib import contextmanager
from fastapi import HTTPException


def backend_name():
    production = (os.getenv('APP_ENV') or 'development').lower() == 'production'
    name = (os.getenv('DATASTORE') or ('supabase' if production else 'sqlite'))
    if name not in ('sqlite', 'supabase') or (production and name != 'supabase'):
        raise HTTPException(503, {'code': 'NOT_CONFIGURED', 'message': 'Production requires the Supabase datastore.'})
    return name


class PostgresConnection:
    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, params=()):
        if sql.strip().upper() == 'BEGIN IMMEDIATE':
            # Serializes mutation workflows across workers, including read-modify-write
            # legacy JSON rows. All write workflows must acquire this same lock.
            return self.conn.execute('SELECT pg_advisory_xact_lock(73429101)')
        # Application statements use bound qmark parameters, never user-built SQL.
        return self.conn.execute(sql.replace('?', '%s'), params)

    def executescript(self, _sql):
        # Production schema is applied through the checked-in Supabase migration.
        return None


_pool = None

@contextmanager
def postgres_database():
    global _pool
    url = os.getenv('SUPABASE_DB_URL', '')
    if not url:
        raise HTTPException(503, {'code': 'NOT_CONFIGURED', 'message': 'Supabase database connection is not configured.'})
    try:
        import psycopg
        import psycopg_pool
        from psycopg.rows import dict_row
    except ImportError:
        raise HTTPException(503, {'code': 'NOT_CONFIGURED', 'message': 'PostgreSQL driver is not installed.'})
    try:
        if _pool is None:
            _pool = psycopg_pool.ConnectionPool(
                url,
                min_size=1,
                max_size=20,
                kwargs={'row_factory': dict_row, 'connect_timeout': 10, 'sslmode': 'require', 'prepare_threshold': None, 'options': '-c search_path=greenverse,public -c statement_timeout=20000'}
            )
        with _pool.connection() as conn:
            yield PostgresConnection(conn)
    except Exception:
        raise HTTPException(503, {'code': 'DATABASE_UNAVAILABLE', 'message': 'Supabase storage is unavailable; retry or contact the operator.'})
