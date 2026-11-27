
import json

from src.database import redis_client


CACHE_EXPIRY = 300


def get_cached_prediction(cache_key: str):
    cached_data = redis_client.get(cache_key)

    if cached_data:
        return json.loads(cached_data)

    return None


def set_cached_prediction(cache_key: str, probability: float):
    cached_data = json.dumps({
        "fraud_probability": probability
    })

    redis_client.setex(
        cache_key,
        CACHE_EXPIRY,
        cached_data
    )


def test_cache():
    redis_client.setex("fraud_test", 60, "Redis working")

    result = redis_client.get("fraud_test")

    print("Redis cache test:", result)


if __name__ == "__main__":
    test_cache()
