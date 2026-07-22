import httpx 
from datetime import datetime, timedelta
from typing import Optional
from app.fitbit.oauth import FitbitOAuth

class FitbitClient:
    """Wrapper for fitbit API calls """
    def __init__(self, access_token:str):
        self.access_token = access_token
        self.headers = {
            "Authorization" :f"Bearer {access_token}",
            "Accept": "application/json"
        }

    async def get_daily_summary(self, date:str) ->dict:
        """ fetch daily summary for an exat date"""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{FitbitOAuth.API_BASE_URL}/activities/date/{date}.json", # need to check the exact endpoint from fitbit docs,
                headers=self.headers
            )
            resp.raise_for_status()
            return resp.json()
            
    async def get_heart_rate_variability(self, date: str) -> dict:
        """Fetch HRV data (if available)."""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{FitbitOAuth.API_BASE}/user/-/activities/heart/date/{date}/1d.json",
                headers=self.headers,
            )
            resp.raise_for_status()
            return resp.json()
    
    async def get_sleep(self, date: str) -> dict:
        """Fetch sleep data."""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{FitbitOAuth.API_BASE}/user/-/sleep/date/{date}.json",
                headers=self.headers,
            )
            resp.raise_for_status()
            return resp.json()
    
    async def get_intraday_heart_rate(self, date: str) -> dict:
        """Fetch minute-level HR data."""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{FitbitOAuth.API_BASE}/user/-/activities/heart/date/{date}/1d/1min.json",
                headers=self.headers,
            )
            resp.raise_for_status()
            return resp.json()
  