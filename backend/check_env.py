import psutil, os
for p in psutil.process_iter(['name', 'cmdline', 'pid']):
    try:
        if p.info['cmdline'] and 'uvicorn' in ' '.join(p.info['cmdline']):
            env = p.environ()
            print(f"PID {p.pid}:")
            print(f"SUPABASE_URL = {bool(env.get('SUPABASE_URL'))}")
            print(f"SUPABASE_SERVICE_KEY = {bool(env.get('SUPABASE_SERVICE_KEY'))}")
            print(f"SUPABASE_EVIDENCE_BUCKET = {env.get('SUPABASE_EVIDENCE_BUCKET')}")
    except Exception as e:
        pass
