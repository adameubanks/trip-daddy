import os
from datetime import datetime, timedelta
import redis
from app.config import config

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


class RateLimiter:
    def __init__(self):
        try:
            self.redis_client = redis.from_url(REDIS_URL, decode_responses=True)
        except:
            self.redis_client = None
            self._in_memory_counts = {"month": 0, "day": 0, "month_key": "", "day_key": ""}
        
        limits = config["rate_limits"]
        self.monthly_limit = limits["monthly_limit"]
        self.daily_limit = limits["daily_limit"]
        self.key_prefix = "rapidapi:"

    def _get_month_key(self):
        now = datetime.now()
        return f"{self.key_prefix}month:{now.year}:{now.month}"

    def _get_day_key(self):
        now = datetime.now()
        return f"{self.key_prefix}day:{now.strftime('%Y-%m-%d')}"

    def _get_count(self, key, memory_key):
        if self.redis_client:
            try:
                count = self.redis_client.get(key)
                return int(count) if count else 0
            except:
                self.redis_client = None
                if not hasattr(self, '_in_memory_counts'):
                    self._in_memory_counts = {"month": 0, "day": 0, "month_key": "", "day_key": ""}
        
        if not hasattr(self, '_in_memory_counts'):
            self._in_memory_counts = {"month": 0, "day": 0, "month_key": "", "day_key": ""}
        
        if self._in_memory_counts[f"{memory_key}_key"] != key:
            self._in_memory_counts[memory_key] = 0
            self._in_memory_counts[f"{memory_key}_key"] = key
        return self._in_memory_counts[memory_key]

    def get_monthly_count(self):
        return self._get_count(self._get_month_key(), "month")

    def get_daily_count(self):
        return self._get_count(self._get_day_key(), "day")

    def can_make_request(self):
        monthly_count = self.get_monthly_count()
        daily_count = self.get_daily_count()

        if monthly_count >= self.monthly_limit:
            return False, f"Monthly limit reached ({monthly_count}/{self.monthly_limit})"

        if daily_count >= self.daily_limit:
            return False, f"Daily limit reached ({daily_count}/{self.daily_limit})"

        return True, "OK"

    def record_request(self):
        month_key = self._get_month_key()
        day_key = self._get_day_key()
        
        if self.redis_client:
            try:
                now = datetime.now()
                next_month = (now.replace(day=1) + timedelta(days=32)).replace(day=1)
                month_ttl = (next_month - now).total_seconds()

                next_day = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0)
                day_ttl = (next_day - now).total_seconds()

                self.redis_client.incr(month_key)
                self.redis_client.expire(month_key, int(month_ttl))

                self.redis_client.incr(day_key)
                self.redis_client.expire(day_key, int(day_ttl))
                return
            except:
                self.redis_client = None
                if not hasattr(self, '_in_memory_counts'):
                    self._in_memory_counts = {"month": 0, "day": 0, "month_key": "", "day_key": ""}
        
        if not hasattr(self, '_in_memory_counts'):
            self._in_memory_counts = {"month": 0, "day": 0, "month_key": "", "day_key": ""}
        
        self._get_count(month_key, "month")
        self._get_count(day_key, "day")
        self._in_memory_counts["month"] += 1
        self._in_memory_counts["day"] += 1

    def get_stats(self):
        return {
            "monthly_used": self.get_monthly_count(),
            "monthly_limit": self.monthly_limit,
            "monthly_remaining": self.monthly_limit - self.get_monthly_count(),
            "daily_used": self.get_daily_count(),
            "daily_limit": self.daily_limit,
            "daily_remaining": self.daily_limit - self.get_daily_count(),
        }
