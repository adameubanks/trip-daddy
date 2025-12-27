from fastapi import APIRouter
from app.services.scan_service import ScanService
from app.services.email_client import EmailClient
from app.services.rate_limiter import RateLimiter
from app.config import config

router = APIRouter()


@router.post("/scan")
async def scan_and_notify():
    service = ScanService()
    result = service.scan()
    
    rate_stats = result.get("rate_limits", {})
    
    scan_stats = {
        "requests_made": result.get("requests_made", 0),
        "total_combinations": result.get("total_combinations", 0)
    }
    
    if not result["new_deals"]:
        requests_made = result.get('requests_made', 0)
        total_combinations = result.get('total_combinations', 0)
        skipped = result.get("skipped_requests", 0)
        
        percentage = (requests_made / total_combinations * 100) if total_combinations > 0 else 0
        
        no_deals_msg = f"Scanned {requests_made}/{total_combinations} combinations ({percentage:.1f}%). "
        if skipped > 0:
            no_deals_msg += f"{skipped} requests skipped due to local rate limits. "
        
        api_quota = rate_stats.get("monthly_remaining", "unknown")
        if api_quota != "unknown":
            no_deals_msg += f"API quota remaining: {api_quota}. "
        
        no_deals_msg += "No deals found matching your criteria this time."
        
        email_client = EmailClient()
        email_sent = email_client.send_deals_email([], rate_stats, scan_stats, no_deals_msg)
        
        return {
            "status": "success",
            "deals_found": 0,
            "email_sent": email_sent,
            "message": "No deals found",
            "rate_limits": rate_stats,
            "requests_made": result.get("requests_made", 0),
            "skipped_requests": result.get("skipped_requests", 0)
        }
    
    deals = result["new_deals"]
    deals.sort(key=lambda x: x.get("price_usd", float("inf")))
    max_deals = config["scan"]["max_deals_per_notification"]
    deals_to_send = deals[:max_deals]
    
    email_client = EmailClient()
    email_sent = email_client.send_deals_email(deals_to_send, rate_stats, scan_stats)
    
    return {
        "status": "success",
        "deals_found": result["deals_found"],
        "deals_sent": len(deals_to_send) if email_sent else 0,
        "email_sent": email_sent,
        "requests_made": result.get("requests_made", 0),
        "skipped_requests": result.get("skipped_requests", 0),
        "rate_limits": rate_stats
    }


@router.get("/status")
async def get_status():
    rate_limiter = RateLimiter()
    stats = rate_limiter.get_stats()
    
    return {
        "rate_limits": stats
    }
