#!/usr/bin/env python3
"""Builds epg.xml: Australian Fox Sports + UK Sky Sports / TNT Sports + US sports channels."""
import gzip, json, os, re, sys, tempfile, time, unicodedata, urllib.parse, urllib.request
import headers
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import unescape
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
    "I353.14755.schedulesdirect.org",   # Bloomberg TV
    "I619.194412.schedulesdirect.org",  # NBC Sports Network
    "I419.63138.gracenote.com",         # NBC Sports Bay Area
    "I630.71465.gracenote.com",         # NBC Sports Boston
    "I438.73565.gracenote.com",         # NBC Sports California
    "I25.183131.gracenote.com",         # Chicago Sports Network (was NBC Sports Chicago)
    "I424.32537.gracenote.com",         # Monumental Sports Network (was NBC Sports Washington)
}
FTA_BASE = "https://raw.githubusercontent.com/matthuisman/i.mjh.nz/master/au"
FTA_CITIES = ["Melbourne", "Sydney", "Brisbane", "Perth", "Adelaide"]
FTA_DAYS = 5
UK_MATCH = re.compile(r"sky\s*sports|tnt\s*sports", re.I)


GUIDE_CACHE = tempfile.mkdtemp(prefix="guides-")


def get(url):
    """Download an address; the country guides are kept for the rest of this build, as two steps read them."""
    if not re.search(r"epgshare01\.online|iptv-epg\.org", url):
        return download(url)
    path = os.path.join(GUIDE_CACHE, re.sub(r"\W+", "_", url))
    if not os.path.exists(path):
        data = download(url)
        with open(path, "wb") as f:
            f.write(data)
    with open(path, "rb") as f:
        return f.read()


def download(url):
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
    remember_fox_photos(progs)
    return chans, progs


ART_BASE = "https://raw.githubusercontent.com/Coomsey/sports-epg/main/art"
# slug: (label on the image, title keywords, colour 1, colour 2). First match wins.
ART = {
    "darts": ("Darts", r"\bdarts?\b", (150, 20, 30), (25, 10, 14)),
    "cricket": ("Cricket", r"cricket|\btest\b|\bashes\b|\bbbl\b|big bash|\bt20\b|\bodi\b", (16, 110, 62), (6, 32, 26)),
    "nfl": ("NFL", r"\bnfl\b|super bowl|redzone", (12, 44, 110), (120, 16, 28)),
    "nba": ("NBA", r"\bnba\b", (214, 92, 20), (60, 18, 10)),
    "basketball": ("Basketball", r"euroleague|baloncesto|basquete|košark|koszyk|kosárlabda|krepšin|baschet|basketbol|basket\b|μπάσκετ|баскетбол|농구|籃球|basketball|\bwnba\b|\bnbl\b|\bwnbl\b|\bncaab\b", (226, 110, 30), (40, 20, 60)),
    "f1": ("Formula 1", r"formel ?1|f[oó]rmula 1|formu[lł]a 1|forma-1|формула[ -]1|\bf1\b|formula (1|one)|grand prix", (200, 16, 24), (20, 20, 24)),
    "motorsport": ("Motorsport", r"nascar|motogp|rally|supercars|indycar|motorsport|isle of man|speedway|superbike", (228, 120, 12), (30, 22, 20)),
    "golf": ("Golf", r"golf|\bpga\b|ryder cup|solheim|\bliv\b|masters", (20, 120, 80), (10, 40, 56)),
    "tennis": ("Tennis", r"\bteniss?\b|tênis|tenisas|теннис|теніс|τένις|테니스|テニス|網球|tennis|\batp\b|\bwta\b|wimbledon|us open|australian open|roland", (178, 196, 30), (22, 70, 40)),
    "rugbyleague": ("Rugby League", r"\bnrl\b|rugby league|state of origin|super league", (40, 140, 60), (10, 30, 40)),
    "rugby": ("Rugby", r"rugby|six nations|premiership rugby", (22, 64, 120), (10, 18, 40)),
    "afl": ("AFL", r"\bafl\b|\baflw\b|\bvfl\b|aussie rules|\bfooty\b", (170, 22, 36), (20, 30, 90)),
    "boxing": ("Boxing", r"boxing|fight night", (150, 16, 16), (16, 12, 12)),
    "ufc": ("UFC", r"\bufc\b|\bmma\b|cage warriors", (190, 20, 20), (12, 12, 14)),
    "wwe": ("Wrestling", r"\bwwe\b|\baew\b|wrestling", (130, 20, 150), (20, 10, 40)),
    "baseball": ("Baseball", r"\bmlb\b|baseball", (16, 50, 120), (150, 20, 34)),
    "hockey": ("Ice Hockey", r"hokej|hokejs|ishockey|eishockey|jääkiekko|jégkorong|хокке[йя]|хоке[йя]|\bnhl\b|hockey", (20, 110, 170), (10, 24, 50)),
    "snooker": ("Snooker", r"snooker|\bpool\b", (14, 100, 70), (40, 14, 14)),
    "cycling": ("Cycling", r"cycling|tour de france|giro|vuelta", (230, 180, 20), (60, 40, 10)),
    "racing": ("Racing", r"racing|\braces\b", (90, 40, 130), (16, 14, 40)),
    "bowls": ("Bowls", r"\bbowls\b", (20, 110, 90), (14, 30, 40)),
    "collegefootball": ("College\nFootball", r"college football|\bncaaf?\b|bowl game", (120, 30, 30), (20, 30, 70)),
    "football": ("Football", r"eredivisie|primeira|super lig|coppa italia|copa del rey|dfb.pokal|coupe de france|scottish prem|saudi pro|efl league|fotbal|f[uú]tbol|futebol|fu(ß|ss)ball|pi[lł]ka no[zż]na|nogomet|fudbal|fotboll|fodbold|jalkapallo|labdar[uú]g|voetbal|calcio|ποδόσφαιρο|футбол|축구|サッカー|足球|bóng đá|sepak ?bola|premier league|\bpl\b|\befl\b|football|soccer|champions league|uefa|\bfa cup\b|la liga|serie a|bundesliga|\bmls\b|ligue 1|carabao|\bspfl\b|a-league|saturday|goals", (56, 20, 120), (12, 80, 110)),
    "news": ("Sports News", r"\bnews\b|sportscenter|first take|get up", (24, 60, 130), (10, 16, 36)),
    "sport": ("Live Sport", None, (30, 60, 120), (14, 16, 30)),
}
NO_FALLBACK_ART = {"HBO.us", "HBO2.us", "TNT.us", "USANetwork.us", "I247.11867.schedulesdirect.org"}


FOX_PHOTOS = []  # (start, stop, sport, title words, image) for Fox programmes, filled by build_au
STOP_WORDS = {
    "live", "the", "and", "day", "of", "v", "vs", "at", "in", "a", "test", "s1", "s2", "s3", "new",
    "highlights", "football", "league", "premier", "cricket", "world", "tour", "open", "championship",
    "sports", "sport", "sky", "tnt", "fox", "best", "classic", "mini", "game", "games", "week", "night",
    "session", "final", "round", "international", "women's", "men's", "cup", "get",
}


def sport_of(title):
    return next((k for k, v in ART.items() if v[1] and re.search(v[1], title)), None)


def words(title):
    return {w for w in re.findall(r"[a-z0-9']+", title) if len(w) > 2 and w not in STOP_WORDS}


