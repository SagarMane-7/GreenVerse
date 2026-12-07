"""Centralized configuration with capability status."""
import os
from dotenv import load_dotenv
load_dotenv()


def _env(key, default):
    value = os.getenv(key)
    return default if value in (None, "") else value


def _bool(key, default="false"):
    return _env(key, default).lower() == "true"


def _int(key, default):
    try: return int(_env(key, str(default)))
    except (ValueError, TypeError): return default


def _float(key, default):
    try: return float(_env(key, str(default)))
    except (ValueError, TypeError): return default

# ── Supabase ──
SUPABASE_URL = _env("SUPABASE_URL", "")
SUPABASE_ANON_KEY = _env("SUPABASE_ANON_KEY", "")
SUPABASE_SERVICE_KEY = _env("SUPABASE_SERVICE_KEY", "")

# ── Paths ──
GREENVERSE_DB_PATH = _env("GREENVERSE_DB_PATH", "data/greenverse.sqlite3")
AUDIT_TEMP_DIR = _env("AUDIT_TEMP_DIR", "temp_audit_files")

# ── Limits ──
MAX_UPLOAD_BYTES = _int("MAX_UPLOAD_BYTES", 20971520)
MAX_IMAGE_PIXELS = _int("MAX_IMAGE_PIXELS", 16000000)
REQUESTS_PER_MINUTE = _int("REQUESTS_PER_MINUTE", 120)
GPS_MATCH_THRESHOLD_METERS = _float("GPS_MATCH_THRESHOLD_METERS", 500)

# ── Satellite ──
GOOGLE_MAPS_API_KEY = _env("GOOGLE_MAPS_API_KEY", "")
ENABLE_PAID_SATELLITE = _bool("ENABLE_PAID_SATELLITE")

# ── Blockchain ──
BLOCKCHAIN_ENABLED = _bool("ENABLE_BLOCKCHAIN_READS")
BLOCKCHAIN_RPC_URL = _env("BLOCKCHAIN_RPC_URL", "")
CHAIN_ID = _int("CHAIN_ID", 0)
CARBON_CONTRACT_ADDRESS = _env("CARBON_CONTRACT_ADDRESS", "")
BLOCKCHAIN_PRIVATE_KEY = _env("BLOCKCHAIN_PRIVATE_KEY", "")
BLOCKCHAIN_CONFIRMATIONS = _int("BLOCKCHAIN_CONFIRMATIONS", 12)

# ── Payments ──
RAZORPAY_KEY_ID = _env("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = _env("RAZORPAY_KEY_SECRET", "")
ENABLE_RAZORPAY_TEST = _bool("ENABLE_RAZORPAY_TEST")

# ── Currency ──
FX_API_KEY = _env("FX_API_KEY", "")
FX_API_URL = _env("FX_API_URL", "")

# ── Feature Capabilities ──
def capabilities():
    return {
        "supabase": bool(SUPABASE_URL and SUPABASE_ANON_KEY),
        "image_analysis": True,
        "currency": bool(FX_API_KEY) or bool(os.getenv("FX_API_URL")),
        "payments": bool(RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET and ENABLE_RAZORPAY_TEST),
        "blockchain": bool(BLOCKCHAIN_ENABLED and BLOCKCHAIN_RPC_URL and CHAIN_ID and CARBON_CONTRACT_ADDRESS),
        "satellite": bool(GOOGLE_MAPS_API_KEY and ENABLE_PAID_SATELLITE),
    }
