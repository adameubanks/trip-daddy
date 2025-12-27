import requests
import time
from datetime import date, timedelta
from app.config import config
from app.services.rate_limiter import RateLimiter


class KiwiClient:
    BASE_URL = "https://kiwi-com-cheap-flights.p.rapidapi.com"

    def __init__(self):
        api_config = config["api"]
        self.api_key = api_config["rapidapi_key"]
        self.headers = {
            "x-rapidapi-host": "kiwi-com-cheap-flights.p.rapidapi.com",
            "x-rapidapi-key": self.api_key
        }
        self.rate_limiter = RateLimiter()
        self.min_delay_seconds = api_config.get("min_delay_seconds", 2)
        self.results_per_request = api_config.get("results_per_request", 20)
        self.last_quota_remaining = None
        self.last_quota_limit = None

    def _get_outbound_days(self, start_date: date, end_date: date):
        days = set()
        current = start_date
        while current <= end_date:
            days.add(current.strftime("%A").upper())
            current += timedelta(days=1)
        return ",".join(sorted(days)) if days else "SUNDAY,MONDAY,TUESDAY,WEDNESDAY,THURSDAY,FRIDAY,SATURDAY"

    def search_flights(
        self,
        fly_from: str,
        date_from: date,
        date_to: date,
        trip_length_days: int,
        currency: str = "usd",
        max_price: float = None,
        max_stops: int = None
    ):
        can_request, message = self.rate_limiter.can_make_request()
        if not can_request:
            print(f"  ⚠️  Local rate limit: {message}")
            return []

        source = f"Airport:{fly_from}"
        outbound_days = self._get_outbound_days(date_from, date_to)
        
        return_date_start = date_from + timedelta(days=trip_length_days)
        return_date_end = date_to + timedelta(days=trip_length_days)
        
        params = {
            "source": source,
            "destination": "Anywhere",
            "currency": currency,
            "locale": "en",
            "adults": "1",
            "children": "0",
            "infants": "0",
            "handbags": "1",
            "holdbags": "0",
            "cabinClass": "ECONOMY",
            "sortBy": "PRICE",
            "sortOrder": "ASCENDING",
            "applyMixedClasses": "true",
            "allowReturnFromDifferentCity": "true",
            "allowChangeInboundDestination": "true",
            "allowChangeInboundSource": "true",
            "allowDifferentStationConnection": "true",
            "enableSelfTransfer": "true",
            "allowOvernightStopover": "true",
            "enableTrueHiddenCity": "true",
            "enableThrowAwayTicketing": "true",
            "outbound": outbound_days,
            "transportTypes": "FLIGHT",
            "contentProviders": "FLIXBUS_DIRECTS,FRESH,KAYAK,KIWI",
            "limit": str(self.results_per_request),
            "tripLength": str(trip_length_days),
            "outboundDepartmentDateStart": date_from.strftime("%Y-%m-%dT00:00:00"),
            "outboundDepartmentDateEnd": date_to.strftime("%Y-%m-%dT23:59:59"),
            "inboundDepartureDateStart": return_date_start.strftime("%Y-%m-%dT00:00:00"),
            "inboundDepartureDateEnd": return_date_end.strftime("%Y-%m-%dT23:59:59"),
        }
        
        if max_stops is not None:
            params["maxStopsCount"] = str(max_stops)
        
        if max_price is not None:
            params["priceStart"] = "0"
            params["priceEnd"] = str(int(max_price))

        try:
            time.sleep(0.5)
            response = requests.get(
                f"{self.BASE_URL}/round-trip",
                headers=self.headers,
                params=params,
                timeout=30
            )
            
            quota_remaining = response.headers.get("x-ratelimit-requests-remaining") or response.headers.get("X-RateLimit-Requests-Remaining")
            quota_limit = response.headers.get("x-ratelimit-requests-limit") or response.headers.get("X-RateLimit-Requests-Limit")
            
            if response.status_code == 429:
                print(f"  ❌ API Quota Exceeded (429) - Monthly quota reached. Stopping scan.")
                if quota_remaining and quota_limit:
                    print(f"  📊 Actual API Quota: {quota_remaining}/{quota_limit} remaining")
                    try:
                        self.rate_limiter._counts["month"] = int(quota_limit) - int(quota_remaining)
                    except:
                        pass
                return []
            
            response.raise_for_status()
            
            if quota_remaining and quota_limit:
                try:
                    remaining = int(quota_remaining)
                    limit = int(quota_limit)
                    self.last_quota_remaining = remaining
                    self.last_quota_limit = limit
                    if remaining < 50:
                        print(f"  ⚠️  API Quota: {remaining}/{limit} remaining (low!)")
                except:
                    pass
            
            self.rate_limiter.record_request()
            
            data = response.json()
            if isinstance(data, dict):
                return data.get("data", []) or data.get("results", []) or []
            return data if isinstance(data, list) else []
        except requests.exceptions.HTTPError as e:
            if e.response and e.response.status_code == 429:
                print(f"  ❌ API Quota Exceeded (429) - Monthly quota reached. Stopping scan.")
                return []
            print(f"  ❌ API Error ({e.response.status_code if e.response else 'unknown'}): {e}")
            return []
        except requests.exceptions.RequestException as e:
            print(f"  ❌ Request Error: {e}")
            return []