def remember_fox_photos(progs):
    for p in progs:
        ic = re.search(r'<icon src="([^"]+)"', p)
        st, sp = re.search(r'start="([^"]+)"', p), re.search(r'stop="([^"]+)"', p)
        if not ic or "placeholder" in ic.group(1) or not st or not sp:
            continue
        if 'channel="FSN"' in p:  # Fox Sports News artwork is channel branding, not a sport photo
            continue
        title = " ".join(re.findall(r"<(?:sub-)?title[^>]*>([^<]*)", p)).lower()
        FOX_PHOTOS.append((when(st.group(1)), when(sp.group(1)), sport_of(title), words(title), ic.group(1)))


def fox_photo(start, stop, sport, title_words, same_time_only=False):
    """A Fox photo for the same sport: the same event if it is on at the same time,
    else the most-used photo of that sport whose programme name shares a word with this one."""
    best, best_score, usual = None, 0, {}
    for f_start, f_stop, f_sport, f_words, image in FOX_PHOTOS:
        same_sport = bool(sport) and f_sport == sport
        shared = len(title_words & f_words)
        if same_sport and shared:
            hits = usual.setdefault(image, [0, 0])
            hits[0] = max(hits[0], shared)
            hits[1] += 1
        if f_start < stop and start < f_stop:
            score = shared + (2 if same_sport else 0)
            if score > best_score and (shared >= 2 or (same_sport and shared)):
                best, best_score = image, score
    if best or same_time_only:
        return best
    return max(usual, key=lambda k: tuple(usual[k])) if usual else None


MATCH_DIR = "art/match"
MATCH_USED = set()
TRAIL = re.compile(
    r"\s*(?:[-,:(]|\b\d{1,2}\.\d{2}(?:\.\d{2,4})?\b|\b(?:19|20)\d{2}\b|'\d{2}|\b\d+(?:st|nd|rd|th)\b"
    r"|\b(?:highlights?|hlts|review|60mins|day \d|ko \d|generic)\b).*$", re.I)


def match_up(title, sub, allow_at=False):
    """Split 'Arsenal v Chelsea 26.12' into the two sides and what is left over."""
    text = unescape(sub or "")
    seps = r"v|vs|vs\.|@|at" if allow_at else r"v|vs|vs\.|@"
    m = re.search(rf"^(.*?)\s+({seps})\s+(.+)$", text, re.I)
    if not m:
        return None
    home = re.split(r"[:\u2013]|\s-\s", m.group(1))[-1].strip()
    home = re.sub(r"^(?:\d+-|generic best of\s+)", "", home, flags=re.I).strip()
    rest = m.group(3).strip()
    away = TRAIL.sub("", rest).strip()
    foot = rest[len(away):].strip(" -,:()")
    foot = re.sub(r"\b60mins\b", "", foot, flags=re.I).strip()
    for side in (home, away):
        if not (2 <= len(side) <= 28) or len(side.split()) > 4 or not re.search(r"[A-Za-z]", side):
            return None
    sep = "at" if m.group(2).lower() in ("@", "at") else "v"
    top = unescape(title or "")
    live = bool(re.match(r"live\b", top, re.I))
    top = re.sub(r"^live\b[:\s]*", "", top, flags=re.I).strip() or "Live"
    top = re.sub(r"\s*:\s*[^:]*\s(?:v|vs\.?|@|at)\s.*$", "", top, flags=re.I).strip() or top
    return top, home, sep, away, foot[:48], live


TSDB = "https://www.thesportsdb.com/api/v1/json/123"
TSDB_LEAGUES = {  # id: name, for the match pictures (with club badges) that TheSportsDB publishes
    4328: "English Premier League", 4480: "UEFA Champions League", 4329: "English League Championship",
    4481: "UEFA Europa League", 4482: "FA Cup", 4570: "EFL Cup", 4330: "Scottish Premiership",
    4391: "NFL", 4387: "NBA",
}
TSDB_DAYS = 5
MATCH_PHOTOS = []  # (date, home words, away words, picture address)
ALIASES = {
    "man utd": "manchester united", "man united": "manchester united", "man city": "manchester city",
    "wolves": "wolverhampton wanderers", "spurs": "tottenham hotspur", "nottm forest": "nottingham forest",
    "psg": "paris saint germain", "paris sg": "paris saint germain", "inter": "inter milan",
    "atletico": "atletico madrid", "bayern": "bayern munich", "dortmund": "borussia dortmund",
}
TEAM_NOISE = {"fc", "afc", "cf", "sc", "ac", "the", "and", "club", "de"}


def team_words(name):
    name = unicodedata.normalize("NFKD", unescape(name)).encode("ascii", "ignore").decode()
    name = re.sub(r"[^a-z0-9 ]", " ", name.lower().replace("&", " and "))
    name = ALIASES.get(" ".join(name.split()), name)
    return frozenset(w for w in name.split() if w not in TEAM_NOISE)


def same_team(a, b):
    return bool(a) and bool(b) and (a <= b or b <= a)


PHOTO_CACHE_FILE = "match_pictures.json"
PHOTO_CACHE = {}       # "home|away|date" -> picture address, or "" when the service has none
PHOTO_WANTED = {}      # matches seen in this build that still need looking up -> how soon they are on
LOOKUPS_PER_BUILD = 9  # the free service only allows a few requests at a time
SEARCH_NAMES = {
    "brighton": "Brighton and Hove Albion", "wolves": "Wolverhampton Wanderers", "tottenham": "Tottenham Hotspur",
    "newcastle": "Newcastle United", "west ham": "West Ham United", "leeds": "Leeds United",
    "man utd": "Manchester United", "man city": "Manchester City", "nottm forest": "Nottingham Forest",
    "leicester": "Leicester City", "psg": "Paris SG", "atletico madrid": "Atletico Madrid",
    "hearts": "Heart of Midlothian", "hibs": "Hibernian", "sheff utd": "Sheffield United",
    "man united": "Manchester United", "atlético": "Atletico Madrid", "internazionale": "Inter Milan",
    "sheff wed": "Sheffield Wednesday", "qpr": "Queens Park Rangers", "west brom": "West Bromwich Albion",
}


