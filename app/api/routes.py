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
    
    if not result["new_deals"]:
        return {
            "status": "success",
            "deals_found": 0,
            "email_sent": False,
            "message": "No deals found",
            "rate_limits": rate_stats,
            "requests_made": result.get("requests_made", 0),
            "skipped_requests": result.get("skipped_requests", 0)
        }
    
    deals = result["new_deals"]
    deals.sort(key=lambda x: x.get("price_usd", float("inf")))
    max_deals = config["scan"]["max_deals_per_notification"]
    deals_to_send = deals[:max_deals]
    
    scan_stats = {
        "requests_made": result.get("requests_made", 0),
        "total_combinations": result.get("total_combinations", 0)
    }
    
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
