"""
Application configuration loaded from environment variables.
Supports .env file for local development.
"""

import os
from pathlib import Path


# --- Base paths ---
BASE_DIR = Path(__file__).resolve().parent.parent

# --- Database (REQ-SHORT-003: persistent storage) ---
DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'url_shortener.db'}")

# --- Application ---
BASE_URL: str = os.getenv("BASE_URL", "http://localhost:8000")

# --- Rate limiting (NFR-SHORT-004) ---
RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "100"))

# --- Malicious URL blocklist (REQ-SHORT-007) ---
BLOCKLIST_PATH: str = os.getenv("BLOCKLIST_PATH", str(BASE_DIR / "blocklist.txt"))
