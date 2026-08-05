"""Legacy entry point — use `python -m scripts.fitbit_fetch` instead."""

import asyncio

from scripts.fitbit_fetch import fetch_raw


async def get_all_vitals():
    counts = await fetch_raw(days=90, credentials=None)
    for name, count in counts.items():
        print(f"--- {name.upper()} ---")
        print(f"{count} data points saved to app/raw/{name}.json")


if __name__ == "__main__":
    asyncio.run(get_all_vitals())
