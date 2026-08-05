"""Fetch Fitbit vitals from Google Health API and optionally load into the DB."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from app.fitbit.google_health import GoogleHealthClient
from scripts.fitbit_sync import add_to_db


async def fetch_raw(days: int, credentials: Path | None) -> dict[str, int]:
    client = GoogleHealthClient(credentials_path=credentials)
    vitals = await client.fetch_vitals(days=days)
    saved = client.save_raw_exports(vitals)

    counts = {
        path.stem: len(vitals[data_type].get("dataPoints", []))
        for data_type, path in saved.items()
    }
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch Fitbit data via Google Health API into app/raw/"
    )
    parser.add_argument(
        "--days",
        type=int,
        default=90,
        help="Days of history to fetch (Google Health max is 90)",
    )
    parser.add_argument(
        "--credentials",
        type=Path,
        default=None,
        help="Path to client_secret / credentials JSON (default: auto-detect)",
    )
    parser.add_argument(
        "--authorize",
        action="store_true",
        help="Run browser OAuth and save refresh token (one-time setup)",
    )
    parser.add_argument(
        "--load-db",
        action="store_true",
        help="After fetch, run fitbit_sync to upsert DailyMetrics",
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="With --load-db, delete existing DailyMetrics before loading",
    )
    args = parser.parse_args()

    client = GoogleHealthClient(credentials_path=args.credentials)

    if args.authorize:
        client.authorize_interactive()
        print("Authorization complete. Future runs will refresh automatically.")
        if not args.load_db:
            return

    counts = asyncio.run(fetch_raw(args.days, args.credentials))
    for name, count in counts.items():
        print(f"Saved app/raw/{name}.json ({count} data points)")

    if args.load_db:
        add_to_db(replace=args.replace)


if __name__ == "__main__":
    main()
