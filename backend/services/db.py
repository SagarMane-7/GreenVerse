"""Deprecated storage compatibility module.

The GreenVerse MRV API uses :mod:`services.store` exclusively. This module is
kept import-safe for older callers and deliberately creates no database, seed
records, or marketplace state at import time.
"""
from services.store import database

def get_db():
    """Return the managed MRV connection context for legacy callers."""
    return database()

def init_db():
    """Initialize managed MRV tables explicitly when a legacy caller asks."""
    with database():
        pass
