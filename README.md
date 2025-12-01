# TripDaddy - Flight Deal Scanner

Simple flight deal scanner that scans flights based on criteria in `config.json` and emails the best deals.

## Features

- Scans flights from multiple origin airports
- Filters by distance, price thresholds, and stops
- Rate limiting to prevent API cost overruns
- Email notifications with best deals
- All configuration in `config.json`

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Configure secrets in `.env`:
   ```bash
   cp .env.example .env
   ```
   Then edit `.env` and add:
   - `RAPIDAPI_KEY` - Your RapidAPI key
   - `EMAIL_SMTP_USER` - Your email address
   - `EMAIL_SMTP_PASSWORD` - Your email app password (for Gmail, use App Password)
   - `EMAIL_TO` - Email address to receive deals

3. Configure `config.json` (optional):
   - Adjust origins, date ranges, trip lengths, and price thresholds as needed
   - Set rate limits to match your API plan
   - Note: Secrets are loaded from `.env`, not `config.json`

4. (Optional) Set up Redis for rate limiting:
   ```bash
   export REDIS_URL=redis://localhost:6379/0
   ```
   If Redis is not available, rate limiting falls back to in-memory (resets on restart).

## Running

Start the API server:
```bash
uvicorn app.main:app --reload
```

## API Endpoints

- `POST /scan` - Scans flights and immediately emails the best deals found.
- `GET /status` - Shows rate limit usage.

## Google Cloud Deployment

1. Deploy the FastAPI app to Cloud Run or App Engine
2. Set environment variables in Cloud Run/App Engine:
   - `RAPIDAPI_KEY` - Your RapidAPI key
   - `EMAIL_SMTP_USER` - Your email address
   - `EMAIL_SMTP_PASSWORD` - Your email app password
   - `EMAIL_TO` - Email address to receive deals
   - `REDIS_URL` - Optional Redis URL (or use Cloud Memorystore)
3. Set up Cloud Scheduler to call `POST /scan` daily at your preferred time
4. The `config.json` file can be committed to your repo (no secrets)

## Configuration

**Secrets** (in `.env` file - not committed to git):
- `RAPIDAPI_KEY` - Your RapidAPI key
- `EMAIL_SMTP_USER` - Email address for sending
- `EMAIL_SMTP_PASSWORD` - Email app password
- `EMAIL_TO` - Email address to receive deals
- `REDIS_URL` - Optional Redis URL (defaults to in-memory)

**Non-secret settings** (in `config.json` - can be committed):
- `origins` - Origin airports with coordinates
- `date_ranges` - Date ranges to scan
- `trip_lengths` - Trip lengths in days
- `filters` - Distance, stops, price thresholds
- `rate_limits` - Monthly and daily API limits
- `api.results_per_request` - Number of results per API call
- `api.min_delay_seconds` - Delay between API calls
- `email.smtp_host` - SMTP server hostname
- `email.smtp_port` - SMTP server port
- `scan.max_deals_per_notification` - Max deals per email

## Rate Limiting

The app enforces strict rate limits to prevent API cost overruns:
- Monthly limit (default: 300 requests)
- Daily limit (default: 10 requests)
- Limits are configurable in `config.json`

## How It Works

1. Call `POST /scan` to trigger a scan
2. The app searches for flights matching your criteria
3. Best deals are automatically sorted by price
4. Top deals are immediately emailed to you
5. No persistent storage - each scan is independent
