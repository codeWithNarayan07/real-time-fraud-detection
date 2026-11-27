
import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).resolve().parent.parent / ".env"

print("ENV file exists:", env_path.exists())

load_dotenv(env_path, override=True)

url = os.getenv("DATABASE_URL")

print("Database URL loaded:", bool(url))
print("Database username:", url.split("://")[1].split(":")[0] if url else "Missing")
print("Database password matches:", "fraud_pass_2026" in url if url else False)
print("Redis URL loaded:", bool(os.getenv("REDIS_URL")))
