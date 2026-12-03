
import os
from pathlib import Path

from dotenv import load_dotenv

# Project directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load local environment settings
load_dotenv(PROJECT_ROOT / ".env")

# Assistant identity
APP_NAME = "47"
APP_VERSION = "1.0.0"

# Local AI configuration (Ollama)
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen3:1.7b"
)

# AI response settings
AI_TIMEOUT = 120

# Local voice configuration (Piper)
PIPER_ENABLED = True
PIPER_MODEL_DIR = PROJECT_ROOT / "voice" / "models"

# Application directories
DATA_DIR = PROJECT_ROOT / "data"
LOG_DIR = PROJECT_ROOT / "logs"
MEMORY_DIR = PROJECT_ROOT / "memory"

# Ensure essential directories exist
for directory in (DATA_DIR, LOG_DIR, MEMORY_DIR, PIPER_MODEL_DIR):
    directory.mkdir(parents=True, exist_ok=True)
