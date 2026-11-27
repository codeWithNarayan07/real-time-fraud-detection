
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from redis import Redis

# Load the project's .env file explicitly
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

DATABASE_URL = os.getenv("DATABASE_URL")
REDIS_URL = os.getenv("REDIS_URL")

if not DATABASE_URL or not REDIS_URL:
    raise ValueError("Database or Redis configuration is missing.")

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

redis_client = Redis.from_url(
    REDIS_URL,
    decode_responses=True
)


def test_postgres():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT version()"))
        print("PostgreSQL connected successfully!")
        print(result.scalar())


def test_redis():
    if redis_client.ping():
        print("Redis connected successfully!")


if __name__ == "__main__":
    test_postgres()
    test_redis()
