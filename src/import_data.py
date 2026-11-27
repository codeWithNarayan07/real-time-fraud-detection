
import os
from pathlib import Path
from io import StringIO

import pandas as pd
import psycopg
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

CSV_PATH = BASE_DIR / "data" / "raw" / "transactions.csv"
DATABASE_URL = make_url(os.getenv("DATABASE_URL"))

BATCH_SIZE = 50_000

COLUMNS = [
    "step",
    "type",
    "amount",
    "nameOrig",
    "oldbalanceOrg",
    "newbalanceOrig",
    "nameDest",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
    "isFlaggedFraud",
]

COPY_SQL = """
COPY transactions (
    step, type, amount, name_orig,
    oldbalance_org, newbalance_orig,
    name_dest, oldbalance_dest, newbalance_dest,
    is_fraud, is_flagged_fraud
)
FROM STDIN WITH (FORMAT CSV, NULL '')
"""


def main():
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {CSV_PATH}")

    connection = psycopg.connect(
        host=DATABASE_URL.host,
        port=DATABASE_URL.port,
        dbname=DATABASE_URL.database,
        user=DATABASE_URL.username,
        password=DATABASE_URL.password,
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM transactions")
            existing_count = cursor.fetchone()[0]

        if existing_count > 0:
            raise RuntimeError(
                f"Transactions table already contains {existing_count} rows. "
                "Import cancelled to prevent duplicates."
            )

        total_imported = 0

        for chunk in pd.read_csv(
            CSV_PATH,
            chunksize=BATCH_SIZE
        ):
            chunk = chunk[COLUMNS].copy()

            chunk = chunk.rename(columns={
                "nameOrig": "nameOrig",
                "oldbalanceOrg": "oldbalanceOrg",
                "newbalanceOrig": "newbalanceOrig",
                "nameDest": "nameDest",
                "oldbalanceDest": "oldbalanceDest",
                "newbalanceDest": "newbalanceDest",
                "isFraud": "isFraud",
                "isFlaggedFraud": "isFlaggedFraud",
            })

            buffer = StringIO()
            chunk.to_csv(
                buffer,
                index=False,
                header=False
            )
            buffer.seek(0)

            with connection.cursor() as cursor:
                with cursor.copy(COPY_SQL) as copy:
                    copy.write(buffer.getvalue())

            connection.commit()

            total_imported += len(chunk)
            print(f"Imported: {total_imported:,} records")

        print("\nData import completed!")
        print(f"Total records imported: {total_imported:,}")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
