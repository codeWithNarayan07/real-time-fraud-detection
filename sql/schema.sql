
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    step INTEGER NOT NULL,
    type VARCHAR(20) NOT NULL,
    amount NUMERIC(18, 2) NOT NULL,
    name_orig VARCHAR(30),
    oldbalance_org NUMERIC(18, 2),
    newbalance_orig NUMERIC(18, 2),
    name_dest VARCHAR(30),
    oldbalance_dest NUMERIC(18, 2),
    newbalance_dest NUMERIC(18, 2),
    is_fraud BOOLEAN NOT NULL DEFAULT FALSE,
    is_flagged_fraud BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS fraud_alerts (
    alert_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    transaction_id BIGINT NOT NULL REFERENCES transactions(transaction_id),
    risk_score NUMERIC(5, 4) NOT NULL,
    detection_reason TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'OPEN',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_transactions_step
ON transactions(step);

CREATE INDEX IF NOT EXISTS idx_transactions_type
ON transactions(type);

CREATE INDEX IF NOT EXISTS idx_transactions_fraud
ON transactions(is_fraud);

CREATE INDEX IF NOT EXISTS idx_fraud_alerts_status
ON fraud_alerts(status);
