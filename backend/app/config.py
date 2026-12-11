import os
from pathlib import Path

from dotenv import load_dotenv

# The .env file sits in the project root, two folders above this file.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

DATABASE_URL = os.environ["DATABASE_URL"]
