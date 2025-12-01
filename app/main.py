from fastapi import FastAPI
from app.api.routes import router

app = FastAPI(title="TripDaddy Flight Deal Scanner")

app.include_router(router)


@app.get("/")
async def root():
    return {"message": "TripDaddy Flight Deal Scanner", "endpoints": ["/scan", "/status"]}
