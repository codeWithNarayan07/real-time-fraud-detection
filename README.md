# Real-Time Data Intelligence & Fraud Detection Platform

An end-to-end transaction intelligence platform that uses machine learning to identify potentially fraudulent financial transactions, store transaction data, generate fraud alerts, and display monitoring insights through an interactive dashboard.

## Project Overview

This project demonstrates a data engineering and machine learning pipeline for transaction fraud detection. It combines transaction data processing, PostgreSQL storage, machine learning predictions, REST API services, Redis caching, asynchronous alert processing, and dashboard visualization.

The platform uses the PaySim synthetic mobile-money transaction dataset.

**Important:** PaySim is a synthetic dataset. It does not contain real customer banking transactions.

## Key Features

- Processes and stores approximately 6.36 million transaction records.
- Performs transaction data analysis using Python and SQL.
- Trains a Random Forest fraud detection model.
- Uses pre-transaction features to predict potential fraud.
- Exposes predictions through a FastAPI REST API.
- Stores transactions and fraud alerts in PostgreSQL.
- Uses Redis to cache repeated prediction requests.
- Processes fraud alerts asynchronously using ARQ.
- Provides an interactive Streamlit dashboard with Plotly charts.
- Runs the services using Docker Compose.
- Includes automated API and cache tests.

## Technology Stack

| Component             | Technology                  |
| --------------------- | --------------------------- |
| Programming language  | Python                      |
| Data processing       | Pandas, NumPy               |
| Machine learning      | Scikit-learn, Random Forest |
| Database              | PostgreSQL                  |
| Cache                 | Redis                       |
| Backend API           | FastAPI                     |
| API server            | Uvicorn                     |
| Background processing | ARQ                         |
| Dashboard             | Streamlit                   |
| Data visualization    | Plotly                      |
| Database access       | SQLAlchemy, Psycopg         |
| Containerization      | Docker, Docker Compose      |
| Testing               | Pytest                      |

## System Architecture

```text
             PaySim Dataset
                    |
                    v
          Data Preparation
                    |
                    v
           PostgreSQL Database
                    |
                    v
        Data Analysis and SQL
                    |
                    v
          Machine Learning
          Random Forest Model
                    |
                    v
             FastAPI API
                    |
          +---------+---------+
          |                   |
          v                   v
      Redis Cache        PostgreSQL
          |              Transactions
          |              Fraud Alerts
          |                   |
          v                   v
      Prediction         ARQ Background
        Results             Worker
                              |
                              v
                       Alert Status Update

          PostgreSQL Database
                    |
                    v
           Streamlit Dashboard
                    |
                    v
             Plotly Charts
```

## Dataset

**Dataset:** PaySim Financial Dataset

