import os
from pathlib import Path

from dotenv import load_dotenv

# The .env file sits in the project root, two folders above this file.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

DATABASE_URL = os.environ["DATABASE_URL"]

# At most RATE_LIMIT_POSTS posts per person in any RATE_LIMIT_WINDOW_SECONDS.
RATE_LIMIT_POSTS = int(os.environ.get("RATE_LIMIT_POSTS", "5"))
RATE_LIMIT_WINDOW_SECONDS = int(os.environ.get("RATE_LIMIT_WINDOW_SECONDS", "60"))

# The AI check. With no key the app uses a small fake checker instead of Gemini.
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
AI_CHECK_TIMEOUT_SECONDS = float(os.environ.get("AI_CHECK_TIMEOUT_SECONDS", "10"))
AI_CHECK_RETRIES = int(os.environ.get("AI_CHECK_RETRIES", "1"))

# Live updates: how often each open stream checks for new events, and how long events are kept.
EVENTS_POLL_SECONDS = float(os.environ.get("EVENTS_POLL_SECONDS", "1"))
EVENTS_KEEP_HOURS = int(os.environ.get("EVENTS_KEEP_HOURS", "24"))
