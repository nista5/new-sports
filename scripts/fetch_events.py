#!/usr/bin/env python3
"""Fetch tonight-events JSON from LiveXO API with retry + validation."""

import json
import sys
import time
import datetime
import urllib.request
import urllib.error

API_URL     = "https://www.livexo.fun/api/public/tonight-events"
OUTPUT_FILE = "tonight-events.json"
RETRIES     = 3
TIMEOUT     = 30  # seconds


def fetch(url: str) -> str:
    """Fetch raw text with retry."""
    last_err = None
    for attempt in range(1, RETRIES + 1):
        try:
            print(f"→ Attempt {attempt}/{RETRIES}: {url}")
            req = urllib.request.Request(url, headers={"User-Agent": "events-fetcher/1.0"})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                return resp.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError) as e:
            last_err = e
            print(f"  ⚠️ Failed: {e}")
            if attempt < RETRIES:
                time.sleep(5)
    raise RuntimeError(f"All {RETRIES} attempts failed: {last_err}")


def parse_json(raw: str) -> dict:
    """Extract and parse JSON object from raw text."""
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found in response")
    return json.loads(raw[start:end + 1])


def validate(data: dict) -> None:
    for key in ("live", "upcoming", "recent"):
        if key not in data:
            print(f"⚠️ Missing key: {key}")


def main() -> int:
    try:
        raw  = fetch(API_URL)
        data = parse_json(raw)
    except Exception as e:
        print(f"❌ {e}")
        return 1

    validate(data)

    # metadata
    data["_meta"] = {
        "fetchedAt": datetime.datetime.now(datetime.UTC).isoformat().replace("+00:00", "Z"),
        "source": API_URL,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"✅ Saved: {OUTPUT_FILE}")
    print(f"   Live     : {data.get('liveCount', len(data.get('live', [])))}")
    print(f"   Upcoming : {data.get('upcomingCount', len(data.get('upcoming', [])))}")
    print(f"   Recent   : {data.get('recentCount', len(data.get('recent', [])))}")
    print(f"   Total    : {data.get('count', '?')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
