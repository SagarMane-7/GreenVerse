import os
import re

env_file = ".env"
env_example_file = ".env.example"

# Read existing .env
existing_env = {}
if os.path.exists(env_file):
    with open(env_file, 'r') as f:
        content = f.read()
        # Rename NEXT_PUBLIC_API_BASE to NEXT_PUBLIC_API_BASE_URL
        content = content.replace('NEXT_PUBLIC_API_BASE=', 'NEXT_PUBLIC_API_BASE_URL=')
        
        for line in content.split('\n'):
            line = line.strip()
            if line and not line.startswith('#'):
                parts = line.split('=', 1)
                if len(parts) == 2:
                    existing_env[parts[0]] = parts[1]
    
    with open(env_file, 'w') as f:
        f.write(content)

# Required variables
required_vars = [
    'NEXT_PUBLIC_SUPABASE_URL', 'NEXT_PUBLIC_SUPABASE_ANON_KEY',
    'SUPABASE_URL', 'SUPABASE_ANON_KEY', 'SUPABASE_SERVICE_KEY',
    'SUPABASE_DB_URL', 'SUPABASE_EVIDENCE_BUCKET',
    'GREENVERSE_DB_PATH', 'GEMINI_API_KEY',
    'RAZORPAY_KEY_ID', 'RAZORPAY_KEY_SECRET', 'RAZORPAY_WEBHOOK_SECRET',
    'ENABLE_RAZORPAY_TEST',
    'NEXT_PUBLIC_THIRDWEB_CLIENT_ID', 'THIRDWEB_SECRET_KEY',
    'THIRDWEB_ENGINE_URL', 'THIRDWEB_SERVER_WALLET',
    'BLOCKCHAIN_RPC_URL', 'NEXT_PUBLIC_BLOCKCHAIN_RPC_URL',
    'NEXT_PUBLIC_CHAIN_ID', 'CARBON_CONTRACT_ADDRESS', 'NEXT_PUBLIC_CARBON_CONTRACT_ADDRESS',
    'BLOCKCHAIN_PRIVATE_KEY', 'NEXT_PUBLIC_GREENTRADE_TOKEN_ADDRESS',
    'ENABLE_BLOCKCHAIN_READS',
    'FX_API_URL', 'FX_API_KEY', 'FX_PROVIDER_NAME', 'FX_CACHE_TTL_SECONDS',
    'GOOGLE_MAPS_API_KEY', 'SATELLITE_PROVIDER', 'ENABLE_PAID_SATELLITE',
    'AUDIT_TEMP_DIR', 'MAX_UPLOAD_BYTES', 'MAX_IMAGE_PIXELS', 'REQUESTS_PER_MINUTE',
    'GPS_MATCH_THRESHOLD_METERS', 'FRONTEND_URL', 'BACKEND_URL', 'NEXT_PUBLIC_API_BASE_URL',
    'CORS_ORIGINS',
    'HSV_HEALTHY_GREEN', 'HSV_YELLOW_STRESS', 'HSV_BROWN_STRESS',
    'EVIDENCE_SCORE_WEIGHTS', 'ENABLE_PROTOTYPE_CARBON_HEURISTIC',
    'QUALITY_DARK_MAX', 'QUALITY_BRIGHT_MIN', 'QUALITY_BLUR_MIN', 'QUALITY_CONTRAST_MIN',
    'PERCEPTUAL_DUPLICATE_MAX_DISTANCE', 'NDVI_VEGETATION_THRESHOLD', 'QUALITY_SCORE_WEIGHTS',
    'NEXT_PUBLIC_USDC_ADDRESS', 'GITHUB_TOKEN', 'APP_ENV', 'DATASTORE'
]

with open(env_file, 'a') as f:
    for var in required_vars:
        if var not in existing_env and var != 'NEXT_PUBLIC_API_BASE':
            f.write(f"{var}=\n")

# Create .env.example
example_content = """# GreenVerse: AI-based Digital Carbon Credit Verification and Validation System
# Copy to .env in the project root. Blank credentials mean unavailable.

# -----------------------------
# BACKEND / APP CONFIG
# -----------------------------
NEXT_PUBLIC_API_BASE_URL=
FRONTEND_URL=
BACKEND_URL=
CORS_ORIGINS=
AUDIT_TEMP_DIR=
MAX_UPLOAD_BYTES=
MAX_IMAGE_PIXELS=
REQUESTS_PER_MINUTE=
GPS_MATCH_THRESHOLD_METERS=
APP_ENV=
DATASTORE=

# -----------------------------
# SUPABASE / DATABASE
# -----------------------------
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_KEY=
SUPABASE_DB_URL=
SUPABASE_EVIDENCE_BUCKET=
GREENVERSE_DB_PATH=

# -----------------------------
# GEMINI / AI
# -----------------------------
GEMINI_API_KEY=

# -----------------------------
# RAZORPAY / PAYMENTS
# -----------------------------
RAZORPAY_KEY_ID=
RAZORPAY_KEY_SECRET=
RAZORPAY_WEBHOOK_SECRET=
ENABLE_RAZORPAY_TEST=

# -----------------------------
# THIRDWEB / WALLET
# -----------------------------
NEXT_PUBLIC_THIRDWEB_CLIENT_ID=
THIRDWEB_SECRET_KEY=
THIRDWEB_ENGINE_URL=
THIRDWEB_SERVER_WALLET=

# -----------------------------
# BLOCKCHAIN
# -----------------------------
BLOCKCHAIN_RPC_URL=
NEXT_PUBLIC_BLOCKCHAIN_RPC_URL=
NEXT_PUBLIC_CHAIN_ID=
CARBON_CONTRACT_ADDRESS=
NEXT_PUBLIC_CARBON_CONTRACT_ADDRESS=
BLOCKCHAIN_PRIVATE_KEY=
NEXT_PUBLIC_GREENTRADE_TOKEN_ADDRESS=
NEXT_PUBLIC_USDC_ADDRESS=
ENABLE_BLOCKCHAIN_READS=

# -----------------------------
# CURRENCY / FX
# -----------------------------
FX_API_URL=
FX_API_KEY=
FX_PROVIDER_NAME=
FX_CACHE_TTL_SECONDS=

# -----------------------------
# MAPS / SATELLITE
# -----------------------------
SATELLITE_PROVIDER=
GOOGLE_MAPS_API_KEY=
ENABLE_PAID_SATELLITE=

# -----------------------------
# FEATURE FLAGS & THRESHOLDS
# -----------------------------
HSV_HEALTHY_GREEN=
HSV_YELLOW_STRESS=
HSV_BROWN_STRESS=
EVIDENCE_SCORE_WEIGHTS=
ENABLE_PROTOTYPE_CARBON_HEURISTIC=
QUALITY_DARK_MAX=
QUALITY_BRIGHT_MIN=
QUALITY_BLUR_MIN=
QUALITY_CONTRAST_MIN=
PERCEPTUAL_DUPLICATE_MAX_DISTANCE=
NDVI_VEGETATION_THRESHOLD=
QUALITY_SCORE_WEIGHTS=

# -----------------------------
# MISC
# -----------------------------
GITHUB_TOKEN=
"""

with open(env_example_file, 'w') as f:
    f.write(example_content)

print("SUCCESS")
