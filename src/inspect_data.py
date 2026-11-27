
import pandas as pd
from pathlib import Path

DATA_PATH = Path("data/raw/transactions.csv")

print("Loading PaySim dataset...")

df = pd.read_csv(DATA_PATH)

print("\n========== DATASET OVERVIEW ==========")
print("Total records:", len(df))
print("Total columns:", len(df.columns))

print("\n========== COLUMN NAMES ==========")
print(df.columns.tolist())

print("\n========== DATA TYPES ==========")
print(df.dtypes)

print("\n========== MISSING VALUES ==========")
print(df.isnull().sum())

print("\n========== FRAUD DISTRIBUTION ==========")
print(df["isFraud"].value_counts())
print("\nFraud percentage:")
print(df["isFraud"].value_counts(normalize=True) * 100)

print("\n========== DUPLICATE RECORDS ==========")
print(df.duplicated().sum())

print("\n========== FIRST 5 RECORDS ==========")
print(df.head())
