from datetime import datetime
from app.config import config


class RateLimiter:
    def __init__(self):
        limits = config["rate_limits"]
        self.monthly_limit = limits["monthly_limit"]
        self.daily_limit = limits["daily_limit"]
        self._counts = {"month": 0, "day": 0, "month_key": "", "day_key": ""}

    def _get_month_key(self):
        now = datetime.now()
        return f"month:{now.year}:{now.month}"

    def _get_day_key(self):
        now = datetime.now()
        return f"day:{now.strftime('%Y-%m-%d')}"

    def _get_count(self, key, memory_key):
        if self._counts[f"{memory_key}_key"] != key:
            self._counts[memory_key] = 0
            self._counts[f"{memory_key}_key"] = key
        return self._counts[memory_key]

    def get_monthly_count(self):
        return self._get_count(self._get_month_key(), "month")

    def get_daily_count(self):
        return self._get_count(self._get_day_key(), "day")

    def can_make_request(self):
        monthly_count = self.get_monthly_count()

        if monthly_count >= self.monthly_limit:
            return False, f"Monthly limit reached ({monthly_count}/{self.monthly_limit})"

        return True, "OK"

    def record_request(self):
        month_key = self._get_month_key()
        day_key = self._get_day_key()
        
        self._get_count(month_key, "month")
        self._get_count(day_key, "day")
        self._counts["month"] += 1
        self._counts["day"] += 1

    def get_stats(self):
        return {
            "monthly_used": self.get_monthly_count(),
            "monthly_limit": self.monthly_limit,
            "monthly_remaining": self.monthly_limit - self.get_monthly_count(),
        }
