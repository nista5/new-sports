#!/usr/bin/env python3
"""Fetch tonight-events JSON from LiveXO API with retry + validation + stats."""

import json
import sys
import time
import datetime
import urllib.request
import urllib.error

API_URL      = "https://www.livexo.fun/api/public/tonight-events"
OUTPUT_FILE  = "tonight-events.json"
RETRIES      = 3
TIMEOUT      = 30  # seconds

META_NAME      = "Live and Upcoming Sports Data"
TELEGRAM_LINK  = "https://t.me/LiveZoneTV"


# ---------- helpers ----------

def now_utc_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc) \
                   .isoformat().replace("+00:00", "Z")


def now_local_pretty() -> str:
    """e.g. 08:30:21 PM 17-11-2026"""
    return datetime.datetime.now().strftime("%I:%M:%S %p %d-%m-%Y")


# ---------- fetching ----------

def fetch(url: str) -> str:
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
    out = {}
    for e in events:
        sport = e.get("sport", "Unknown")
        out[sport] = out.get(sport, 0) + 1
    return dict(sorted(out.items(), key=lambda x: -x[1]))


def events_without_sources(events: list) -> list:
    bad = []
    for e in events:
        sources = e.get("sources") or []
        usable = [s for s in sources if s.get("streamURL")]
        if not usable:
            bad.append(e.get("title", e.get("id", "?")))
    return bad


def print_stats(out: dict) -> None:
    live     = out.get("live", [])
    upcoming = out.get("upcoming", [])
    recent   = out.get("recent", [])
    total    = len(live) + len(upcoming) + len(recent)

    print("\n" + "=" * 46)
    print("📊 EVENT SUMMARY")
    print("=" * 46)
    print(f"🔴 LIVE      : {len(live)}")
    print(f"🟡 UPCOMING  : {len(upcoming)}")
    print(f"⚪ RECENT    : {len(recent)}")
    print(f"📦 TOTAL     : {total}")
    print("=" * 46)

    print("\n📌 LIVE by sport:")
    for s, n in by_sport(live).items():
        print(f"   {s:12} : {n}")

    print("\n📌 UPCOMING by sport:")
    for s, n in by_sport(upcoming).items():
        print(f"   {s:12} : {n}")

    bad_live = events_without_sources(live)
    if bad_live:
        print(f"\n⚠️ LIVE events with no usable streamURL: {len(bad_live)}")
        for t in bad_live:
            print(f"   - {t}")


# ---------- build output ----------

def build_output(data: dict) -> dict:
    """metadata আগে, তারপর live/upcoming/recent arrays."""
    live     = data.get("live", [])
    upcoming = data.get("upcoming", [])
    recent   = data.get("recent", [])

    return {
        "succeeded":        True,
        "name":             META_NAME,
        "telegram_channel": TELEGRAM_LINK,
        "last_update_time": now_local_pretty(),
        "fetched_at_utc":   now_utc_iso(),
        "source":           API_URL,
        "count":            len(live) + len(upcoming) + len(recent),
        "liveCount":        len(live),
        "upcomingCount":    len(upcoming),
        "recentCount":      len(recent),
        "live":             live,
        "upcoming":         upcoming,
        "recent":           recent,
    }


# ---------- main ----------

def main() -> int:
    try:
        raw  = fetch(API_URL)
        data = parse_json(raw)
    except Exception as e:
        print(f"❌ {e}")
        return 1

    validate(data)

    out = build_output(data)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Saved: {OUTPUT_FILE}")
    print_stats(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
