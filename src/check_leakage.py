
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

df = pd.read_csv(
    BASE_DIR / "data" / "processed" / "ml_dataset.csv"
)

features = [
    "origin_balance_error",
    "origin_balance_change",
    "destination_balance_change",
    "amount",
    "oldbalance_org",
    "newbalance_orig",
]

for feature in features:
    print(f"\n========== {feature} ==========")

    print(
        df.groupby("is_fraud")[feature]
        .agg(["mean", "median", "min", "max"])
    )

    print("\nZero-value percentage:")
    print(
        df.groupby("is_fraud")[feature]
        .apply(lambda x: (x == 0).mean() * 100)
    )
