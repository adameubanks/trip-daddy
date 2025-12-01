import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.email_client import EmailClient
from app.services.rate_limiter import RateLimiter
from app.config import config

print("=" * 60)
print("EMAIL CONFIGURATION TEST")
print("=" * 60)
print()

email_config = config["email"]
print("Configuration:")
print(f"  SMTP Host: {email_config['smtp_host']}")
print(f"  SMTP Port: {email_config['smtp_port']}")
print(f"  SMTP User: {email_config['smtp_user']}")
print(f"  SMTP Password: {'***' if email_config['smtp_password'] else '(empty)'}")
print(f"  Email To: {email_config['to_email']}")
print()

if not email_config['smtp_user']:
    print("❌ EMAIL_SMTP_USER is not set in config.json")
    exit(1)

if not email_config['smtp_password']:
    print("❌ EMAIL_SMTP_PASSWORD is not set in config.json")
    exit(1)

if not email_config['to_email']:
    print("❌ EMAIL_TO is not set in config.json")
    exit(1)

if "@" not in email_config['smtp_user']:
    print("⚠️  EMAIL_SMTP_USER doesn't look like an email address")

if "@" not in email_config['to_email']:
    print("⚠️  EMAIL_TO doesn't look like an email address")

print("Testing email send...")
print()

email_client = EmailClient()

test_deals = [
    {
        "origin_iata": "SLC",
        "dest_iata": "MIA",
        "dest_country": "US",
        "dep_date": "2026-05-10",
        "ret_date": "2026-05-13",
        "price_usd": 98.50,
        "stops": 0,
        "booking_link": "https://www.kiwi.com/deep?from=SLC&to=MIA&departure=2026-05-10&return=2026-05-13",
        "date_range_name": "Spring Term"
    },
    {
        "origin_iata": "LAX",
        "dest_iata": "JFK",
        "dest_country": "US",
        "dep_date": "2026-06-15",
        "ret_date": "2026-06-18",
        "price_usd": 245.00,
        "stops": 1,
        "booking_link": "https://www.kiwi.com/deep?from=LAX&to=JFK&departure=2026-06-15&return=2026-06-18",
        "date_range_name": "Summer Term"
    }
]

rate_limiter = RateLimiter()
rate_stats = rate_limiter.get_stats()
scan_stats = {
    "requests_made": 10,
    "total_combinations": 112
}

try:
    success = email_client.send_deals_email(test_deals, rate_stats, scan_stats)
    if success:
        print("✅ Test email sent successfully!")
        print("Check your inbox (and spam folder)")
    else:
        print("❌ Email send failed")
        print("Check your SMTP credentials in config.json")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

print()
print("Common issues:")
print("1. For Gmail, use an App Password (16 characters), not your regular password")
print("2. Make sure config.json has correct email settings")
print("3. Check firewall/network allows SMTP connections")

