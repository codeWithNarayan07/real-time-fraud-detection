
from typing import Optional

from pydantic import BaseModel, Field


class TransactionRequest(BaseModel):
    step: int = Field(ge=1)
    amount: float = Field(ge=0)
    oldbalance_org: float = Field(ge=0)
    oldbalance_dest: float = Field(ge=0)

    transaction_type: str = Field(
        pattern="^(CASH_IN|CASH_OUT|DEBIT|PAYMENT|TRANSFER)$"
    )


class FraudPredictionResponse(BaseModel):
    transaction_id: int
    alert_id: Optional[int] = None
    fraud_probability: float
    risk_level: str
    is_fraud: bool
    threshold: float