def tsdb(call):
    req = urllib.request.Request(f"{TSDB}/{call}", headers={"User-Agent": "sports-epg"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return (json.loads(r.read()) or {})


def load_match_photos():
    """Load the match pictures found on earlier builds."""
    try:
        with open(PHOTO_CACHE_FILE, encoding="utf-8") as f:
            PHOTO_CACHE.update(json.load(f))
    except Exception:
        pass
    for key, pic in PHOTO_CACHE.items():
        home, away, date = key.split("|")
        if pic:
            MATCH_PHOTOS.append((date, team_words(home), team_words(away), pic))


WANTED_TITLES = {}
LEAGUE_FILES = [  # how the listing names a competition -> how TheSportsDB names its files
    (r"premier league|super sunday|\bsnf\b|\bmnf\b|friday night football", ["English_Premier_League"]),
    (r"champions league", ["UEFA_Champions_League"]),
    (r"europa", ["UEFA_Europa_League"]),
    (r"\befl\b|championship", ["English_League_Championship", "English_League_1", "English_League_2"]),
    (r"spfl|scottish", ["Scottish_Premiership", "Scottish_Premier_League"]),
    (r"fa cup", ["FA_Cup"]),
]


def exact_fixture(title, names, date):
    """Second try: ask for the fixture by its exact file name, which the plain search can miss."""
    day = datetime.strptime(date, "%Y-%m-%d").date()
    for pattern, leagues in LEAGUE_FILES:
        if not re.search(pattern, title, re.I):
            continue
        for league in leagues:
            for shift in (0, -1, 1):
                name = f"{league}_{day + timedelta(days=shift)}_{names[0]}_vs_{names[1]}".replace(" ", "_")
                time.sleep(3)
                events = tsdb(f"searchfilename.php?e={urllib.parse.quote(name)}").get("event") or []
                for ev in events:
                    print(f"   exact: {ev.get('strEvent')} on {ev.get('dateEvent')}, picture: {bool(ev.get('strThumb'))}")
                    return ev.get("strThumb") or ev.get("strBanner") or ev.get("strPoster") or ""
        break
    return ""


def find_more_match_photos():
    """Look up a few of the matches that have no picture yet; the rest wait for the next build."""
    today = datetime.now(timezone.utc).date()
    for key in [k for k in PHOTO_CACHE if k.split("|")[2] < str(today - timedelta(days=10))]:
        del PHOTO_CACHE[key]
    found = 0
    for key in sorted(PHOTO_WANTED, key=PHOTO_WANTED.get)[:LOOKUPS_PER_BUILD]:
        home, away, date = key.split("|")
        names = [SEARCH_NAMES.get(n.lower(), n) for n in (home, away)]
        query = urllib.parse.quote(f"{names[0]}_vs_{names[1]}".replace(" ", "_"))
        try:
            year = int(date[:4]) if int(date[5:7]) >= 7 else int(date[:4]) - 1
            events = tsdb(f"searchevents.php?e={query}&s={year}-{year + 1}").get("event") or []
        except Exception as e:
            print(f"match pictures: {home} v {away}: {e}", file=sys.stderr)
            break  # most likely the request limit; try again next build
        pic = ""
        for ev in events:
            try:
                apart = abs((datetime.strptime(ev.get("dateEvent") or "", "%Y-%m-%d")
                             - datetime.strptime(date, "%Y-%m-%d")).days)
            except ValueError:
                continue
            print(f"   result: {ev.get('strEvent')} on {ev.get('dateEvent')}, picture: {bool(ev.get('strThumb'))}")
            if apart <= 1:  # the listing and the service can differ by a day (time zones)
                pic = ev.get("strThumb") or ev.get("strBanner") or ev.get("strPoster") or ""
                break
        if not pic:
            try:
                pic = exact_fixture(WANTED_TITLES.get(key, ""), names, date)
            except Exception as e:
                print(f"match pictures: {home} v {away}: {e}", file=sys.stderr)
                break
        PHOTO_CACHE[key] = pic
        found += bool(pic)
        print(f"match pictures: {home} v {away} {date}: {len(events)} results, {'found' if pic else 'none'}")
        time.sleep(4)
    print(f"match pictures: {found} new, {sum(1 for v in PHOTO_CACHE.values() if v)} known, "
          f"{max(0, len(PHOTO_WANTED) - LOOKUPS_PER_BUILD)} still to look up")
    with open(PHOTO_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(PHOTO_CACHE, f, indent=1, sort_keys=True)


def match_photo(home, away, foot, start):
    """A published picture for this exact match, if TheSportsDB has one near this date."""
    if not MATCH_PHOTOS:
        return None
    h, a = team_words(home), team_words(away)
    dm = re.search(r"\b(\d{1,2})\.(\d{2})\b", foot or "")
    for date, eh, ea, pic in MATCH_PHOTOS:
        if not ((same_team(h, eh) and same_team(a, ea)) or (same_team(h, ea) and same_team(a, eh))):
            continue
        try:
            when_played = datetime.strptime(date, "%Y-%m-%d").date()
        except ValueError:
            continue
        if dm:
            for shift in (0, -1, 1):
                d = when_played + timedelta(days=shift)
                if (d.day, d.month) == (int(dm.group(1)), int(dm.group(2))):
                    return pic
        elif start and abs((start.date() - when_played).days) <= 1:
            return pic
    return None


TOP_GAMES = re.compile(r"premier league|champions league|super sunday|\bsnf\b|\bmnf\b|europa|fa cup", re.I)


def want_photo(home, away, foot, start, live, sport, title=""):
    """Queue a live football match for a picture lookup."""
    if not (live and start and sport in ("football", "sport", None)):
        return
    now = datetime.now(timezone.utc)
    if start < now - timedelta(hours=6):
        return
    key = f"{home}|{away}|{start.date()}"
    if key not in PHOTO_CACHE and key not in PHOTO_WANTED:
        h, a = team_words(home), team_words(away)
        for other in list(PHOTO_WANTED) + list(PHOTO_CACHE):  # the same game under other spellings
            oh, oa, day = other.split("|")
            if day == str(start.date()) and same_team(h, team_words(oh)) and same_team(a, team_words(oa)):
                return
    if key not in PHOTO_CACHE:
        rank = (0 if TOP_GAMES.search(title) else 1, start)
        PHOTO_WANTED[key] = min(PHOTO_WANTED.get(key, rank), rank)
        WANTED_TITLES[key] = title


RELAY_OK = None


def relay(picture):
    """Serve a published picture through the wsrv.nl image relay: a smaller JPEG whose address ends in .jpg.
    The player app did not show the pictures straight from the picture site."""
    global RELAY_OK
    address = ("https://wsrv.nl/?url=" + urllib.parse.quote(picture.split("://", 1)[1], safe="/")
               + "&w=960&output=jpg&q=82&filename=match.jpg")
    if RELAY_OK is None:
        try:
            req = urllib.request.Request(address, headers={"User-Agent": "sports-epg"})
            with urllib.request.urlopen(req, timeout=30) as r:
                RELAY_OK = r.status == 200 and r.headers.get("Content-Type", "").startswith("image/")
                print(f"picture relay: {r.status} {r.headers.get('Content-Type')} {len(r.read())} bytes")
        except Exception as e:
            RELAY_OK = False
            print(f"picture relay failed: {e}", file=sys.stderr)
    return address if RELAY_OK else picture


def match_art(title, sub, sport, start=None):
    """A published match picture if there is one; else a drawn header with both clubs' logos;
    else a drawn header naming both sides."""
    parts = match_up(title, sub, allow_at=bool(sport))
    if not parts:
        return None
    published = match_photo(parts[1], parts[3], parts[4], start)
    if published:
        return relay(published)
    want_photo(parts[1], parts[3], parts[4], start, parts[5], sport, title)
    try:
        import cards
    except Exception:
        return None
    slug = sport or "sport"
    game = headers.find_game(f"{title} {sub}", parts[1], parts[3], start)
    if game:
        home, away = game
        l1, l2 = headers.logo(home["logo"]), headers.logo(away["logo"])
        if l1 is not None and l2 is not None:
            top, _, sep, _, foot, live = parts
            names = (home["short"] or parts[1], away["short"] or parts[3])
            name = cards.logo_name(slug, top, names[0], sep, names[1], foot, live, home["logo"], away["logo"])
            path = os.path.join(MATCH_DIR, name)
            if not os.path.exists(path):
                os.makedirs(MATCH_DIR, exist_ok=True)
                cards.logo_card(path, top, names[0], sep, names[1], foot, live, l1, l2, ART[slug][2], ART[slug][3])
            MATCH_USED.add(name)
            return f"{ART_BASE}/match/{name}"
    name = cards.match_name(slug, *parts)
    path = os.path.join(MATCH_DIR, name)
    if not os.path.exists(path):
        os.makedirs(MATCH_DIR, exist_ok=True)
        cards.match_card(path, *parts, ART[slug][2], ART[slug][3])
    MATCH_USED.add(name)
    return f"{ART_BASE}/match/{name}"


SHOW_COUNTS = {}  # how often each programme name is on the UK channels in this build
SPORT_LABELS = {re.sub(r"\s+", " ", v[0].lower()) for v in ART.values()}


def count_shows(progs):
    for p in progs:
        ch = re.search(r'channel="([^"]+)"', p)
        tm = re.search(r"<title[^>]*>([^<]*)", p)
        if ch and tm and ch.group(1).lower().endswith(".uk"):
            key = headers.show_key(tm.group(1))
            SHOW_COUNTS[key] = SHOW_COUNTS.get(key, 0) + 1


def kicker(channel):
    c = channel.lower()
    if "tnt" in c:
        return "TNT Sports"
    return "Sky Sports News" if "news" in c else "Sky Sports"


def show_art(title, channel, sport):
    """A header for a studio show or other repeated programme: TVmaze artwork, else a drawn title card."""
    clean = re.sub(r"^live\b[:\s]*", "", unescape(title), flags=re.I).strip()
    key = headers.show_key(title)
    if not clean or SHOW_COUNTS.get(key, 0) < 2 or clean.lower() in SPORT_LABELS:
        return None
    pic = headers.show_picture(title)
    if pic:
        return relay(pic)
    try:
        import cards
    except Exception:
        return None
    slug = sport or sport_of(re.sub(r"(sky|sports|tnt)", r" \1 ", channel.lower())) or "sport"
    if slug == "news":
        slug = "sport"
    k = kicker(channel)
    name = cards.show_name(k, clean, ART[slug][2], ART[slug][3])
    path = os.path.join(MATCH_DIR, name)
    if not os.path.exists(path):
        os.makedirs(MATCH_DIR, exist_ok=True)
        cards.show_card(path, k, clean, ART[slug][2], ART[slug][3])
    MATCH_USED.add(name)
    return f"{ART_BASE}/match/{name}"


EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")
TAG = re.compile(r"\s*\[(?:[A-Za-z0-9 .'&;-]{2,24})\]")


def tidy(progs):
    """Take the emoji and [NBA]-style tags out of listings that carry them."""
    out = []
    for p in progs:
        if EMOJI.search(p) or TAG.search(p):
            p = re.sub(r"(<(title|sub-title|desc)[^>]*>)([^<]*)(</\2>)",
                       lambda m: m.group(1) + " ".join(TAG.sub("", EMOJI.sub("", m.group(3))).split()) + m.group(4), p)
        out.append(p)
    return out


KEEP_ICON = {"FS1", "SP2", "FAF"}  # Fox Cricket, Fox League and Fox Footy already name both teams


def fixture_headers(progs):
    """Give every game (any channel) a header for that exact fixture, in place of a general picture."""
    changed = 0
    for i, p in enumerate(progs):
        if "<icon" not in p:
            continue
        ch = re.search(r'channel="([^"]+)"', p)
        if not ch or ch.group(1) in KEEP_ICON or "/Coomsey/sports-epg/" in p:
            continue
        tm = re.search(r"<title[^>]*>([^<]*)", p)
        sm = re.search(r"<sub-title[^>]*>([^<]*)", p)
        if not sm:
            continue
        title = f"{tm.group(1) if tm else ''} {sm.group(1)}".lower()
        sport = sport_of(title)
        if not sport or sport == "news":
            continue
        st = re.search(r'start="([^"]+)"', p)
        image = match_art(tm.group(1) if tm else "", sm.group(1), sport, when(st.group(1)) if st else None)
        if image:
            progs[i] = re.sub(r'<icon src="[^"]*"\s*/>', f'<icon src="{escape(image, {chr(34): "&quot;"})}"/>', p, count=1)
            changed += 1
    print(f"fixture headers: {changed} games")
    return progs


def prune_match_art():
    if not os.path.isdir(MATCH_DIR):
        return
    for name in os.listdir(MATCH_DIR):
        if name.endswith(".jpg") and name not in MATCH_USED:
            os.remove(os.path.join(MATCH_DIR, name))


def add_art(progs):
    """Give programmes that have no picture a Fox photo of the same sport, or a header card."""
    for i, p in enumerate(progs):
        if "<icon" in p:
            continue
        ch = re.search(r'channel="([^"]+)"', p)
        title = " ".join(re.findall(r"<(?:sub-)?title[^>]*>([^<]*)", p)).lower()
        sport = sport_of(title)
        st, sp = re.search(r'start="([^"]+)"', p), re.search(r'stop="([^"]+)"', p)
        tm = re.search(r"<title[^>]*>([^<]*)", p)
        sm = re.search(r"<sub-title[^>]*>([^<]*)", p)
        image = match_art(tm.group(1) if tm else "", sm.group(1) if sm else "", sport,
                          when(st.group(1)) if st else None)
        uk = bool(ch) and ch.group(1).lower().endswith(".uk")
        if not image and uk and st and sp and sport != "news":
            image = fox_photo(when(st.group(1)), when(sp.group(1)), sport, words(title), same_time_only=True)
        if not image and uk and tm:
            image = show_art(tm.group(1), ch.group(1), sport)
        if not image and st and sp and sport != "news":
            image = fox_photo(when(st.group(1)), when(sp.group(1)), sport, words(title))
        if not image:
            if not sport and ch and ch.group(1) in NO_FALLBACK_ART:
                continue
            image = f"{ART_BASE}/{sport or 'sport'}.jpg"
        progs[i] = p.replace("</programme>", f'<icon src="{escape(image, {chr(34): "&quot;"})}"/></programme>')
    return progs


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
    progs = tidy(progs)
    count_shows(progs)
    return chans, add_art(close_gaps(progs))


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


TITLE_GAME = re.compile(r"^(.{2,60}?)\s*[:\u2013-]\s+([^:]{2,40}? (?:v|vs|vs\.) [^:]{2,40})$")


def title_game(prog):
    """'PL Highlights: Hull v Liverpool' with no second line becomes the show plus the game on its own
    line, so the game gets the same header as on every other channel."""
    if "<sub-title" in prog:
        return prog
    t = re.search(r"<title([^>]*)>([^<]*)</title>", prog)
    m = TITLE_GAME.match(unescape(t.group(2)).strip()) if t else None
    if not m:
        return prog
    show, game = (escape(x.strip()) for x in m.groups())
    return prog.replace(t.group(0), f"<title{t.group(1)}>{show}</title><sub-title{t.group(1)}>{game}</sub-title>", 1)


CHANNEL = re.compile(r'<channel\b[^>]*?\bid="([^"]+)"[^>]*>(.*?)</channel>', re.S)
BAD_ICONS = re.compile(r"sms\.cz|a1\.hr|skylife\.co\.kr|psn\.mn/?$|telerama")  # addresses that do not give a picture
ICONS = {}  # country -> {name: picture address}


def second_logo(country, *names):
    """A channel's logo from another guide of the same country."""
    import world
    if not country:
        return None
    if country not in ICONS:
        ICONS[country] = {}
        try:
            xml = gzip.decompress(get(world.IEPG.format(country))).decode("utf-8", "replace")
            for m in CHANNEL.finditer(xml):
                shown, icon = re.search(r"<display-name[^>]*>([^<]*)", m.group(2)), re.search(r'<icon src="(https://[^"]+)"', m.group(2))
                if shown and icon:
                    ICONS[country].setdefault(world.icon_key(unescape(shown.group(1))), unescape(icon.group(1)))
        except Exception as e:
            print(f"logos {country}: {e}", file=sys.stderr)
    return next((ICONS[country][k] for k in map(world.icon_key, names) if k in ICONS[country]), None)


SHORT_GAME = 50  # minutes; anything shorter than this is a highlights show


def world_game(p, start):
    """A listing in another language that is about a known fixture gets the competition and the teams in
    English, so the game carries the same name and header on every station."""
    import headers
    text = {k: unescape(m.group(1)).strip() if (m := re.search(rf"<{k}[^>]*>([^<]*)", p)) else "" for k in ("title", "sub-title", "desc")}
    sp = re.search(r'stop="([^"]+)"', p)
    stop = when(sp.group(1)) if sp else start + timedelta(hours=2)
    game = headers.spot(text["title"], text["sub-title"], text["desc"], start, stop)
    if not game:
        return p
    comp, home, away, sport, live = game
    show = f"Live {comp}" if live else f"{comp} Highlights" if stop - start < timedelta(minutes=SHORT_GAME) else comp
    names = f"{home} v {away}" if sport == "soccer" else f"{away} at {home}"
    p = re.sub(r"\s*<sub-title[^>]*>.*?</sub-title>|\s*<sub-title[^>]*/>", "", p, flags=re.S)
    return re.sub(r"<title[^>]*>[^<]*</title>",
                  lambda _: f'<title lang="en">{escape(show)}</title><sub-title lang="en">{escape(names)}</sub-title>', p, count=1)


COUNTRY = {}  # channel id -> country, for channels.json
TAKEN_IDS = set()  # channel ids that the earlier parts of the guide already use


def build_world():
    """Rights-holding sports channels in other countries (see world.py)."""
    import world
    index = world.load_logo_index()
    now = datetime.now(timezone.utc)
    first, last = now - timedelta(hours=6), now + timedelta(days=world.DAYS)
    chans, progs, seen, cache, taken = [], [], set(), {}, set(TAKEN_IDS)
    uses = Counter(src["url"] for src in world.SOURCES)
    for number, src in enumerate(world.SOURCES):
        try:
            if src["url"] not in cache:
                cache[src["url"]] = gzip.decompress(get(src["url"])).decode("utf-8", "replace")
            xml = cache[src["url"]]
        except Exception as e:
            print(f"{src['tag']} failed: {e}", file=sys.stderr)
            uses[src["url"]] -= 1
            continue
        uses[src["url"]] -= 1
        if not uses[src["url"]]:
            del cache[src["url"]]
        want, ids, out_id, general = re.compile(src["names"]), {}, {}, set()
        listed, found = None, list(CHANNEL.finditer(xml))
        if number >= world.FIRST_LIVE_ONLY:  # only channels with listings; of two entries for one channel, the fuller one
            listed = Counter()
            for m in re.finditer(r"<programme\b[^>]*>", xml):
                c, st = re.search(r'channel="([^"]+)"', m.group(0)), re.search(r'start="([^"]+)"', m.group(0))
                try:
                    if c and st and first <= when(st.group(1)) <= last:
                        listed[unescape(c.group(1))] += 1
                except ValueError:
                    pass
            found = sorted((m for m in found if listed[unescape(m.group(1))]), key=lambda m: -listed[unescape(m.group(1))])
        for m in found:
            shown = re.search(r"<display-name[^>]*>([^<]*)", m.group(2))
            if not shown:
                continue
            raw = unescape(shown.group(1)).strip()
            if src.get("strip"):
                raw = re.sub(src["strip"], "", raw)
            if not want.match(raw) or m.group(1) in ids:
                continue
            name, base = world.final_name(raw, src)
            if name in seen:
                continue
            seen.add(name)
            ids[m.group(1)] = name
            cid = m.group(1) if m.group(1) not in taken else f"{m.group(1)}.{src['cc']}2"
            taken.add(cid)
            out_id[m.group(1)] = cid
            chans.append(f'  <channel id="{escape(unescape(cid), {chr(34): "&quot;"})}"><display-name>{escape(name)}</display-name></channel>')
            COUNTRY[unescape(cid)] = src["cc"]
            logo = world.logo_for(name, src, index) or world.logo_for(base, src, index)
            theirs = re.search(r'<icon src="(https://[^"]+)"', m.group(2))
            theirs = urllib.parse.quote(unescape(theirs.group(1)), safe=":/?&=%+,;~@!$()*'#") if theirs and not BAD_ICONS.search(theirs.group(1)) else None
            logo = world.linked_logo(name) or logo or theirs or second_logo(src.get("icons"), raw, name) or world.brand_logo(name, index)
            if logo:
                CHANNEL_LOGOS[cid] = logo
            if world.is_general(name, src):
                NO_FALLBACK_ART.add(cid)
                general.add(m.group(1))
        got = []
        for m in re.finditer(r"<programme\b[^>]*>.*?</programme>", xml, re.S):
            head = m.group(0)[:m.group(0).index(">")]
            c = re.search(r'channel="([^"]+)"', head)
            key = c and (c.group(1) if c.group(1) in ids else unescape(c.group(1)) if unescape(c.group(1)) in ids else None)
            if not key:
                continue
            st = re.search(r'start="([^"]+)"', head)
            try:
                if not st or not first <= when(st.group(1)) <= last:
                    continue
            except ValueError:
                continue
            p = m.group(0)
            if out_id[key] != key:
                p = p.replace(f'channel="{c.group(1)}"', f'channel="{escape(unescape(out_id[key]), {chr(34): "&quot;"})}"', 1)
            if src.get("spanish"):
                p = world.clean_spanish(p)
            p = re.sub(r"\s*<icon [^>]*/>", "", p)
            p = world_game(title_game(p), when(st.group(1)))
            if src.get("trim"):
                p = re.sub(r"(<desc[^>]*>)([^<]{160})[^<]*", lambda d: d.group(1) + d.group(2).rsplit(" ", 1)[0] + "…", p)
                p = re.sub(r"\s*<(credits|rating|video|audio|episode-num|previously-shown|star-rating|length|country|date|url|premiere|new)\b[^>]*(/>|>.*?</\1>)", "", p, flags=re.S)
            if key in general:
                p = re.sub(r"\s*<(desc|category)\b[^>]*(/>|>.*?</\1>)", "", p, flags=re.S)
            got.append("  " + re.sub(r">\s+<", "><", p))
        print(f"  {src['tag']}: {len(ids)} channels, {len(got)} programmes")
        progs += add_art(tidy(got))
    return chans, progs


FILL_IDS = set()   # channels that only have the slim listings
FILL_HOURS = 24    # how far ahead those go; the guide is rebuilt several times a day


def build_fill():
    """The rest of the playlist (fill.json: films, news, local stations ...) from the same country guides, with
    slim listings: times, title and episode only. Sport keeps its headers."""
    import world
    with open("fill.json", encoding="utf-8") as f:
        plan = json.load(f)
    now = datetime.now(timezone.utc)
    first, last = now - timedelta(hours=3), now + timedelta(hours=FILL_HOURS)
    quote = lambda t: escape(t, {chr(34): "&quot;"})
    stamp = lambda t: t.astimezone(timezone.utc).strftime("%Y%m%d%H%M%S +0000")
    head = re.compile(r"<programme\b([^>]*)>")
    chans, progs, used, failed = [], [], {i.lower() for i in TAKEN_IDS}, []
    for source, rows in plan.items():
        kind, code = source.split(":")
        try:
            xml = gzip.decompress(get((world.ES01 if kind == "ES" else world.IEPG).format(code))).decode("utf-8", "replace")
        except Exception as e:
            failed.append(f"{source} ({e})")
            continue
        by_id, sport, plain = {}, [], []
        for m in head.finditer(xml):
            a = m.group(1)
            c, st, sp = (re.search(k + r'="([^"]+)"', a) for k in ("channel", "start", "stop"))
            if not (c and st and sp):
                continue
            row = rows.get(c.group(1))
            if not row:
                continue
            try:
                t0, t1 = when(st.group(1)), when(sp.group(1))
            except ValueError:
                continue
            if t1 < first or t0 > last:
                continue
            body = xml[m.end():xml.index("</programme>", m.end())]
            title, sub = re.search(r"<title[^>]*>([^<]+)", body), re.search(r"<sub-title[^>]*>([^<]+)", body)
            if not title:
                continue
            by_id[c.group(1)] = row
            p = (f'  <programme start="{stamp(t0)}" stop="{stamp(t1)}" channel="{quote(row["id"])}"><title>{title.group(1).strip()}</title>'
                 + (f"<sub-title>{sub.group(1).strip()[:120]}</sub-title>" if sub else "") + "</programme>")
            if row.get("sport") or headers.SEPARATOR.search(title.group(1) + " " + (sub.group(1) if sub else "")):
                if row.get("sport"):
                    sport.append(world_game(title_game(p), t0))
                else:  # on a film or news channel only a real fixture counts as sport
                    fitted = world_game(p, t0)
                    (sport if fitted != p else plain).append(fitted)
            else:
                plain.append(p)
        for cid, row in by_id.items():
            if row["id"].lower() in used:
                continue
            used.add(row["id"].lower())
            FILL_IDS.add(row["id"])
            CHANNEL_LOGOS[quote(row["id"])] = row["logo"]
            chans.append(f'  <channel id="{quote(row["id"])}">' + "".join(f"<display-name>{escape(n)}</display-name>" for n in row["names"]) + "</channel>")
        progs += plain + add_art(tidy(sport))
    print(f"  fill: {len(plan)} sources" + (f", failed: {'; '.join(failed)}" if failed else ""))
    return chans, progs


def build_au_fta():
    """Australian free-to-air channels for the five big cities."""
    wanted = re.compile(r"^mjh-(seven|7two|7mate|7flix|channel-9|gem|go|life|rush|abc|10|10bold|10peach|10shake|sbs|c31|7bravo-fast|racing-fast|al-jazeera|bbc-news|redbull-tv)(-|$)")
    skip = re.compile(r"^mjh-(10-|abc-90|sbs-(sb0|sbs-|france|euro|sysdata))")
    limit = datetime.now(timezone.utc) + timedelta(days=FTA_DAYS)
    seen, per_city = {}, []
    for city in FTA_CITIES:
        try:
            xml = gzip.decompress(get(f"{FTA_BASE}/{city}/epg.xml.gz")).decode("utf-8")
        except Exception as e:
            print(f"skip {city}: {e}", file=sys.stderr)
            continue
        per_city.append((city, xml))
        for cid in re.findall(r'<channel id="([^"]+)"', xml):
            seen.setdefault(cid, set()).add(city)
    chans, progs, done = [], [], set()
    for city, xml in per_city:
        ids = set()
        for m in re.finditer(r'<channel id="([^"]+)">\s*<display-name[^>]*>([^<]*)</display-name>', xml):
            cid, name = m.groups()
            if cid in done or not wanted.match(cid) or skip.match(cid):
                continue
            if len(seen[cid]) < len(per_city):
                name = f"{name} {city}"
            ids.add(cid)
            chans.append(f'  <channel id="{cid}"><display-name>{name}</display-name></channel>')
        for m in re.finditer(r"<programme [^>]*>.*?</programme>", xml, re.S):
            head = m.group(0)[:m.group(0).index(">")]
            c = re.search(r'channel="([^"]+)"', head)
            st = re.search(r'start="([^"]+)"', head)
            if c and c.group(1) in ids and st and when(st.group(1)) <= limit:
                progs.append("  " + m.group(0))
        done |= ids
    return chans, progs


LOGO_BASE = "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/"
CHANNEL_LOGOS = {  # channel id -> logo, so a channel shows its logo as soon as the guide is added
    "mjh-redbull-tv": "international/red-bull-tv-int.png", "mjh-al-jazeera": "united-kingdom/aljazeera-uk.png",
    "mjh-bbc-news": "united-kingdom/bbc-news-hz-uk.png", "mjh-bbc-news-fast": "united-kingdom/bbc-news-hz-uk.png",
    "FSN": "australia/fox-sports-news-au.png", "FS1": "australia/fox-sports-cricket-501-au.png",
    "SP2": "australia/fox-sports-league-502-au.png", "FS3": "australia/fox-sports-503-au.png",
    "FAF": "australia/fox-sports-footy-504-au.png", "FSP": "australia/fox-sports-505-au.png",
    "SPS": "australia/fox-sports-506-au.png", "FSS": "australia/fox-sports-507-au.png",
    "ESP": "australia/espn-au.png", "ES2": "australia/espn-2-au.png", "RTV": "australia/racing-com-au.png",
    "skysportspremiereleague.uk": "united-kingdom/sky-sports-premier-league-uk.png",
    "skysportsfootball.uk": "united-kingdom/sky-sports-football-uk.png",
    "skysportsmainevent.uk": "united-kingdom/sky-sports-main-event-uk.png",
    "skysportscricket.uk": "united-kingdom/sky-sports-cricket-uk.png",
    "skysportsgolf.uk": "united-kingdom/sky-sports-golf-uk.png",
    "skysportsf1.uk": "united-kingdom/sky-sports-f1-uk.png",
    "skysportsracing.uk": "united-kingdom/sky-sports-racing-uk.png",
    "skysportsmix.uk": "united-kingdom/sky-sports-mix-uk.png",
    "skysportsnews.uk": "united-kingdom/sky-sports-news-uk.png",
    "skysportsaction.uk": "united-kingdom/sky-sports-action-uk.png",
    "skysportstennis.uk": "united-kingdom/sky-sports-tennis-uk.png",
    "SkySportsArena.uk": "united-kingdom/sky-sports-plus-icon-uk.png",
    "tntsports1.uk": "united-kingdom/tnt-sports-1-uk.png", "tntsports2.uk": "united-kingdom/tnt-sports-2-uk.png",
    "tntsports3.uk": "united-kingdom/tnt-sports-3-uk.png", "tntsports4.uk": "united-kingdom/tnt-sports-4-uk.png",
    "TNTSport1.uk": "united-kingdom/tnt-sports-5-uk.png", "TNTSport2.uk": "united-kingdom/tnt-sports-6-uk.png",
    "TNTSport3.uk": "united-kingdom/tnt-sports-7-uk.png", "TNTSport4.uk": "united-kingdom/tnt-sports-8-uk.png",
    "ESPN.us": "united-states/espn-us.png", "ESPNNews.us": "united-states/espnews-us.png",
    "foxsports1.us": "united-states/fox-sports-1-us.png", "foxsports2.us": "united-states/fox-sports-2-us.png",
    "NFLNetwork.us": "united-states/nfl-network-us.png", "GolfChannel.us": "united-states/nbc-golf-channel-us.png",
    "MLBNetwork.us": "united-states/mlb-network-us.png", "CBSSportsNetwork.us": "united-states/cbs-sports-network-us.png",
    "BigTenNetwork.us": "united-states/big-ten-network-us.png", "TNT.us": "united-states/tnt-us.png",
    "HBO.us": "united-states/hbo-us.png", "HBO2.us": "world-latin-america/hbo-2-lam.png",
    "USANetwork.us": "world-latin-america/usa-network-lam.png",
    "I209.12444.schedulesdirect.org": "united-states/espn-2-us.png",
    "I208.45654.schedulesdirect.org": "united-states/espn-u-us.png",
    "I611.89535.schedulesdirect.org": "united-states/sec-network-us.png",
    "I612.111871.schedulesdirect.org": "united-states/acc-network-us.png",
    "I216.32281.schedulesdirect.org": "united-states/nba-tv-us.png",
    "I215.58690.schedulesdirect.org": "united-states/nhl-network-us.png",
    "I217.33395.schedulesdirect.org": "united-states/tennis-channel-us.png",
    "I247.11867.schedulesdirect.org": "united-states/tbs-us.png",
    "I211.65025.schedulesdirect.org": "united-states/nfl-red-zone-us.png",
    "I392.76942.gracenote.com": "united-states/bein-sports-us.png",
    "I421.30189.schedulesdirect.org": "canada/fox-sports-racing-ca.png",
    "I353.14755.schedulesdirect.org": "united-states/bloomberg-television-us.png",
    "I619.194412.schedulesdirect.org": "united-states/nbc-sports-us.png",
    "I424.32537.gracenote.com": "united-states/monumental-sports-network-us.png",
}


FTA_LOGOS = [  # free-to-air channel id pattern -> logo
    (r"^mjh-seven-", "seven-au"), (r"^mjh-7two-", "7two-au"), (r"^mjh-7mate-", "7mate-au"),
    (r"^mjh-7flix-", "7flix-au"), (r"^mjh-7bravo", "7bravo-au"), (r"^mjh-channel-9-", "nine-au"),
    (r"^mjh-gem-", "nine-gem-au"), (r"^mjh-go-", "nine-go-au"), (r"^mjh-life-", "nine-life-au"),
    (r"^mjh-rush-", "nine-rush-au"), (r"^mjh-abc-(vic|nsw|qld|wa|sa|tas|act|nt)$", "abc-au"),
    (r"^mjh-abc-kids", "abc-kids-au"), (r"^mjh-abc-tv-plus", "abc-family-au"), (r"^mjh-abc-me", "abc-entertains-au"),
    (r"^mjh-abc-news", "abc-news-au"), (r"^mjh-10bold-", "network-10-drama-au"), (r"^mjh-10peach-", "network-10-comedy-au"),
    (r"^mjh-10shake-", "nickelodeon-au"), (r"^mjh-10-", "network-10-au"), (r"^mjh-c31", "c31-au"),
    (r"^mjh-racing-fast", "racing-com-au"), (r"^mjh-sbs-sbst", "sbs-au"), (r"^mjh-sbs-2", "sbs-viceland-au"),
    (r"^mjh-sbs-3", "sbs-food-au"), (r"^mjh-sbs-5", "nitv-au"), (r"^mjh-sbs-4", "sbs-world-movies-au"),
]


def channel_logos(chans):
    """Put each channel's logo in its channel entry (in place of any logo the source had), and give
    each channel an upper-case copy of its name, since some apps match playlist names letter for letter."""
    import world
    out = []
    for c in chans:
        m = re.search(r'<channel id="([^"]+)"', c)
        cid = m.group(1) if m else ""
        shown = re.search(r"<display-name[^>]*>([^<]*)", c)
        path = CHANNEL_LOGOS.get(cid) or world.linked_logo(unescape(shown.group(1)) if shown else "")
        if not path:
            path = next((f"australia/{f}.png" for pat, f in FTA_LOGOS if re.search(pat, cid)), None)
        if path:
            c = re.sub(r'\s*<icon [^>]*/>', "", c)
            address = path if path.startswith("https://") else LOGO_BASE + path
            c = c.replace("</channel>", f'<icon src="{escape(address, {chr(34): "&quot;"})}"/></channel>', 1)
        names = re.findall(r"<display-name[^>]*>([^<]*)</display-name>", c)
        extra = [n.upper() for n in names[:1] if n.upper() not in names]
        if extra and unescape(cid) not in FILL_IDS:
            first = re.search(r"<display-name[^>]*>[^<]*</display-name>", c).group(0)
            c = c.replace(first, first + "".join(f"<display-name>{n}</display-name>" for n in extra), 1)
        out.append(c)
    bare = [re.search(r"<display-name[^>]*>([^<]*)", c).group(1) for c in out if "<icon" not in c]
    print(f"logos: {len(out) - len(bare)} of {len(out)} channels" + (f", missing: {', '.join(bare)}" if bare else ""))
    return out


UNUSED = re.compile(r"\s*<(credits|rating|video|audio|episode-num|previously-shown|star-rating|length|country|date|url|premiere|new|language|orig-language|keyword)\b[^>]*(/>|>.*?</\1>)", re.S)
OUTSIDE = set()  # guide channels that the playlist does not have


def slim(progs):
    limit = (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y%m%d%H%M%S")
    out = []
    for p in progs:
        p = re.sub(r">\s+<", "><", UNUSED.sub("", p)).strip()
        if OUTSIDE:
            head = p[:p.index(">")]
            if unescape(re.search(r'channel="([^"]+)"', head).group(1)) in OUTSIDE:
                if re.search(r'start="(\d{14})', head).group(1) > limit:
                    continue
                p = re.sub(r"<(desc|category)\b[^>]*(/>|>.*?</\1>)", "", p, flags=re.S)
        out.append(p)
    return out


def playlist_match(chans, progs):
    """Fit the guide to the owner's playlist (playlist.json, made by match_playlist.py): each channel also
    carries the names the playlist uses for it, and answers to the channel ids the playlist asks for."""
    try:
        with open("playlist.json", encoding="utf-8") as f:
            wanted = json.load(f)
    except Exception as e:
        print(f"playlist: {e}", file=sys.stderr)
        return chans, progs
    quote = lambda t: escape(t, {chr(34): "&quot;"})
    entries, names = {}, Counter()
    for i, c in enumerate(chans):
        cid = unescape(re.search(r'<channel\b[^>]*?\bid="([^"]+)"', c).group(1))
        name = unescape(re.search(r"<display-name[^>]*>([^<]*)", c).group(1))
        entries[cid] = (i, name)
        names[name] += 1
    by_name = {name: cid for cid, (_, name) in entries.items() if names[name] == 1}
    # the playlist's ids for TNT Sports 1-4 are the ones this guide's source gives to 5-8
    renamed = {f"TNTSport{n}.uk": f"tntsports{n + 4}.uk" for n in range(1, 5) if f"TNTSport{n}.uk" in entries}
    used = {cid.lower() for cid in entries} - {cid.lower() for cid in renamed}
    copies = {}  # channel id -> further ids that need a copy of its listings
    for w in wanted:
        cid = w["id"] if w["id"] in entries else by_name.get(w["name"])
        if not cid:
            continue
        i, _ = entries[cid]
        have = set(re.findall(r"<display-name[^>]*>([^<]*)", chans[i]))
        extra = "".join(f"<display-name>{escape(n)}</display-name>" for n in w["names"] if escape(n) not in have)
        chans[i] = re.sub(r"((?:\s*<display-name[^>]*>[^<]*</display-name>)+)", lambda m: m.group(1) + extra, chans[i], count=1)
        ids = [x for x in w["ids"] if x.lower() not in used]
        if w.get("own") and ids and cid not in renamed:  # a channel that nobody has mapped by hand yet takes the playlist's id
            renamed[cid] = ids.pop(0)
            used.add(renamed[cid].lower())
        used.update(x.lower() for x in ids)
        if ids:
            copies[cid] = ids
    try:
        with open("known_ids.json", encoding="utf-8") as f:
            known = set(json.load(f))
        matched = {w["id"] if w["id"] in entries else by_name.get(w["name"]) for w in wanted}
        OUTSIDE.update(cid for cid in entries if cid not in known and cid not in matched and cid not in FILL_IDS)
    except Exception as e:
        print(f"playlist: {e}", file=sys.stderr)
    out_c, out_p = [], []
    for c in chans:
        cid = unescape(re.search(r'<channel\b[^>]*?\bid="([^"]+)"', c).group(1))
        for new in [renamed.get(cid, cid)] + copies.get(cid, []):
            out_c.append(re.sub(r'(<channel\b[^>]*?\bid=")[^"]+"', lambda m: m.group(1) + quote(new) + '"', c, count=1))
    extra = 0
    for p in progs:
        m = re.search(r'channel="([^"]+)"', p[:p.index(">")])
        cid = unescape(m.group(1))
        out_p.append(p if cid not in renamed else p.replace(m.group(0), f'channel="{quote(renamed[cid])}"', 1))
        if cid in copies:
            lean = re.sub(r"\s*<(desc|category)\b[^>]*(/>|>.*?</\1>)", "", p, flags=re.S)
            for new in copies[cid]:
                out_p.append(lean.replace(m.group(0), f'channel="{quote(new)}"', 1))
                extra += 1
    print(f"playlist: {sum(len(w['names']) for w in wanted)} names on {len(wanted)} channels, "
          f"{len(renamed)} ids changed, {sum(map(len, copies.values()))} ids added ({extra} programmes)")
    return out_c, out_p


WIDGET_FIXTURE = re.compile(r"\s(v|vs\.?|at|@)\s", re.I)


def widget_label(title, sub):
    """A programme's name for the widget: the game when the listing names one, else the title, without
    'Live', dates, round numbers or a series name in front."""
    live = bool(re.match(r"live\b", title, re.I))
    name = re.sub(r"^live\b[:\s]*", "", title, flags=re.I).strip() or title
    label = sub if sub and WIDGET_FIXTURE.search(sub) and sub not in name else name
    label = re.sub(r"\s+\d{1,2}\.\d{2}(\.\d{2,4})?\b.*$", "", label)
    label = re.sub(r"\s+\d+\s*mins?\b.*$", "", label, flags=re.I)
    label = re.sub(r"^(19|20)\d\d\s+R\d+\s+", "", label)
    if len(label) > 26 and ": " in label and len(label.split(": ", 1)[1]) >= 8:
        label = label.split(": ", 1)[1]
    return label.strip() or name, 1 if live else 0


def now_next(chans, progs, hours=20):
    """A small file for the phone widget: each channel's name, logo and its programmes from now on."""
    now = datetime.now(timezone.utc)
    end = now + timedelta(hours=hours)
    shows = {}
    for p in progs:
        head = p[:p.index(">")]
        ch = re.search(r'channel="([^"]+)"', head)
        st, sp = re.search(r'start="([^"]+)"', head), re.search(r'stop="([^"]+)"', head)
        if not (ch and st and sp):
            continue
        a, b = when(st.group(1)), when(sp.group(1))
        if b <= now - timedelta(hours=1) or a >= end:
            continue
        tm = re.search(r"<title[^>]*>([^<]*)", p)
        sm = re.search(r"<sub-title[^>]*>([^<]*)", p)
        label, live = widget_label(unescape(tm.group(1) if tm else ""), unescape(sm.group(1) if sm else ""))
        shows.setdefault(ch.group(1), []).append([int(a.timestamp()), int(b.timestamp()), label, live])
    out = []
    for c in chans:
        cid = re.search(r'<channel id="([^"]+)"', c).group(1)
        if unescape(cid) in FILL_IDS:
            continue
        name = re.search(r"<display-name[^>]*>([^<]*)", c)
        logo = re.search(r'<icon src="([^"]+)"', c)
        out.append({"id": cid, "name": unescape(name.group(1)) if name else cid,
                    "logo": logo.group(1) if logo and "tv-logo/tv-logos" in logo.group(1) else "",
                    "shows": sorted(shows.get(cid, []))})
    with open("now.json", "w", encoding="utf-8") as f:
        json.dump({"at": int(now.timestamp()), "channels": out}, f, ensure_ascii=False, separators=(",", ":"))


def main():
    chans, progs, ok = [], [], 0
    load_match_photos()
    headers.load_shows()
    for name, fn in (("AU", build_au), ("AU free-to-air", build_au_fta), ("UK", build_uk), ("US", build_us), ("US extra", build_us_extra), ("World", build_world), ("Rest of the playlist", build_fill)):
        try:
            c, p = fn()
            print(f"{name}: {len(c)} channels, {len(p)} programmes")
            if p:
                ok += 1
            chans += c
            progs += p
            TAKEN_IDS.update(re.findall(r'<channel\b[^>]*?\bid="([^"]+)"', "".join(c)))
        except Exception as e:
            print(f"{name} failed: {e}", file=sys.stderr)
    if not ok:
        sys.exit("no guide data fetched; keeping the previous file")
    progs = fixture_headers(progs)
    chans = channel_logos(chans)
    with open("channels.json", "w", encoding="utf-8") as f:  # what the guide has, before it is fitted to the playlist
        rows = [(unescape(re.search(r'<channel\b[^>]*?\bid="([^"]+)"', c).group(1)), unescape(re.search(r"<display-name[^>]*>([^<]*)", c).group(1))) for c in chans]
        json.dump([[i, n, COUNTRY.get(i) or ("uk" if i.lower().endswith(".uk") else "us" if re.search(r"\.us$|schedulesdirect|gracenote", i) else "au")]
                   for i, n in rows if i not in FILL_IDS], f, ensure_ascii=False, indent=0)
    chans, progs = playlist_match(chans, progs)
    progs = slim(progs)
    out = ('<?xml version="1.0" encoding="UTF-8"?>\n<tv generator-info-name="sports-epg">\n'
           + "\n".join(chans) + "\n" + "\n".join(progs) + "\n</tv>\n")
    prune_match_art()
    find_more_match_photos()
    headers.find_shows()
    now_next(chans, progs)
    with open("epg.xml", "w", encoding="utf-8") as f:
        f.write(out)
    with gzip.open("epg.xml.gz", "wb") as f:
        f.write(out.encode("utf-8"))


if __name__ == "__main__":
    main()
