
from pathlib import Path

import joblib
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    average_precision_score,
    roc_auc_score,
    precision_score,
    recall_score,
    f1_score,
)

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data" / "processed" / "ml_dataset.csv"
MODEL_PATH = BASE_DIR / "models" / "fraud_detection_pre_transaction.pkl"


def main():
    print("Loading dataset...")

    df = pd.read_csv(DATA_PATH)

    feature_columns = [
        "step",
        "amount",
        "oldbalance_org",
        "oldbalance_dest",
        "type_CASH_IN",
        "type_CASH_OUT",
        "type_DEBIT",
        "type_PAYMENT",
        "type_TRANSFER",
    ]

    X = df[feature_columns]
    y = df["is_fraud"]

    print("Features used:", len(feature_columns))

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y,
    )

    print("\nTraining pre-transaction model...")

    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=12,
        min_samples_leaf=5,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(X_train, y_train)

    print("\nModel training completed!")

    # Generate fraud probabilities
    probabilities = model.predict_proba(X_test)[:, 1]

    # Analyse different prediction thresholds
    print("\n========== THRESHOLD ANALYSIS ==========")

    for threshold in [0.30, 0.50, 0.60, 0.70, 0.80, 0.90]:

        predictions_at_threshold = (
            probabilities >= threshold
        ).astype(int)

        tn, fp, fn, tp = confusion_matrix(
            y_test,
            predictions_at_threshold,
        ).ravel()

        print(f"\nThreshold: {threshold}")
        print("Precision:", round(
            precision_score(
                y_test,
                predictions_at_threshold,
                zero_division=0,
            ), 4
        ))
        print("Recall:", round(
            recall_score(
                y_test,
                predictions_at_threshold,
                zero_division=0,
            ), 4
        ))
        print("F1 Score:", round(
            f1_score(
                y_test,
                predictions_at_threshold,
                zero_division=0,
            ), 4
        ))
        print("False Positives:", fp)
        print("Missed Frauds:", fn)

    # Standard evaluation at threshold 0.50
    predictions = (probabilities >= 0.50).astype(int)

    print("\n========== PRE-TRANSACTION MODEL ==========")

    print("\nClassification Report:")
    print(
        classification_report(
            y_test,
            predictions,
            target_names=["Legitimate", "Fraud"],
            zero_division=0,
        )
    )

    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, predictions))

    print("\nROC-AUC:", round(
        roc_auc_score(y_test, probabilities), 4
    ))

    print("PR-AUC:", round(
        average_precision_score(y_test, probabilities), 4
    ))

    # Feature importance
    importance = pd.DataFrame({
        "feature": X.columns,
        "importance": model.feature_importances_,
    }).sort_values("importance", ascending=False)

    print("\nFeature Importance:")
    print(importance.to_string(index=False))

    # Save model
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    print("\nModel saved:", MODEL_PATH)


if __name__ == "__main__":
    main()
