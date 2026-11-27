
import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from dotenv import load_dotenv
from sqlalchemy import create_engine, text


# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Fraud Detection Dashboard",
    page_icon="🛡️",
    layout="wide",
)

st.title("🛡️ Real-Time Fraud Detection Dashboard")
st.caption("Transaction monitoring and fraud intelligence platform")


# --------------------------------------------------
# 2. DATABASE CONNECTION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    st.error("DATABASE_URL is missing from the .env file.")
    st.stop()


@st.cache_resource
def get_engine():
    return create_engine(DATABASE_URL)


engine = get_engine()


# --------------------------------------------------
# 3. LOAD DASHBOARD DATA
# --------------------------------------------------

@st.cache_data(ttl=10)
def load_dashboard_data():

    with engine.connect() as connection:

        # Overall transaction statistics
        stats = pd.read_sql(
            text("""
                SELECT
                    COUNT(*) AS total_transactions,
                    COUNT(*) FILTER (
                        WHERE is_fraud = TRUE
                    ) AS fraud_transactions,
                    COUNT(*) FILTER (
                        WHERE is_fraud = FALSE
                    ) AS legitimate_transactions,
                    COALESCE(SUM(amount), 0) AS total_amount
                FROM transactions
            """),
            connection,
        )

        # Fraud breakdown by transaction type
        fraud_by_type = pd.read_sql(
            text("""
                SELECT
                    type,
                    COUNT(*) AS total_transactions,
                    COUNT(*) FILTER (
                        WHERE is_fraud = TRUE
                    ) AS fraud_transactions
                FROM transactions
                GROUP BY type
                ORDER BY total_transactions DESC
            """),
            connection,
        )

        # Transaction activity by simulator step
        transaction_trends = pd.read_sql(
            text("""
                SELECT
                    step,
                    COUNT(*) AS total_transactions,
                    COUNT(*) FILTER (
                        WHERE is_fraud = TRUE
                    ) AS fraud_transactions
                FROM transactions
                GROUP BY step
                ORDER BY step
            """),
            connection,
        )

        # Recent fraud alerts
        recent_alerts = pd.read_sql(
            text("""
                SELECT
                    a.alert_id,
                    a.transaction_id,
                    t.type,
                    t.amount,
                    a.risk_score,
                    a.status,
                    a.created_at
                FROM fraud_alerts a
                JOIN transactions t
                    ON a.transaction_id = t.transaction_id
                ORDER BY a.alert_id DESC
                LIMIT 20
            """),
            connection,
        )

        # Alert status breakdown
        alert_status = pd.read_sql(
            text("""
                SELECT
                    status,
                    COUNT(*) AS total_alerts
                FROM fraud_alerts
                GROUP BY status
                ORDER BY total_alerts DESC
            """),
            connection,
        )

    return (
        stats,
        fraud_by_type,
        transaction_trends,
        recent_alerts,
        alert_status,
    )


# --------------------------------------------------
# 4. REFRESH DASHBOARD
# --------------------------------------------------

if st.sidebar.button("🔄 Refresh Dashboard"):

    load_dashboard_data.clear()
    st.rerun()


try:

    (
        stats,
        fraud_by_type,
        transaction_trends,
        recent_alerts,
        alert_status,
    ) = load_dashboard_data()

except Exception as error:

    st.error(f"Database error: {error}")
    st.stop()


# --------------------------------------------------
# 5. KPI METRICS
# --------------------------------------------------

total = int(stats.iloc[0]["total_transactions"])

fraud = int(stats.iloc[0]["fraud_transactions"])

legitimate = int(
    stats.iloc[0]["legitimate_transactions"]
)

total_amount = float(stats.iloc[0]["total_amount"])

fraud_rate = (
    (fraud / total) * 100
    if total > 0
    else 0
)

st.subheader("📊 Transaction Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Transactions",
    f"{total:,}",
)

col2.metric(
    "Fraudulent Transactions",
    f"{fraud:,}",
)

col3.metric(
    "Legitimate Transactions",
    f"{legitimate:,}",
)

col4.metric(
    "Fraud Rate",
    f"{fraud_rate:.3f}%",
)


col5, col6 = st.columns(2)

col5.metric(
    "Total Transaction Amount",
    f"{total_amount:,.2f}",
)

col6.metric(
    "Fraud Alerts",
    f"{int(alert_status['total_alerts'].sum()) if not alert_status.empty else 0:,}",
)


st.divider()


# --------------------------------------------------
# 6. TRANSACTION TYPE ANALYSIS
# --------------------------------------------------

st.subheader("📈 Transaction Type Analysis")

chart1, chart2 = st.columns(2)

with chart1:

    fig = px.bar(
        fraud_by_type,
        x="type",
        y="total_transactions",
        title="Transactions by Type",
        labels={
            "type": "Transaction Type",
            "total_transactions": "Number of Transactions",
        },
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
    )


with chart2:

    fig = px.bar(
        fraud_by_type,
        x="type",
        y="fraud_transactions",
        title="Fraudulent Transactions by Type",
        labels={
            "type": "Transaction Type",
            "fraud_transactions": "Fraud Count",
        },
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
    )


st.divider()


# --------------------------------------------------
# 7. TRANSACTION TRENDS
# --------------------------------------------------

st.subheader("📉 Transaction Activity Trends")

if not transaction_trends.empty:

    fig = px.line(
        transaction_trends,
        x="step",
        y=["total_transactions", "fraud_transactions"],
        title="Transaction Activity Over Simulator Steps",
        labels={
            "step": "Simulator Step",
            "value": "Number of Transactions",
            "variable": "Transaction Category",
        },
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
    )


st.divider()


# --------------------------------------------------
# 8. FRAUD ALERT STATUS
# --------------------------------------------------

st.subheader("🚨 Fraud Alert Monitoring")

alert_col1, alert_col2 = st.columns(2)

with alert_col1:

    if not alert_status.empty:

        fig = px.pie(
            alert_status,
            names="status",
            values="total_alerts",
            title="Fraud Alert Status Distribution",
            hole=0.45,
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

    else:

        st.info("No fraud alerts available yet.")


with alert_col2:

    st.markdown("#### Alert Summary")

    if not alert_status.empty:

        for _, row in alert_status.iterrows():

            st.metric(
                label=row["status"],
                value=int(row["total_alerts"]),
            )

    else:

        st.info("No alert records available.")


st.divider()


# --------------------------------------------------
# 9. RECENT FRAUD ALERTS
# --------------------------------------------------

st.subheader("🔍 Recent Fraud Alerts")

if not recent_alerts.empty:

    recent_alerts["risk_score"] = (
        recent_alerts["risk_score"].astype(float) * 100
    ).round(2)

    recent_alerts = recent_alerts.rename(
        columns={
            "alert_id": "Alert ID",
            "transaction_id": "Transaction ID",
            "type": "Transaction Type",
            "amount": "Amount",
            "risk_score": "Risk Score (%)",
            "status": "Status",
            "created_at": "Created At",
        }
    )

    st.dataframe(
        recent_alerts,
        use_container_width=True,
        hide_index=True,
    )

else:

    st.info("No fraud alerts found.")


# --------------------------------------------------
# 10. FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Real-Time Data Intelligence & Fraud Detection Platform | "
    "Powered by Python, Streamlit, Plotly and PostgreSQL"
)
