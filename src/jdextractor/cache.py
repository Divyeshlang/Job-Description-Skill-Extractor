import hashlib

from redis import Redis, RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry

from .config import MISSING, PROMPT_VERSION
from .guard import exact_span_in_source
from .ticket import RunRecord


class QueryCache:
    def __init__(self, url, ttl=3600):
        self.db = Redis.from_url(
            url, socket_timeout=1, socket_connect_timeout=1, retry=Retry(NoBackoff(), 0)
        )
        self.ttl = ttl

    def key(self, jd, model):
        return (
            "jd:"
            + hashlib.sha256(f"{PROMPT_VERSION}\0{model}\0{jd}".encode()).hexdigest()
        )

    def get(self, key, jd):
        try:
            raw = self.db.get(key)
            if not raw:
                return None, "miss"
            result = RunRecord.model_validate_json(raw)
            fields = result.data
            spans = fields.skills + [
                s
                for v in (fields.experience, fields.education)
                if v != MISSING
                for s in v.split("; ")
            ]
            if (
                result.route not in ("complete", "partial", "missing")
                or result.warnings
                or any(not exact_span_in_source(s, jd) for s in spans)
            ):
                return None, "invalid"
            return result.model_copy(update={"cache_hit": True, "tokens": 0}), "hit"
        except (RedisError, ValueError):
            return None, "unavailable"

    def put(self, key, result):
        if result.route not in ("complete", "partial", "missing"):
            return "skipped"
        try:
            self.db.setex(key, self.ttl, result.model_dump_json())
            return "stored"
        except RedisError:
            return "unavailable"
