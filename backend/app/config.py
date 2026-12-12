import os
from pathlib import Path

from dotenv import load_dotenv

# The .env file sits in the project root, two folders above this file.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

DATABASE_URL = os.environ["DATABASE_URL"]

# At most RATE_LIMIT_POSTS posts per person in any RATE_LIMIT_WINDOW_SECONDS.
RATE_LIMIT_POSTS = int(os.environ.get("RATE_LIMIT_POSTS", "5"))
RATE_LIMIT_WINDOW_SECONDS = int(os.environ.get("RATE_LIMIT_WINDOW_SECONDS", "60"))
