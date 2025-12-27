from fastapi import FastAPI
from app.api.routes import router

app = FastAPI(
    title="TripDaddy Flight Deal Scanner",
    description="Scans for international flight deals and sends email notifications",
    version="1.0.0"
)

app.include_router(router)


@app.get("/")
async def root():
    return {
        "message": "TripDaddy Flight Deal Scanner",
        "endpoints": {
            "scan": "POST /scan - Trigger a flight scan",
            "status": "GET /status - Check rate limit usage"
        }
    }
