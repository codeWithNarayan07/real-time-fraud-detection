
import hashlib
import json
import os

from pathlib import Path

import joblib
import pandas as pd

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from arq import create_pool
from arq.connections import RedisSettings

from src.schemas import (
    TransactionRequest,
    FraudPredictionResponse,
)

from src.database import engine

from src.cache import (
    get_cached_prediction,
    set_cached_prediction,
)


# Project configuration
BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = (
    BASE_DIR / "models" / "fraud_detection_pre_transaction.pkl"
)

THRESHOLD = 0.80


# Load environment variables
load_dotenv(BASE_DIR / ".env")

REDIS_URL = os.getenv("REDIS_URL")

if not REDIS_URL:
    raise RuntimeError("REDIS_URL is missing from .env")


# Load trained ML model
if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

model = joblib.load(MODEL_PATH)


# Initialize FastAPI
app = FastAPI(
    title="Real-Time Fraud Detection API",
    description="Machine learning powered transaction fraud detection",
    version="1.0.0",
)


# Home endpoint
@app.get("/")
def home():
    return {
        "message": "Fraud Detection API is running!",
        "status": "online",
    }


# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "model_loaded": True,
    }


# Fraud prediction endpoint
@app.post(
    "/predict",
    response_model=FraudPredictionResponse,
)
async def predict_fraud(transaction: TransactionRequest):

    try:
        # 1. Prepare model features
        transaction_data = {
            "step": transaction.step,
            "amount": transaction.amount,
            "oldbalance_org": transaction.oldbalance_org,
            "oldbalance_dest": transaction.oldbalance_dest,
            "type_CASH_IN": int(
                transaction.transaction_type == "CASH_IN"
            ),
            "type_CASH_OUT": int(
                transaction.transaction_type == "CASH_OUT"
            ),
            "type_DEBIT": int(
                transaction.transaction_type == "DEBIT"
            ),
            "type_PAYMENT": int(
                transaction.transaction_type == "PAYMENT"
            ),
            "type_TRANSFER": int(
                transaction.transaction_type == "TRANSFER"
            ),
        }

        # Maintain exact feature order used during training
        features = pd.DataFrame(
            [transaction_data],
            columns=[
                "step",
                "amount",
                "oldbalance_org",
                "oldbalance_dest",
                "type_CASH_IN",
                "type_CASH_OUT",
                "type_DEBIT",
                "type_PAYMENT",
                "type_TRANSFER",
            ],
        )

        # 2. Generate Redis cache key
        cache_data = json.dumps(
            transaction_data,
            sort_keys=True,
        )

        cache_key = "fraud_prediction:" + hashlib.sha256(
            cache_data.encode()
        ).hexdigest()

        # 3. Check Redis cache
        cached_result = get_cached_prediction(cache_key)

        if cached_result is not None:

            probability = cached_result["fraud_probability"]

            print("Redis cache HIT!")

        else:

            # Run ML model if cache is empty
            probability = float(
                model.predict_proba(features)[0][1]
            )

            # Store prediction in Redis
            set_cached_prediction(
                cache_key,
                probability,
            )

            print("Redis cache MISS - Model prediction executed!")

        # 4. Determine fraud classification
        is_fraud = probability >= THRESHOLD

        if probability >= THRESHOLD:
            risk_level = "HIGH"

        elif probability >= 0.50:
            risk_level = "MEDIUM"

        else:
            risk_level = "LOW"

        # 5. Save transaction in PostgreSQL
        alert_id = None

        with engine.begin() as connection:

            transaction_result = connection.execute(
                text("""
                    INSERT INTO transactions (
                        step,
                        type,
                        amount,
                        oldbalance_org,
                        oldbalance_dest,
                        is_fraud,
                        is_flagged_fraud
                    )
                    VALUES (
                        :step,
                        :type,
                        :amount,
                        :oldbalance_org,
                        :oldbalance_dest,
                        :is_fraud,
                        :is_flagged_fraud
                    )
                    RETURNING transaction_id
                """),
                {
                    "step": transaction.step,
                    "type": transaction.transaction_type,
                    "amount": transaction.amount,
                    "oldbalance_org": transaction.oldbalance_org,
                    "oldbalance_dest": transaction.oldbalance_dest,
                    "is_fraud": is_fraud,
                    "is_flagged_fraud": is_fraud,
                },
            )

            transaction_id = transaction_result.scalar_one()

            # 6. Create fraud alert
            if is_fraud:

                alert_result = connection.execute(
                    text("""
                        INSERT INTO fraud_alerts (
                            transaction_id,
                            risk_score,
                            detection_reason,
                            status
                        )
                        VALUES (
                            :transaction_id,
                            :risk_score,
                            :detection_reason,
                            'OPEN'
                        )
                        RETURNING alert_id
                    """),
                    {
                        "transaction_id": transaction_id,
                        "risk_score": probability,
                        "detection_reason": (
                            f"Fraud probability {probability:.4f} "
                            f"exceeded threshold {THRESHOLD:.2f}"
                        ),
                    },
                )

                alert_id = alert_result.scalar_one()

        # 7. Queue fraud alert for background processing
        if alert_id is not None:

            redis_pool = await create_pool(
                RedisSettings.from_dsn(REDIS_URL)
            )

            try:

                await redis_pool.enqueue_job(
                    "process_fraud_alert",
                    alert_id,
                )

                print(
                    f"Fraud alert {alert_id} added to Redis queue!"
                )

            finally:

                await redis_pool.close()

        # 8. Return API response
        return FraudPredictionResponse(
            transaction_id=transaction_id,
            alert_id=alert_id,
            fraud_probability=round(probability, 4),
            risk_level=risk_level,
            is_fraud=is_fraud,
            threshold=THRESHOLD,
        )

    except Exception as error:

        print("Prediction or database error:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Prediction or database operation failed.",
        )
