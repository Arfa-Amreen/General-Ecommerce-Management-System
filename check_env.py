
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

env_file = BASE_DIR / ".env"

print("Checking .env file...")

print("File exists:", env_file.is_file())

load_dotenv(env_file, override=True)

print("DB_USER loaded:", bool(os.getenv("DB_USER")))
print("DB_PASSWORD loaded:", bool(os.getenv("DB_PASSWORD")))
print("DB_DSN loaded:", bool(os.getenv("DB_DSN")))
