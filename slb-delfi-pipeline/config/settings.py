import os

"""
SLB DELFI Data Pipeline Configuration Matrix
Centralizes environmental topology variables for Object Storage Tiers (S3/MinIO) 
and local project filesystem routing paths.
"""

# Simulated Cloud Infrastructure Gateway Node (MinIO/S3)
S3_ENDPOINT = "http://localhost:9000"
_ENV_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
if os.path.exists(_ENV_FILE):
    with open(_ENV_FILE, encoding="utf-8") as _f:
        for _line in _f:
            if "=" in _line and not _line.lstrip().startswith("#"):
                _key, _value = _line.split("=", 1)
                os.environ.setdefault(_key.strip(), _value.strip())

# Identifiants MinIO : variables d'environnement ou fichier .env (voir .env.example)
AWS_ACCESS_KEY = os.environ.get("MINIO_ROOT_USER", "")
AWS_SECRET_KEY = os.environ.get("MINIO_ROOT_PASSWORD", "")
if not AWS_ACCESS_KEY or not AWS_SECRET_KEY:
    raise SystemExit("Définissez MINIO_ROOT_USER et MINIO_ROOT_PASSWORD (copiez .env.example en .env).")
BUCKET_NAME = "telemetry-data-lake"

# Local Filesystem Asset Path Routing Management
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

print(f"[CONFIG LOADED] Target Storage Node Gateway configured for endpoint: '{S3_ENDPOINT}'")
print(f"[CONFIG LOADED] Data directory established at: '{DATA_DIR}'")