
import redis
from redis.exceptions import RedisError

from app.core.config import get_settings


def create_redis_client() -> redis.Redis:
    """Create a Redis client using application configuration."""

    settings = get_settings()

    return redis.Redis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=3,
        socket_timeout=3,
        health_check_interval=30,
    )


redis_client = create_redis_client()


def check_redis_connection() -> bool:
    """Check whether Redis is reachable."""

    try:
        return bool(redis_client.ping())
    except RedisError:
        return False
