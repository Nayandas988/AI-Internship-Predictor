
import hashlib
import hmac
from dataclasses import dataclass

from redis.exceptions import RedisError

from app.core.config import get_settings
from app.core.redis import redis_client


_RATE_LIMIT_SCRIPT = """
local current = redis.call("INCR", KEYS[1])

if current == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end

local ttl = redis.call("TTL", KEYS[1])

if ttl < 0 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
    ttl = tonumber(ARGV[1])
end

return {current, ttl}
"""


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    retry_after: int


class RateLimiterUnavailableError(Exception):
    """Raised when Redis cannot perform rate-limit operations."""


def make_rate_limit_key(namespace: str, *parts: str) -> str:
    """Create a privacy-preserving Redis key using HMAC."""

    settings = get_settings()
    secret = settings.JWT_SECRET_KEY.get_secret_value().encode("utf-8")

    message = "\0".join(parts).encode("utf-8")
    digest = hmac.new(secret, message, hashlib.sha256).hexdigest()

    return f"rate-limit:{namespace}:{digest}"


def consume_rate_limit(
    key: str,
    limit: int,
    window_seconds: int,
) -> RateLimitResult:
    """Atomically consume one request from a fixed-window rate limit."""

    if not key or limit < 1 or window_seconds < 1:
        raise ValueError("Invalid rate-limit configuration.")

    try:
        current, ttl = redis_client.eval(
            _RATE_LIMIT_SCRIPT,
            1,
            key,
            window_seconds,
        )

        current = int(current)
        ttl = max(int(ttl), 1)

        return RateLimitResult(
            allowed=current <= limit,
            limit=limit,
            remaining=max(limit - current, 0),
            retry_after=ttl,
        )

    except RedisError as exc:
        raise RateLimiterUnavailableError(
            "Rate-limiting service is unavailable."
        ) from exc


def reset_rate_limit(key: str) -> None:
    """Delete a rate-limit counter, for example after successful login."""

    try:
        redis_client.delete(key)
    except RedisError as exc:
        raise RateLimiterUnavailableError(
            "Rate-limiting service is unavailable."
        ) from exc
