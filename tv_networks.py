#!/usr/bin/env python3
"""Research helper: reads each competition's TV rights list from TheSportsDB into tv_rights.json."""
import json, sys, time, urllib.request

IDS = [4328, 4329, 4396, 4397, 4330, 4331, 4332, 4334, 4335, 4337, 4344, 4339, 4356, 4480, 4481, 5071,
       4482, 4570, 4668, 4429, 4849, 4456, 4416, 4387, 4433, 4391, 4424, 4370, 4486, 4443, 4461, 4460,
       4554, 4464, 4517, 4581, 4483, 4399, 4400, 4401, 4485, 4506, 4490, 4844, 4801, 4463, 4458, 4562]
out = {}
for i in IDS:
    for attempt in range(4):
        try:
            req = urllib.request.Request(f"https://www.thesportsdb.com/api/v1/json/123/lookupleague.php?id={i}",
                                         headers={"User-Agent": "sports-epg"})
            with urllib.request.urlopen(req, timeout=30) as r:
                rows = (json.loads(r.read()) or {}).get("leagues") or []
            if rows:
                l = rows[0]
                out[str(i)] = {"league": l.get("strLeague"), "sport": l.get("strSport"),
                               "country": l.get("strCountry"), "tv": l.get("strTvRights")}
                print(i, l.get("strLeague"), "|", l.get("strSport"), "|", len(l.get("strTvRights") or ""))
            else:
                print(i, "nothing")
            break
        except Exception as e:
            print(i, e, file=sys.stderr)
            time.sleep(65 if "429" in str(e) else 5)
    time.sleep(3)
with open("tv_rights.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
