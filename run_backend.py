"""Launch the demo gateway, preserving deployment and local service overrides."""
import os
import sys
import subprocess

from app.layer2_5_keshav_client import KESHAV_SERVICE_URL
from app.layer5_bucket import BUCKET_SERVICE_URL


def main():
    defaults = {
        "BUCKET_SERVICE_URL": BUCKET_SERVICE_URL,
        "DGIC_SERVICE_URL": "https://dgic-3lah.onrender.com",
        "CORE_SERVICE_URL": "http://163.128.209.18:8004",
        "CET_SERVICE_URL": "https://sl-validator-cet.onrender.com",
        "KESHAV_SERVICE_URL": KESHAV_SERVICE_URL,
    }
    for name, url in defaults.items():
        os.environ.setdefault(name, url)
    subprocess.run([sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8000"], check=True)


if __name__ == "__main__":
    main()
