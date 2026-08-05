"""Google Health API client (Fitbit data via googleapis.com)."""

from __future__ import annotations

import json
import os
import time
import webbrowser
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

import httpx

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "app" / "raw"
DEFAULT_TOKEN_FILE = PROJECT_ROOT / ".google_health_token.json"

HEALTH_API_BASE = "https://health.googleapis.com/v4/users/me/dataTypes"
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"

SCOPES = " ".join(
    [
        "https://www.googleapis.com/auth/googlehealth.health_metrics_and_measurements.readonly",
        "https://www.googleapis.com/auth/googlehealth.sleep.readonly",
    ]
)

METRIC_FILES = {
    "daily-heart-rate-variability": RAW_DIR / "hrv.json",
    "daily-resting-heart-rate": RAW_DIR / "rhr.json",
    "sleep": RAW_DIR / "sleep.json",
}


def find_credentials_file() -> Path:
    env_path = os.getenv("GOOGLE_CREDENTIALS_FILE")
    if env_path:
        return Path(env_path)

    matches = sorted(PROJECT_ROOT.glob("client_secret*.json"))
    if matches:
        return matches[0]

    credentials = PROJECT_ROOT / "credentials.json"
    if credentials.exists():
        return credentials

    raise FileNotFoundError(
        "No Google OAuth credentials file found. Set GOOGLE_CREDENTIALS_FILE "
        "or place client_secret*.json / credentials.json in the project root."
    )


def load_client_config(credentials_path: Path | None = None) -> dict:
    path = credentials_path or find_credentials_file()
    with open(path) as file:
        data = json.load(file)

    for key in ("web", "installed"):
        if key in data:
            return data[key]

    raise ValueError(f"Unsupported credentials format in {path}")


