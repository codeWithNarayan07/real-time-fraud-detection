
from src.cache import (
    get_cached_prediction,
    set_cached_prediction,
)

from src.database import redis_client


def test_redis_cache_set_and_get():

    cache_key = "test_fraud_prediction_123"

    # Store a prediction
    set_cached_prediction(cache_key, 0.9876)

    # Retrieve the prediction
    result = get_cached_prediction(cache_key)

    assert result is not None
    assert result["fraud_probability"] == 0.9876

    # Clean up test data
    redis_client.delete(cache_key)


def test_redis_cache_miss():

    cache_key = "nonexistent_fraud_prediction_test"

    redis_client.delete(cache_key)

    result = get_cached_prediction(cache_key)

    assert result is None