**Source:** [PaySim Dataset on Kaggle](https://www.kaggle.com/datasets/ealaxi/paysim1)

The original dataset contains approximately 6.36 million transaction records and 11 columns.

Important fields include:

- `step` – simulator time step.
- `type` – transaction type.
- `amount` – transaction amount in dataset units.
- `nameOrig` – origin account identifier.
- `oldbalanceOrg` – origin account balance before the transaction.
- `newbalanceOrig` – origin account balance after the transaction.
- `nameDest` – destination account identifier.
- `oldbalanceDest` – destination account balance before the transaction.
- `newbalanceDest` – destination account balance after the transaction.
- `isFraud` – dataset fraud label.
- `isFlaggedFraud` – dataset flag indicating a flagged transaction.

### Original Dataset Statistics

| Metric                  |                 Value |
| ----------------------- | --------------------: |
| Total transactions      |             6,362,620 |
| Fraudulent transactions |                 8,213 |
| Legitimate transactions |             6,354,407 |
| Fraud percentage        | Approximately 0.1291% |
| Missing values          |                     0 |

The original dataset was imported into PostgreSQL in chunks of 50,000 records.

### Machine Learning Dataset

A separate prepared dataset was created for model training. It contains 644,197 records, including all 8,213 fraud records and a sampled subset of legitimate records.

Its fraud prevalence is approximately 1.275%, which is different from the original dataset's fraud prevalence.

## Machine Learning Model

A Random Forest classifier was trained using pre-transaction features.

The model uses information available before the transaction, rather than relying on post-transaction balance changes.

### Input Features

- Transaction step
- Transaction amount
- Origin account balance before the transaction
- Destination account balance before the transaction
- Transaction type indicators

### Model Evaluation

The pre-transaction model achieved the following results at a classification threshold of 0.80:

| Metric    | Result |
| --------- | -----: |
| Precision | 0.8905 |
| Recall    | 0.8758 |
| F1-score  | 0.8831 |
| ROC-AUC   | 0.9988 |
| PR-AUC    | 0.9467 |

These results are from a test split of the prepared, downsampled dataset. They should not be interpreted as guaranteed real-world banking performance. In particular, precision can change substantially when the model is evaluated at the original dataset's much lower fraud prevalence.

The model is a fraud-risk prediction tool, not proof that a transaction is fraudulent.

### Model File

The trained model is stored at:

`models/fraud_detection_pre_transaction.pkl`

## Backend API

The application uses FastAPI to expose the fraud prediction functionality.

### Available Endpoints

| Method | Endpoint   | Purpose                        |
| ------ | ---------- | ------------------------------ |
| GET    | `/`        | API welcome/status             |
| GET    | `/health`  | Health check and model status  |
| POST   | `/predict` | Predict transaction fraud risk |

Interactive API documentation is available through Swagger UI.

When running locally or through Docker:

`http://localhost:8000/docs`

### Example Prediction Request

```json
{
  "step": 300,
  "amount": 500000,
  "oldbalance_org": 500000,
  "oldbalance_dest": 0,
  "transaction_type": "TRANSFER"
}
```

### Example Prediction Response

```json
{
  "transaction_id": 6362629,
  "alert_id": 9,
  "fraud_probability": 0.9963,
  "risk_level": "HIGH",
  "is_fraud": true,
  "threshold": 0.8
}
```

The example demonstrates a high-risk prediction. Transaction IDs and prediction values may differ when the application is run again.

## Fraud Detection and Alert Processing

The prediction workflow is:

1. A transaction is submitted through the API.
2. The application checks Redis for a cached prediction.
3. If no cached prediction exists, the Random Forest model generates a fraud probability.
4. The application assigns a risk level.
5. The transaction is stored in PostgreSQL.
6. If the prediction crosses the configured threshold, a fraud alert is created.
7. The alert is queued for background processing.
8. The ARQ worker updates the alert status to `UNDER_REVIEW`.

The current configured fraud threshold is **0.80**.

Risk levels:

- HIGH: probability greater than or equal to 0.80.
- MEDIUM: probability greater than or equal to 0.50 and below 0.80.
- LOW: probability below 0.50.

The prediction is a model-generated result, not a verified fraud investigation outcome.

## Database Design

The PostgreSQL database contains two main tables.

### transactions

Stores transaction information, including:

- Transaction ID
- Step
- Transaction type
- Amount
- Origin and destination account identifiers
- Account balances
- Fraud label or prediction flag
- Creation timestamp

### fraud_alerts

Stores generated fraud alerts, including:

- Alert ID
- Related transaction ID
- Risk score
- Detection reason
- Alert status
- Creation timestamp

Indexes are created on frequently queried transaction and alert fields.

**Note:** The imported PaySim records contain dataset ground-truth labels, while records submitted through the prediction API contain model-generated predictions. These two sources should not be confused.

## Redis Caching

Redis is used to cache fraud prediction results.

- A SHA-256 hash of the transaction input is used as the cache key.
- Repeated identical requests can reuse a cached prediction.
- Cache expiration is configured for 300 seconds (5 minutes).

This reduces repeated model inference for identical inputs. Each API request is still recorded as a transaction.

## Interactive Dashboard

The dashboard is implemented using **Streamlit and Plotly**.

It displays:

- Total transactions
- Fraudulent transaction count
- Legitimate transaction count
- Fraud rate
- Total transaction amount
- Transaction type analysis
- Fraudulent transactions by transaction type
- Transaction activity across simulator steps
- Fraud alert status distribution
- Recent fraud alerts

Dashboard address:

`http://localhost:8501`

The dashboard is connected to PostgreSQL and reads the stored transaction and alert information.

## Project Structure

```text
real-time-fraud-detection/
│
├── dashboard/
│   └── app.py
│
├── data/
│   ├── raw/
│   └── processed/
│
├── docs/
│
├── models/
│   └── fraud_detection_pre_transaction.pkl
│
├── outputs/
│
├── sql/
│   ├── schema.sql
│   └── analytics.sql
│
├── src/
│   ├── database.py
│   ├── cache.py
│   ├── schemas.py
│   ├── main.py
│   ├── worker.py
│   ├── import_data.py
│   ├── prepare_ml_data.py
│   ├── train_model.py
│   └── train_pre_transaction_model.py
│
├── tests/
│   ├── test_api.py
│   └── test_cache.py
│
├── .dockerignore
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Installation and Execution

### Prerequisites

- Python 3.13
- Docker Desktop
- Docker Compose

### Run with Docker Compose

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd real-time-fraud-detection
```

Create a `.env` file in the project root with your local development configuration:

```env
DATABASE_URL=postgresql+psycopg://fraud_user:YOUR_PASSWORD@localhost:5433/fraud_detection
REDIS_URL=redis://localhost:6379/0
```

Use the matching database credentials configured in your Docker Compose file. Do not commit `.env` or real credentials to GitHub.

Build the services:

```bash
docker compose build
```

Start the platform:

```bash
docker compose up -d
```

Check running containers:

```bash
docker compose ps
```

View service logs:

```bash
docker compose logs --tail 50
```

Stop the application:

```bash
docker compose down
```

This command does not remove named database volumes. Do not use `docker compose down -v` unless you intentionally want to remove the stored Docker volumes.

### Application URLs

| Service                   | Address                    |
| ------------------------- | -------------------------- |
| FastAPI                   | http://localhost:8000      |
| Swagger API documentation | http://localhost:8000/docs |
| Streamlit dashboard       | http://localhost:8501      |
| PostgreSQL                | localhost:5433             |
| Redis                     | localhost:6379             |

## Testing

Automated tests are written using Pytest.

Run the tests:

```bash
python -m pytest -v
```

The current test suite contains seven tests covering:

- API home endpoint
- API health endpoint
- Invalid transaction validation
- Missing transaction fields
- Fraud prediction endpoint
- Redis cache set and get
- Redis cache miss

**Latest recorded test result:** 7 passed.

## 📸 Project Screenshots

### 1. API Health Check

![API Health](docs/screenshots/01-api-health.png)

### 2. Fraud Prediction API

![Fraud Prediction](docs/screenshots/02-fraud-prediction.png)

### 3. Dashboard Overview

![Dashboard Overview](docs/screenshots/03-dashboard-overview.png)

### 4. Fraud Alert Monitoring

![Fraud Alerts](docs/screenshots/04-fraud-alerts.png)

### 5. Docker Containers

![Docker Containers](docs/screenshots/05-docker-containers.png)

## Limitations and Future Improvements

- The dataset is synthetic and does not represent real banking activity.
- The training dataset uses downsampling, so the class distribution differs from the original dataset.
- Model performance needs validation on realistic, independently collected transaction data.
- Fraud predictions require human or additional system verification before being treated as confirmed fraud.
- The current dashboard uses Streamlit rather than Power BI or a custom HTML/CSS frontend.
- The background worker currently uses synchronous database operations inside an asynchronous task.
- Further improvements could include model monitoring, improved alert management, authentication, role-based access, and more robust background-job recovery.

## Project Objective

The objective is to demonstrate an integrated data intelligence and fraud detection workflow combining data engineering, advanced SQL, machine learning, REST API development, caching, asynchronous processing, dashboard visualization, automated testing, and containerization.

---

**Project:** Real-Time Data Intelligence & Fraud Detection Platform  
**Primary language:** Python  
**Database:** PostgreSQL  
**Machine Learning:** Random Forest  
**API:** FastAPI  
**Dashboard:** Streamlit and Plotly  
**Deployment:** Docker Compose