class GoogleHealthClient:
    def __init__(
        self,
        credentials_path: Path | None = None,
        token_path: Path | None = None,
        redirect_uri: str | None = None,
    ):
        self.config = load_client_config(credentials_path)
        self.client_id = self.config["client_id"]
        self.client_secret = self.config["client_secret"]
        self.token_path = token_path or Path(
            os.getenv("GOOGLE_TOKEN_FILE", DEFAULT_TOKEN_FILE)
        )
        self.redirect_uri = redirect_uri or os.getenv(
            "GOOGLE_REDIRECT_URI", self.config["redirect_uris"][0]
        )
        self._token_data: dict | None = None

    def _load_token(self) -> dict | None:
        if self._token_data is not None:
            return self._token_data

        if not self.token_path.exists():
            return None

        with open(self.token_path) as file:
            self._token_data = json.load(file)
        return self._token_data

    def _save_token(self, token_data: dict) -> None:
        token_data["saved_at"] = datetime.now(timezone.utc).isoformat()
        self.token_path.write_text(json.dumps(token_data, indent=2))
        self._token_data = token_data

    def _token_is_valid(self, token_data: dict) -> bool:
        expires_at = token_data.get("expires_at")
        if not expires_at:
            return False
        return time.time() < expires_at - 60

    def _exchange_code(self, code: str) -> dict:
        response = httpx.post(
            TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self.redirect_uri,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=30,
        )
        response.raise_for_status()
        return response.json()

    def _refresh_token(self, refresh_token: str) -> dict:
        response = httpx.post(
            TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=30,
        )
        response.raise_for_status()
        return response.json()

    def _normalize_token_response(self, token_data: dict, previous: dict | None = None) -> dict:
        if "expires_in" in token_data:
            token_data["expires_at"] = time.time() + token_data["expires_in"]
        if previous and "refresh_token" not in token_data and previous.get("refresh_token"):
            token_data["refresh_token"] = previous["refresh_token"]
        return token_data

    def authorize_interactive(self) -> dict:
        """Run browser OAuth once and persist refresh token for future automation."""
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": SCOPES,
            "access_type": "offline",
            "prompt": "consent",
        }
        auth_url = f"{AUTH_URL}?{urlencode(params)}"

        if self.redirect_uri.startswith("http://127.0.0.1") or self.redirect_uri.startswith(
            "http://localhost"
        ):
            code = self._capture_code_with_local_server(auth_url)
        else:
            print("Open this URL in your browser and authorize the app:")
            print(auth_url)
            webbrowser.open(auth_url)
            redirect_url = input(
                "Paste the full redirect URL (or just the ?code= value): "
            ).strip()
            parsed = urlparse(redirect_url)
            query = parse_qs(parsed.query)
            if "code" in query:
                code = query["code"][0]
            else:
                code = redirect_url

        token_data = self._normalize_token_response(self._exchange_code(code))
        self._save_token(token_data)
        print(f"Saved Google Health token to {self.token_path}")
        return token_data

    def _capture_code_with_local_server(self, auth_url: str) -> str:
        parsed = urlparse(self.redirect_uri)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 8000
        captured: dict[str, str] = {}

        class CallbackHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                query = parse_qs(urlparse(self.path).query)
                if "code" in query:
                    captured["code"] = query["code"][0]
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html")
                    self.end_headers()
                    self.wfile.write(
                        b"<h1>Authorization successful.</h1>"
                        b"<p>You can close this tab and return to the terminal.</p>"
                    )
                else:
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b"Missing authorization code.")

            def log_message(self, format, *args):
                return

        print(f"Opening browser for Google Health authorization...")
        webbrowser.open(auth_url)
        with HTTPServer((host, port), CallbackHandler) as server:
            server.handle_request()

        if "code" not in captured:
            raise RuntimeError("OAuth callback did not return an authorization code.")
        return captured["code"]

    def get_access_token(self, interactive: bool = True) -> str:
        token_data = self._load_token()

        if token_data and self._token_is_valid(token_data):
            return token_data["access_token"]

        if token_data and token_data.get("refresh_token"):
            refreshed = self._normalize_token_response(
                self._refresh_token(token_data["refresh_token"]),
                previous=token_data,
            )
            self._save_token(refreshed)
            return refreshed["access_token"]

        if not interactive:
            raise RuntimeError(
                f"No valid Google Health token at {self.token_path}. "
                "Run: python -m scripts.fitbit_fetch --authorize"
            )

        token_data = self.authorize_interactive()
        return token_data["access_token"]

    async def fetch_data_points(
        self,
        client: httpx.AsyncClient,
        data_type: str,
        filter_expr: str,
        access_token: str,
    ) -> dict:
        url = f"{HEALTH_API_BASE}/{data_type}/dataPoints"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
        }
        points: list[dict] = []
        page_token: str | None = None

        while True:
            params: dict[str, str | int] = {
                "filter": filter_expr,
                "pageSize": 1000,
            }
            if page_token:
                params["pageToken"] = page_token

            response = await client.get(url, headers=headers, params=params, timeout=60)
            response.raise_for_status()
            body = response.json()
            points.extend(body.get("dataPoints", []))
            page_token = body.get("nextPageToken")
            if not page_token:
                break

        return {"dataPoints": points}

    def _daily_filter(self, field_prefix: str, start: date, end: date) -> str:
        return (
            f'{field_prefix}.date >= "{start.isoformat()}" '
            f'AND {field_prefix}.date <= "{end.isoformat()}"'
        )

    def _sleep_filter(self, start: datetime, end: datetime) -> str:
        start_iso = start.strftime("%Y-%m-%dT%H:%M:%SZ")
        end_iso = end.strftime("%Y-%m-%dT%H:%M:%SZ")
        return (
            f'sleep.interval.end_time >= "{start_iso}" '
            f'AND sleep.interval.end_time < "{end_iso}"'
        )

    async def fetch_vitals(self, days: int = 90) -> dict[str, dict]:
        access_token = self.get_access_token()
        end = datetime.now(timezone.utc)
        start = end - timedelta(days=days)
        start_date = start.date()
        end_date = end.date()

        filters = {
            "daily-heart-rate-variability": self._daily_filter(
                "daily_heart_rate_variability", start_date, end_date
            ),
            "daily-resting-heart-rate": self._daily_filter(
                "daily_resting_heart_rate", start_date, end_date
            ),
            "sleep": self._sleep_filter(start, end),
        }

        results: dict[str, dict] = {}
        async with httpx.AsyncClient() as client:
            for data_type, filter_expr in filters.items():
                results[data_type] = await self.fetch_data_points(
                    client, data_type, filter_expr, access_token
                )

        return results

    def save_raw_exports(self, vitals: dict[str, dict]) -> dict[str, Path]:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        saved: dict[str, Path] = {}

        for data_type, payload in vitals.items():
            path = METRIC_FILES[data_type]
            path.write_text(json.dumps(payload, indent=2))
            saved[data_type] = path

        return saved
