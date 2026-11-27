
from arq.connections import RedisSettings
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

from pathlib import Path
import os


# Load environment variables
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")
REDIS_URL = os.getenv("REDIS_URL")


# Create database engine
engine = create_engine(DATABASE_URL)


# Background job: Process fraud alert
async def process_fraud_alert(ctx, alert_id: int):

    print(f"Processing fraud alert: {alert_id}")

    with engine.begin() as connection:

        connection.execute(
            text("""
                UPDATE fraud_alerts
                SET status = 'UNDER_REVIEW'
                WHERE alert_id = :alert_id
                  AND status = 'OPEN'
            """),
            {"alert_id": alert_id},
        )

    print(f"Fraud alert {alert_id} processed successfully.")

    return {
        "alert_id": alert_id,
        "status": "UNDER_REVIEW",
    }


# ARQ worker configuration
class WorkerSettings:

    functions = [process_fraud_alert]

    redis_settings = RedisSettings.from_dsn(REDIS_URL)
