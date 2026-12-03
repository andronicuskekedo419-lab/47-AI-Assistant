import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

APP_NAME = "47"
APP_VERSION = "1.1.0"

# Gemini cloud intelligence. Keep the API key only in the local .env file.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
AI_TIMEOUT = int(os.getenv("AI_TIMEOUT", "120"))

# Local Piper voice configuration.
PIPER_ENABLED = True
PIPER_MODEL_DIR = PROJECT_ROOT / "voice" / "models"

DATA_DIR = PROJECT_ROOT / "data"
LOG_DIR = PROJECT_ROOT / "logs"
MEMORY_DIR = PROJECT_ROOT / "memory"

for directory in (DATA_DIR, LOG_DIR, MEMORY_DIR, PIPER_MODEL_DIR):
    directory.mkdir(parents=True, exist_ok=True)
