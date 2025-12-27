from datetime import date, datetime, timedelta
from app.services.kiwi_client import KiwiClient
from app.utils.geo import classify_region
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

        today = date.today()
        if dep_date < today or ret_date < today:
            return None

        for date_range in config["date_ranges"]:
            range_start = date.fromisoformat(date_range["start"])
            range_end = date.fromisoformat(date_range["end"])
            if range_start <= dep_date <= range_end:
                break
        else:
            return None

        if dest_country == "US":
            return None

        region = classify_region(dest_country, state)
        thresholds = config["filters"]["price_thresholds"]
        threshold = thresholds.get(region, thresholds["OTHER"])
        
        if price >= threshold:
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
    
    def scan(self):
        date_ranges = config["date_ranges"]
        
        seen = set()
        deals = []
        total_requests = 0
        skipped_requests = 0
        total_combinations = 0
        
        max_price = max(config["filters"]["price_thresholds"].values())
        max_stops = config["filters"]["max_stops"]
        chunk_days = 7
        
        for date_range in date_ranges:
            start_date = date.fromisoformat(date_range["start"])
            end_date = date.fromisoformat(date_range["end"])
            
            current_date = start_date
            chunk_num = 0
            
            while current_date <= end_date:
                chunk_start = current_date
                chunk_end = min(current_date + timedelta(days=chunk_days - 1), end_date)
                chunk_num += 1
                
                for origin in config["origins"]:
                    for trip_length in config["trip_lengths"]:
                        total_combinations += 1
                        
                        monthly_count = self.kiwi.rate_limiter.get_monthly_count()
                        
                        if monthly_count >= self.kiwi.rate_limiter.monthly_limit:
                            skipped_requests += 1
                            if skipped_requests == 1:
                                print(f"⚠️  Monthly limit reached locally ({monthly_count}/{self.kiwi.rate_limiter.monthly_limit}) - continuing to check actual API quota")
                            continue
                        
                        print(f"🔍 Scanning: {origin['iata']} → Anywhere | Dates: {chunk_start} to {chunk_end} | Trip: {trip_length} days | Max price: ${max_price}")
                        
                        requests_before = self.kiwi.rate_limiter.get_monthly_count()
                        
                        results = self.kiwi.search_flights(
                            fly_from=origin["iata"],
                            date_from=chunk_start,
                            date_to=chunk_end,
                            trip_length_days=trip_length,
                            max_price=max_price,
                            max_stops=max_stops
                        )
                    
                        requests_after = self.kiwi.rate_limiter.get_monthly_count()
                        if requests_after > requests_before:
                            total_requests += 1
                        
                        destinations_found = set()
                        deals_this_scan = 0
                        for result in results:
                            deal_data = self.parse_kiwi_result(result, origin, date_range["name"])
                            if deal_data:
                                destinations_found.add(deal_data["dest_iata"])
                                key = (deal_data["origin_iata"], deal_data["dest_iata"], 
                                       deal_data["dep_date"], deal_data["ret_date"], deal_data["price_usd"])
                                if key not in seen:
                                    seen.add(key)
                                    deals.append(deal_data)
                                    deals_this_scan += 1
                        
                        if destinations_found:
                            print(f"  ✓ Found {deals_this_scan} deal(s) to: {', '.join(sorted(destinations_found))}")
                        else:
                            print(f"  ✗ No deals found ({len(results)} results checked)")
                    
                    if len(results) >= config["api"]["results_per_request"]:
                            print(f"  ⚠️  Hit results limit ({len(results)} results) - might be missing deals")
                
                current_date += timedelta(days=chunk_days)
                
                if chunk_num % 5 == 0:
                    rate_stats = self.kiwi.rate_limiter.get_stats()
                    print(f"📊 Progress: Scanned {chunk_num} chunks, {total_requests} requests made, {rate_stats['monthly_remaining']} monthly requests remaining")
        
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
