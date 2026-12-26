#!/usr/bin/env python3
"""Builds epg.xml: Australian Fox Sports + UK Sky Sports / TNT Sports + US sports channels."""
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
US_IDS = {
    "ESPN.us", "ESPNNews.us", "foxsports1.us", "foxsports2.us", "NFLNetwork.us",
    "GolfChannel.us", "MLBNetwork.us", "CBSSportsNetwork.us", "BigTenNetwork.us",
    "TNT.us", "USANetwork.us", "HBO.us", "HBO2.us",
}
US_EXTRA_URL = "https://raw.githubusercontent.com/acidjesuz/EPGTalk/master/guide.xml.gz"
US_EXTRA_IDS = {
    "I209.12444.schedulesdirect.org",   # ESPN 2
    "I208.45654.schedulesdirect.org",   # ESPNU
    "I611.89535.schedulesdirect.org",   # SEC Network
    "I612.111871.schedulesdirect.org",  # ACC Network
    "I216.32281.schedulesdirect.org",   # NBA TV
    "I215.58690.schedulesdirect.org",   # NHL Network
    "I217.33395.schedulesdirect.org",   # Tennis Channel
    "I247.11867.schedulesdirect.org",   # TBS
    "I211.65025.schedulesdirect.org",   # NFL RedZone
    "I392.76942.gracenote.com",         # beIN Sports US
    "I421.30189.schedulesdirect.org",   # Fox Sports Racing
    "I619.194412.schedulesdirect.org",  # NBC Sports Network
    "I419.63138.gracenote.com",         # NBC Sports Bay Area
    "I630.71465.gracenote.com",         # NBC Sports Boston
    "I438.73565.gracenote.com",         # NBC Sports California
    "I25.183131.gracenote.com",         # Chicago Sports Network (was NBC Sports Chicago)
    "I424.32537.gracenote.com",         # Monumental Sports Network (was NBC Sports Washington)
}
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


def filter_xmltv(url, want):
    """Copy the channels (and their programmes) for which want(id, element_text) is true."""
    xml = gzip.decompress(get(url)).decode("utf-8")
    chans, ids = [], set()
    for m in re.finditer(r'<channel id="([^"]+)">.*?</channel>', xml, re.S):
        if want(m.group(1), m.group(0)):
            ids.add(m.group(1))
            chans.append("  " + m.group(0))
    progs = []
    for m in re.finditer(r"<programme [^>]*>.*?</programme>", xml, re.S):
        c = re.search(r'channel="([^"]+)"', m.group(0))
        if c and c.group(1) in ids:
            progs.append("  " + m.group(0))
    return chans, close_gaps(progs)


def when(stamp):
    return datetime.strptime(stamp, "%Y%m%d%H%M%S %z")


def close_gaps(progs, limit_hours=12):
    """Some sources cut a programme off at midnight; stretch it to the next start."""
    by_chan = {}
    for i, p in enumerate(progs):
        head = p[:p.index(">")]
        st, sp, ch = (re.search(k + r'="([^"]+)"', head) for k in ("start", "stop", "channel"))
        if st and sp and ch:
            by_chan.setdefault(ch.group(1), []).append((when(st.group(1)), i, sp.group(1)))
    for items in by_chan.values():
        items.sort()
        for (_, i, stop), (nxt, _, _) in zip(items, items[1:]):
            gap = nxt - when(stop)
            if timedelta(0) < gap <= timedelta(hours=limit_hours):
                new_stop = nxt.astimezone(timezone.utc).strftime("%Y%m%d%H%M%S +0000")
                progs[i] = progs[i].replace(f'stop="{stop}"', f'stop="{new_stop}"', 1)
    return progs


def build_uk():
    return filter_xmltv(UK_URL, lambda i, t: i.lower().endswith(".uk") and bool(UK_MATCH.search(t)))


def build_us():
    return filter_xmltv(UK_URL, lambda i, t: i in US_IDS)


def build_us_extra():
    return filter_xmltv(US_EXTRA_URL, lambda i, t: i in US_EXTRA_IDS)


def main():
    chans, progs, ok = [], [], 0
    for name, fn in (("AU", build_au), ("UK", build_uk), ("US", build_us), ("US extra", build_us_extra)):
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
