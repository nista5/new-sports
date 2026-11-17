#!/usr/bin/env python3
"""Fetch tonight-events JSON from LiveXO API with retry + validation + stats."""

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


# ---------- fetching ----------

def fetch(url: str) -> str:
    """Fetch raw text with retry."""
    last_err = None
    for attempt in range(1, RETRIES + 1):
        try:
            print(f"→ Attempt {attempt}/{RETRIES}: {url}")
            req = urllib.request.Request(
                url, headers={"User-Agent": "events-fetcher/1.0"}
            )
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
        elif not isinstance(data[key], list):
            print(f"⚠️ '{key}' is not a list")


# ---------- stats ----------

def by_sport(events: list) -> dict:
    """Group event count by sport."""
    out = {}
    for e in events:
        sport = e.get("sport", "Unknown")
        out[sport] = out.get(sport, 0) + 1
    return dict(sorted(out.items(), key=lambda x: -x[1]))


def events_without_sources(events: list) -> list:
    """Return titles of events with no sources or empty streamURL."""
    bad = []
    for e in events:
        sources = e.get("sources") or []
        usable = [s for s in sources if s.get("streamURL")]
        if not usable:
            bad.append(e.get("title", e.get("id", "?")))
    return bad


def print_stats(data: dict) -> None:
    live     = data.get("live", [])
    upcoming = data.get("upcoming", [])
    recent   = data.get("recent", [])
    total    = len(live) + len(upcoming) + len(recent)

    print("\n" + "=" * 46)
    print("📊 EVENT SUMMARY (actual array counts)")
    print("=" * 46)
    print(f"🔴 LIVE      : {len(live)}")
    print(f"🟡 UPCOMING  : {len(upcoming)}")
    print(f"⚪ RECENT    : {len(recent)}")
    print(f"📦 TOTAL     : {total}")
    print("=" * 46)

    # API-র দাবি vs আসল সংখ্যা
    api_claims = {
        "liveCount":     data.get("liveCount"),
        "upcomingCount": data.get("upcomingCount"),
        "recentCount":   data.get("recentCount"),
        "count":         data.get("count"),
    }
    actual = {
        "liveCount":     len(live),
        "upcomingCount": len(upcoming),
        "recentCount":   len(recent),
        "count":         total,
    }
    if api_claims != actual:
        print("\n⚠️ API-declared counts differ from actual:")
        for k in api_claims:
            if api_claims[k] != actual[k]:
                print(f"   {k:14}: API={api_claims[k]}  actual={actual[k]}")

    # sport breakdown
    print("\n📌 LIVE by sport:")
    for s, n in by_sport(live).items():
        print(f"   {s:12} : {n}")

    print("\n📌 UPCOMING by sport:")
    for s, n in by_sport(upcoming).items():
        print(f"   {s:12} : {n}")

    # missing streams
    bad_live = events_without_sources(live)
    if bad_live:
        print(f"\n⚠️ LIVE events with no usable streamURL: {len(bad_live)}")
        for t in bad_live:
            print(f"   - {t}")


# ---------- main ----------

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
        "fetchedAt": datetime.datetime.now(datetime.UTC)
                       .isoformat().replace("+00:00", "Z"),
        "source": API_URL,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Saved: {OUTPUT_FILE}")
    print_stats(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
