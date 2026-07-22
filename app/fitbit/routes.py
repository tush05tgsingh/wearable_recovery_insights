from fastapi import APIRouter, HTTPException, Query
from sqlalchemy.orm import Session
from app.db import sessionLocal
from app.fitbit.oauth import FitbitOAuth
from app.fitbit.client import FitbitClient
import secrets
from datetime import timedelta, datetime

router = APIRouter(prefix="/auth", tags=["auth"])

# Store states temporarily (in prod, use Redis or DB)
_states = {}


@router.get("/login")
async def login():
    """Redirect user to Fitbit OAuth login."""
    state = secrets.token_urlsafe(32)
    _states[state] = True
    
    auth_url = FitbitOAuth.get_authorization_url(state)
    return {"auth_url": auth_url, "message": "Click the auth_url to authorize"}


@router.get("/callback")
async def callback(code: str = Query(...), state: str = Query(...)):
    """Fitbit OAuth callback."""
    if state not in _states:
        raise HTTPException(status_code=400, detail="Invalid state")
    
    try:
        # Exchange code for tokens
        token_data = await FitbitOAuth.exchange_code_for_token(code)
        user_id = token_data.get("user_id")
        
        # Save to DB
        with sessionLocal() as session:
            FitbitOAuth.save_token(session, user_id, token_data)
        
        del _states[state]
        return {
            "message": "Authorization successful!",
            "user_id": user_id,
            "redirect": "/api/sync?days=30",
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/api/sync")
async def sync_fitbit_data(days: int = Query(30)):
    """
    Pull last N days of Fitbit data and store in DB.
    Call this after you've authorized.
    """
    # For now, hardcode user_id (in prod, use authenticated user)
    user_id = "fitbit_user"
    
    with sessionLocal() as session:
        token = FitbitOAuth.get_valid_token(session, user_id)
        
        if not token:
            raise HTTPException(
                status_code=401,
                detail="No authorized Fitbit account. Visit /auth/login first.",
            )
        
        client = FitbitClient(token)
        
        # Fetch last N days
        results = []
        for i in range(days):
            date = (datetime.utcnow() - timedelta(days=i)).strftime("%Y-%m-%d")
            
            try:
                # Fetch data
                activities = await client.get_daily_summary(date)
                sleep = await client.get_sleep(date)
                
                # Parse and store (next step)
                results.append({"date": date, "status": "synced"})
            except Exception as e:
                results.append({"date": date, "error": str(e)})
        
        return {
            "message": f"Synced {days} days",
            "results": results,
        }