from datetime import date, datetime
from app.services.kiwi_client import KiwiClient
from app.utils.geo import haversine, classify_region
from app.config import config


class ScanService:
    def __init__(self):
        self.kiwi = KiwiClient()


    def parse_kiwi_result(self, result, origin, date_range_name=None):
        segments = result.get("segments", [])
        route = result.get("route", [])
        
        if segments:
            first_seg = segments[0]
            last_seg = segments[-1]
            dep_date_str = first_seg.get("departure", {}).get("time", "")
            ret_date_str = last_seg.get("arrival", {}).get("time", "")
            dest_iata = last_seg.get("arrival", {}).get("iata", "")
            price_data = result.get("price", {})
            price = price_data.get("total", 0) if isinstance(price_data, dict) else result.get("price", 0)
            stops = len(segments) - 1
            booking_link = result.get("deepLink", "") or result.get("deep_link", "") or result.get("bookingUrl", "")
            
            dest_info = last_seg.get("arrival", {})
            country_data = dest_info.get("country", {})
            dest_country = country_data.get("code", "") if isinstance(country_data, dict) else dest_info.get("countryCode", "")
            dest_lat = dest_info.get("lat", 0) or dest_info.get("latitude", 0)
            dest_lng = dest_info.get("lng", 0) or dest_info.get("longitude", 0)
            state = dest_info.get("state", "") or dest_info.get("stateCode", "")
        elif route:
            first_route = route[0]
            last_route = route[-1]
            dep_date_str = first_route.get("local_departure", "") or first_route.get("utc_departure", "")
            ret_date_str = last_route.get("local_arrival", "") or last_route.get("utc_arrival", "")
            dest_iata = result.get("flyTo", "") or last_route.get("flyTo", "")
            price = result.get("price", 0)
            stops = len(route) - 1
            booking_link = result.get("deep_link", "") or result.get("deepLink", "")
            
            dest_city = result.get("cityTo", {})
            dest_country = result.get("countryTo", {}).get("code", "") if isinstance(result.get("countryTo"), dict) else result.get("countryTo", "")
            dest_lat = dest_city.get("lat", 0) if isinstance(dest_city, dict) else 0
            dest_lng = dest_city.get("lng", 0) if isinstance(dest_city, dict) else 0
            state = dest_city.get("code", "") if isinstance(dest_city, dict) else ""
        else:
            return None
        
        max_stops = config["filters"]["max_stops"]
        if stops > max_stops or not dest_iata or not dep_date_str or not ret_date_str:
            return None

        try:
            dep_date = datetime.fromisoformat(dep_date_str.replace("Z", "+00:00")).date()
            ret_date = datetime.fromisoformat(ret_date_str.replace("Z", "+00:00")).date()
        except:
            try:
                dep_date = datetime.strptime(dep_date_str[:10], "%Y-%m-%d").date()
                ret_date = datetime.strptime(ret_date_str[:10], "%Y-%m-%d").date()
            except:
                return None

        if not dest_lat or not dest_lng:
            return None

        distance = haversine(float(origin["lat"]), float(origin["lng"]), float(dest_lat), float(dest_lng))

        distance_exceptions = config["filters"]["distance_exception_states"]
        min_distance = config["filters"]["min_distance_miles"]
        is_exception = state in distance_exceptions

        if distance < min_distance and not is_exception:
            if dest_iata in ["PDX", "SEA", "SFO", "LAX", "SAN"]:
                print(f"🔍 Filtered {origin['iata']}→{dest_iata}: distance {distance:.0f}mi < {min_distance}mi (price: ${price:.2f})")
            return None

        region = classify_region(dest_country, state)
        thresholds = config["filters"]["price_thresholds"]
        threshold = thresholds.get(region, thresholds["OTHER"])
        
        if price >= threshold:
            if dest_iata in ["PDX", "SEA", "SFO", "LAX", "SAN"] or price < 150:
                print(f"🔍 Filtered {origin['iata']}→{dest_iata}: price ${price:.2f} >= ${threshold:.2f} threshold")
            return None
        
        return {
            "origin_iata": origin["iata"],
            "dest_iata": dest_iata,
            "dest_country": dest_country,
            "dest_state": state,
            "dest_region": region,
            "dep_date": dep_date.isoformat(),
            "ret_date": ret_date.isoformat(),
            "price_usd": float(price),
            "booking_link": booking_link,
            "stops": stops,
            "date_range_name": date_range_name
        }

    def _is_summer_date_range(self, date_range_name):
        return "summer" in date_range_name.lower()
    
    def _get_origins_for_date_range(self, date_range):
        if self._is_summer_date_range(date_range["name"]):
            return config["origins"]
        else:
            return [origin for origin in config["origins"] if origin["iata"] in ["SLC", "PVU"]]
    
    def _get_trip_lengths_for_date_range(self, date_range):
        trip_config = config["trip_lengths"]
        if self._is_summer_date_range(date_range["name"]):
            return trip_config["summer_all"]
        else:
            return trip_config["short_breaks"]
    
    def _is_international_or_special(self, dest_region):
        return dest_region in ["AK_HI_PR", "EU_SA", "OTHER"]
    
    def _should_keep_long_trip(self, trip_length, dest_region, date_range_name):
        long_trips = config["trip_lengths"]["long_international"]
        if trip_length not in long_trips:
            return True
        if not self._is_summer_date_range(date_range_name):
            return False
        return self._is_international_or_special(dest_region)
    
    def scan(self):
        date_ranges = config["date_ranges"]
        
        seen = set()
        deals = []
        total_requests = 0
        skipped_requests = 0
        total_combinations = 0
        
        max_price = max(config["filters"]["price_thresholds"].values())
        max_stops = config["filters"]["max_stops"]
        
        for date_range in date_ranges:
            origins = self._get_origins_for_date_range(date_range)
            trip_lengths = self._get_trip_lengths_for_date_range(date_range)
            start_date = date.fromisoformat(date_range["start"])
            end_date = date.fromisoformat(date_range["end"])
            
            for origin in origins:
                for trip_length in trip_lengths:
                    total_combinations += 1
                    
                    can_request, limit_message = self.kiwi.rate_limiter.can_make_request()
                    if not can_request:
                        skipped_requests += 1
                        if skipped_requests == 1:
                            print(f"⚠️  Rate limit hit: {limit_message}")
                        continue
                    
                    requests_before = self.kiwi.rate_limiter.get_monthly_count()
                    
                    results = self.kiwi.search_flights(
                        fly_from=origin["iata"],
                        date_from=start_date,
                        date_to=end_date,
                        trip_length_days=trip_length,
                        max_price=max_price,
                        max_stops=max_stops
                    )
                    
                    requests_after = self.kiwi.rate_limiter.get_monthly_count()
                    if requests_after > requests_before:
                        total_requests += 1
                    
                    for result in results:
                        deal_data = self.parse_kiwi_result(result, origin, date_range["name"])
                        if deal_data:
                            trip_days = (date.fromisoformat(deal_data["ret_date"]) - date.fromisoformat(deal_data["dep_date"])).days
                            if not self._should_keep_long_trip(trip_days, deal_data["dest_region"], date_range["name"]):
                                continue
                            
                            key = (deal_data["origin_iata"], deal_data["dest_iata"], 
                                   deal_data["dep_date"], deal_data["ret_date"], deal_data["price_usd"])
                            if key not in seen:
                                seen.add(key)
                                deals.append(deal_data)
                    
                    if len(results) >= config["api"]["results_per_request"]:
                        print(f"⚠️  Hit results limit ({len(results)} results) for {origin['iata']} {date_range['name']} {trip_length}d - might be missing deals")
        
        if skipped_requests > 0:
            print(f"📊 Scan summary: {total_requests} requests made, {skipped_requests} skipped due to rate limits ({total_combinations} total combinations)")
        else:
            print(f"📊 Scan complete: {total_requests} requests made ({total_combinations} total combinations)")
        
        rate_stats = self.kiwi.rate_limiter.get_stats()
        
        return {
            "deals_found": len(deals),
            "new_deals": deals,
            "requests_made": total_requests,
            "skipped_requests": skipped_requests,
            "total_combinations": total_combinations,
            "rate_limits": rate_stats
        }
