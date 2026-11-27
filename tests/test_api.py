
from fastapi.testclient import TestClient

from src.main import app


client = TestClient(app)


# Test 1: Home endpoint
def test_home():

    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "online"


# Test 2: Health endpoint
def test_health():

    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["model_loaded"] is True


# Test 3: Invalid transaction input
def test_invalid_transaction():

    payload = {
        "step": 0,
        "amount": -500,
        "oldbalance_org": 500000,
        "oldbalance_dest": 0,
        "transaction_type": "INVALID",
    }

    response = client.post("/predict", json=payload)

    assert response.status_code == 422


# Test 4: Missing required fields
def test_missing_transaction_fields():

    payload = {
        "step": 100,
        "amount": 500000,
    }

    response = client.post("/predict", json=payload)

    assert response.status_code == 422


# Test 5: Fraud prediction and database integration
def test_fraud_prediction():

    payload = {
        "step": 300,
        "amount": 500000,
        "oldbalance_org": 500000,
        "oldbalance_dest": 0,
        "transaction_type": "TRANSFER",
    }

    response = client.post("/predict", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["transaction_id"] > 0
    assert 0 <= data["fraud_probability"] <= 1
    assert data["risk_level"] in ["LOW", "MEDIUM", "HIGH"]

    if data["is_fraud"]:
        assert data["alert_id"] is not None
    else:
        assert data["alert_id"] is None
