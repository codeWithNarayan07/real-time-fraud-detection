
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing from .env")

engine = create_engine(DATABASE_URL)

OUTPUT_PATH = BASE_DIR / "data" / "processed" / "ml_dataset.csv"


def prepare_dataset():
    print("Preparing machine learning dataset...")

    query = """
        SELECT
            step,
            type,
            amount,
            oldbalance_org,
            newbalance_orig,
            oldbalance_dest,
            newbalance_dest,
            is_fraud
        FROM transactions
        WHERE is_fraud = TRUE
           OR (is_fraud = FALSE AND random() < 0.10)
    """

    with engine.connect() as connection:
        df = pd.read_sql_query(text(query), connection)

    print(f"Records selected: {len(df):,}")

    # Feature engineering
    df["origin_balance_change"] = (
        df["oldbalance_org"] - df["newbalance_orig"]
    )

    df["destination_balance_change"] = (
        df["newbalance_dest"] - df["oldbalance_dest"]
    )

    df["origin_balance_error"] = (
        df["oldbalance_org"]
        - df["amount"]
        - df["newbalance_orig"]
    )

    # Convert transaction type into numeric columns
    df = pd.get_dummies(
        df,
        columns=["type"],
        dtype=int
    )

    # Convert target label into integer
    df["is_fraud"] = df["is_fraud"].astype(int)

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(OUTPUT_PATH, index=False)

    print("\nDataset preparation completed!")
    print(f"Saved to: {OUTPUT_PATH}")
    print(f"Total records: {len(df):,}")

    print("\nFraud distribution:")
    print(df["is_fraud"].value_counts())

    print("\nFraud percentage:")
    print(
        round(df["is_fraud"].mean() * 100, 4),
        "%"
    )


if __name__ == "__main__":
    prepare_dataset()
