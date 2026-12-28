import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

connection_params = {
    "host": os.getenv("POSTGRES_HOST", "127.0.0.1"),
    "port": int(os.getenv("POSTGRES_PORT", "55430")),
    "dbname": os.getenv("POSTGRES_DB", "bank"),
    "user": os.getenv("POSTGRES_USER", "bank"),
    "password": os.getenv("POSTGRES_PASSWORD", "bank_local"),
}
