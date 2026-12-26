#!/usr/bin/env python3
"""Builds epg.xml: Australian Fox Sports channels + UK Sky Sports / TNT Sports."""
import gzip, json, re, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape

AU_BASE = "https://raw.githubusercontent.com/Jinx8004NEW/FoxtelEPG/main/data"
UK_URL = "https://raw.githubusercontent.com/farleyflex/epg-guide/main/epg.xml.gz"
AU_CHANNELS = [
    ("FSN", "Fox Sports News"), ("FS1", "Fox Cricket"), ("SP2", "Fox League"),
    ("FS3", "Fox Sports 503"), ("FAF", "Fox Footy"), ("FSP", "Fox Sports 505"),
    ("SPS", "Fox Sports 506"), ("FSS", "Fox Sports 507"), ("ESP", "ESPN"),
    ("ES2", "ESPN2"), ("RTV", "Racing.com"), ("UFC", "Main Event UFC"),
]
UK_MATCH = re.compile(r"sky\s*sports|tnt\s*sports", re.I)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "sports-epg"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception:
            if attempt == 4:
                raise
            time.sleep(5 * (attempt + 1))


def ts(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y%m%d%H%M%S +0000")


def build_au():
    chans, progs = [], []
    index = json.loads(get(f"{AU_BASE}/index.json"))
    cutoff = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    for tag, name in AU_CHANNELS:
        chans.append(f'  <channel id="{tag}"><display-name>{escape(name)}</display-name></channel>')
        events = {}
        for date in sorted(d for d in index.get(tag, []) if d >= cutoff):
            try:
                day = json.loads(get(f"{AU_BASE}/{tag}/{date}.json"))
            except Exception as e:
                print(f"skip {tag} {date}: {e}", file=sys.stderr)
                continue
            for ev in day.get("events", []):
                if ev.get("placeholder") or not ev.get("scheduledDate"):
                    continue
                events[ev["scheduledDate"]] = ev
        for start in sorted(events):
            ev = events[start]
            stop = start + int(ev.get("duration") or 0) * 60000
            p = [f'  <programme start="{ts(start)}" stop="{ts(stop)}" channel="{tag}">',
                 f'    <title lang="en">{escape(ev.get("programTitle") or "")}</title>']
            if ev.get("episodeTitle"):
                p.append(f'    <sub-title lang="en">{escape(ev["episodeTitle"])}</sub-title>')
            p.append('    <category lang="en">Sports</category>')
            if ev.get("imageUrl"):
                p.append(f'    <icon src="{escape(ev["imageUrl"], {chr(34): "&quot;"})}"/>')
            p.append("  </programme>")
            progs.append("\n".join(p))
    return chans, progs


def build_uk():
    xml = gzip.decompress(get(UK_URL)).decode("utf-8")
    chans, ids = [], set()
    for m in re.finditer(r'<channel id="([^"]+)">.*?</channel>', xml, re.S):
        if m.group(1).lower().endswith(".uk") and UK_MATCH.search(m.group(0)):
            ids.add(m.group(1))
            chans.append("  " + m.group(0))
    progs = []
    for m in re.finditer(r"<programme [^>]*>.*?</programme>", xml, re.S):
        c = re.search(r'channel="([^"]+)"', m.group(0))
        if c and c.group(1) in ids:
            progs.append("  " + m.group(0))
    return chans, progs


def main():
    chans, progs, ok = [], [], 0
    for name, fn in (("AU", build_au), ("UK", build_uk)):
        try:
            c, p = fn()
            print(f"{name}: {len(c)} channels, {len(p)} programmes")
            if p:
                ok += 1
            chans += c
            progs += p
        except Exception as e:
            print(f"{name} failed: {e}", file=sys.stderr)
    if not ok:
        sys.exit("no guide data fetched; keeping the previous file")
    out = ('<?xml version="1.0" encoding="UTF-8"?>\n<tv generator-info-name="sports-epg">\n'
           + "\n".join(chans) + "\n" + "\n".join(progs) + "\n</tv>\n")
    with open("epg.xml", "w", encoding="utf-8") as f:
        f.write(out)
    with gzip.open("epg.xml.gz", "wb") as f:
        f.write(out.encode("utf-8"))


if __name__ == "__main__":
    main()
