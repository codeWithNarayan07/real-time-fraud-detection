
-- 1. Overall transaction statistics
SELECT
    COUNT(*) AS total_transactions,
    SUM(amount) AS total_transaction_amount,
    AVG(amount) AS average_transaction_amount,
    COUNT(*) FILTER (WHERE is_fraud) AS fraud_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE is_fraud) / COUNT(*),
        4
    ) AS fraud_percentage
FROM transactions;


-- 2. Transaction breakdown by type
SELECT
    type,
    COUNT(*) AS total_transactions,
    ROUND(SUM(amount), 2) AS total_amount,
    COUNT(*) FILTER (WHERE is_fraud) AS fraud_count
FROM transactions
GROUP BY type
ORDER BY total_transactions DESC;


-- 3. Fraud rate by transaction type
SELECT
    type,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE is_fraud) AS fraud_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE is_fraud) / COUNT(*),
        4
    ) AS fraud_percentage
FROM transactions
GROUP BY type
ORDER BY fraud_percentage DESC;


-- 4. Top 10 highest-value fraudulent transactions
SELECT
    transaction_id,
    type,
    amount,
    name_orig,
    name_dest
FROM transactions
WHERE is_fraud = TRUE
ORDER BY amount DESC
LIMIT 10;


-- 5. Hourly transaction analysis
SELECT
    step,
    COUNT(*) AS total_transactions,
    COUNT(*) FILTER (WHERE is_fraud) AS fraud_count,
    ROUND(SUM(amount), 2) AS total_amount
FROM transactions
GROUP BY step
ORDER BY step;


-- 6. Average transaction amount: fraud vs legitimate
SELECT
    CASE
        WHEN is_fraud THEN 'Fraudulent'
        ELSE 'Legitimate'
    END AS transaction_category,
    COUNT(*) AS transaction_count,
    ROUND(AVG(amount), 2) AS average_amount,
    ROUND(MAX(amount), 2) AS maximum_amount
FROM transactions
GROUP BY is_fraud;
