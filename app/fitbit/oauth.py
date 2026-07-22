from sqlalchemy.orm import Session
from app.models import FitbitToken
from datetime import datetime, timedelta
import os
from typing import Optional
import httpx
import base64


class FitbitOAuth:
    """Handles Fitbit OAuth2 flow and token management."""
    
    CLIENT_ID = os.getenv("FITBIT_CLIENT_ID")
    CLIENT_SECRET = os.getenv("FITBIT_CLIENT_SECRET")
    REDIRECT_URI = os.getenv("FITBIT_REDIRECT_URI", "http://127.0.0.1:8000/auth/callback")
    
    AUTHORIZATION_URL = "https://www.fitbit.com/oauth2/authorize"
    TOKEN_URL = "https://api.fitbit.com/oauth2/token"
    API_BASE = "https://api.fitbit.com/1"
    
    @staticmethod
    def get_authorization_url(state: str) -> str:
        """Generate Fitbit OAuth login URL."""
        params = {
            "client_id": FitbitOAuth.CLIENT_ID,
            "response_type": "code",
            "scope": "heartrate sleep profile",
            "redirect_uri": FitbitOAuth.REDIRECT_URI,
            "state": state,
        }
        query = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{FitbitOAuth.AUTHORIZATION_URL}?{query}"
    
    @staticmethod
    async def exchange_code_for_token(code: str) -> dict:
        """Exchange authorization code for access token."""
        auth_string = f"{FitbitOAuth.CLIENT_ID}:{FitbitOAuth.CLIENT_SECRET}"
        auth_b64 = base64.b64encode(auth_string.encode()).decode()
        
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                FitbitOAuth.TOKEN_URL,
                data={
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": FitbitOAuth.REDIRECT_URI,
                },
                headers={"Authorization": f"Basic {auth_b64}"},
            )
            resp.raise_for_status()
            return resp.json()
    
    @staticmethod
    async def refresh_access_token(refresh_token: str) -> dict:
        """Use refresh token to get new access token."""
        auth_string = f"{FitbitOAuth.CLIENT_ID}:{FitbitOAuth.CLIENT_SECRET}"
        auth_b64 = base64.b64encode(auth_string.encode()).decode()
        
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                FitbitOAuth.TOKEN_URL,
                data={
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
                headers={"Authorization": f"Basic {auth_b64}"},
            )
            resp.raise_for_status()
            return resp.json()
    
    @staticmethod
    def save_token(session: Session, user_id: str, token_data: dict) -> FitbitToken:
        """Save or update token in DB."""
        expires_in = token_data.get("expires_in", 3600)
        expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
        
        token = session.query(FitbitToken).filter_by(user_id=user_id).first()
        
        if token:
            token.access_token = token_data["access_token"]
            token.refresh_token = token_data["refresh_token"]
            token.expires_at = expires_at
            token.updated_at = datetime.utcnow()
        else:
            token = FitbitToken(
                user_id=user_id,
                access_token=token_data["access_token"],
                refresh_token=token_data["refresh_token"],
                expires_at=expires_at,
            )
            session.add(token)
        
        session.commit()
        return token
    
    @staticmethod
    def get_valid_token(session: Session, user_id: str) -> Optional[str]:
        """Get a valid access token, refreshing if needed."""
        token = session.query(FitbitToken).filter_by(user_id=user_id).first()
        
        if not token:
            return None
        
        if token.is_expired():
            # Refresh the token
            import asyncio
            token_data = asyncio.run(FitbitOAuth.refresh_access_token(token.refresh_token))
            FitbitOAuth.save_token(session, user_id, token_data)
            token = session.query(FitbitToken).filter_by(user_id=user_id).first()
        
        return token.access_token