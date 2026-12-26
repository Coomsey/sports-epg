#!/usr/bin/env python3
"""Research helper: asks TheSportsDB which TV channels show each sport over the next few days.
Writes tv_networks.json: sport -> country -> channel -> {count, leagues}."""
import json, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

SPORTS = ["Soccer", "Cricket", "Tennis", "Darts", "Fighting", "Motorsport", "Baseball",
          "American Football", "Rugby", "Basketball", "Australian Football"]
DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 4
out, raw = {}, 0
today = datetime.now(timezone.utc).date()
for sport in SPORTS:
    for offset in range(DAYS):
        day = today + timedelta(days=offset)
        url = "https://www.thesportsdb.com/api/v1/json/123/eventstv.php?" + urllib.parse.urlencode({"d": str(day), "s": sport})
        rows = []
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "sports-epg"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = json.loads(r.read()) or {}
                rows = data.get("tvevents") or data.get("tv") or data.get("events") or []
                break
            except Exception as e:
                print(f"{sport} {day}: {e}", file=sys.stderr)
                time.sleep(65 if "429" in str(e) else 5)
        raw += len(rows)
        print(f"{sport} {day}: {len(rows)} listings")
        for r in rows:
            ch, country, league = r.get("strChannel"), r.get("strCountry") or "?", r.get("strLeague") or r.get("strEvent") or "?"
            if not ch:
                continue
            slot = out.setdefault(sport, {}).setdefault(country, {}).setdefault(ch.strip(), {"count": 0, "leagues": {}})
            slot["count"] += 1
            slot["leagues"][league] = slot["leagues"].get(league, 0) + 1
        time.sleep(3)
print("total listings:", raw)
with open("tv_networks.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, sort_keys=True)
