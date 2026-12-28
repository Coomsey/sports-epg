"""Fixture headers with both teams' logos (from ESPN's public scoreboards, the same feeds the
Matchday app uses) and headers for recurring studio shows (TVmaze artwork, else a drawn title card)."""
import io, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from html import unescape

ESPN = "https://site.api.espn.com/apis/site/v2/sports"
# (pattern on the programme's title and sub-title, ESPN sport, ESPN league codes to try). First match wins.
LEAGUES = [
    (r"\bwnba\b", "basketball", ["wnba"]),
    (r"\bnba\b|basketball.*\b(lakers|celtics|knicks|warriors|bulls|heat|nets|spurs|nuggets|suns|76ers|bucks|cavaliers|mavericks|thunder|timberwolves|clippers|grizzlies|pistons|wizards|trail blazers|kings|hawks|hornets|magic|pacers|raptors|jazz|rockets|pelicans)\b", "basketball", ["nba"]),
    (r"\bnbl\b", "basketball", ["nbl"]),
    (r"college basketball|\bncaab\b", "basketball", ["mens-college-basketball"]),
    (r"college football|\bncaaf\b|bowl game", "football", ["college-football"]),
    (r"\bnfl\b|redzone|super bowl", "football", ["nfl"]),
    (r"\bmlb\b|baseball", "baseball", ["mlb"]),
    (r"\bnhl\b|ice hockey|\bhockey\b", "hockey", ["nhl"]),
    (r"\baflw\b", "australian-football", ["aflw"]),
    (r"\bvfl\b", "australian-football", ["vfl"]),
    (r"\bafl\b|aussie rules|\bfooty\b", "australian-football", ["afl"]),
    (r"\bnrl\b|rugby league|state of origin", "rugby-league", ["3"]),
    (r"women'?s super league|\bwsl\b", "soccer", ["eng.w.1"]),
    (r"women'?s champions league", "soccer", ["uefa.wchampions"]),
    (r"afc champions", "soccer", ["afc.champions"]),
    (r"champions league", "soccer", ["uefa.champions"]),
    (r"conference league", "soccer", ["uefa.europa.conf"]),
    (r"europa", "soccer", ["uefa.europa"]),
    (r"fa cup", "soccer", ["eng.fa"]),
    (r"carabao|efl cup|league cup", "soccer", ["eng.league_cup"]),
    (r"premier league|super sunday|\bsnf\b|\bmnf\b|friday night football|\bpl\b", "soccer", ["eng.1"]),
    (r"\befl\b|championship|league one|league two", "soccer", ["eng.2", "eng.3", "eng.4"]),
    (r"spfl|scottish", "soccer", ["sco.1"]),
    (r"nations league", "soccer", ["uefa.nations"]),
    (r"copa del rey", "soccer", ["esp.copa_del_rey"]), (r"la ?liga 2", "soccer", ["esp.2"]),
    (r"coppa italia", "soccer", ["ita.coppa_italia"]), (r"serie b", "soccer", ["ita.2"]),
    (r"dfb.pokal", "soccer", ["ger.dfb_pokal"]), (r"2\. bundesliga", "soccer", ["ger.2"]),
    (r"coupe de france", "soccer", ["fra.coupe_de_france"]), (r"ligue 2", "soccer", ["fra.2"]),
    (r"la ?liga|laliga", "soccer", ["esp.1"]),
    (r"serie a", "soccer", ["ita.1"]),
    (r"bundesliga", "soccer", ["ger.1"]),
    (r"ligue 1", "soccer", ["fra.1"]),
    (r"a-league|\baleague\b", "soccer", ["aus.1"]),
    (r"\bmls\b", "soccer", ["usa.1"]),
    (r"saudi", "soccer", ["ksa.1"]),
    (r"eredivisie", "soccer", ["ned.1"]),
    (r"primeira|liga portugal", "soccer", ["por.1"]),
    (r"super lig", "soccer", ["tur.1"]),
    (r"football|soccer|\bfc\b", "soccer", ["eng.1", "uefa.champions", "eng.2", "esp.1", "ita.1", "ger.1", "fra.1", "aus.1"]),
]
ALIASES = {"la": "los angeles", "ny": "new york", "okc": "oklahoma city", "gs": "golden state",
           "man utd": "manchester united", "man united": "manchester united", "man city": "manchester city",
           "spurs": "tottenham hotspur", "wolves": "wolverhampton wanderers", "nottm forest": "nottingham forest",
           "psg": "paris saint germain", "sheff utd": "sheffield united", "sheff wed": "sheffield wednesday",
           "qpr": "queens park rangers", "west brom": "west bromwich albion", "hibs": "hibernian",
           "hearts": "heart of midlothian", "gws": "greater western sydney", "brisbane": "brisbane lions"}
NOISE = {"fc", "afc", "cf", "sc", "ac", "the", "and", "club", "de", "of"}
BOARDS = {}   # (sport, league) -> list of games
LOGOS = {}    # address -> RGBA image or None


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "sports-epg"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def norm(name):
    name = unicodedata.normalize("NFKD", unescape(name or "")).encode("ascii", "ignore").decode().lower()
    name = re.sub(r"[^a-z0-9 ]", " ", name.replace("&", " and "))
    name = " ".join(name.split())
    for short, full in ALIASES.items():
        name = re.sub(rf"^{short}\b", full, name)
    return frozenset(w for w in name.split() if w not in NOISE)


def board(sport, league):
    key = (sport, league)
    if key in BOARDS:
        return BOARDS[key]
    games, errors = [], []
    today = datetime.now(timezone.utc).date()
    days = [f"{today + timedelta(days=n):%Y%m%d}" for n in range(-2, 9)]

    def one_day(day):  # ESPN refuses date ranges, so ask day by day
        try:
            return get_json(f"{ESPN}/{sport}/{league}/scoreboard?dates={day}").get("events", [])
        except Exception as e:
            errors.append(str(e))
            return []

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as pool:
        events = [ev for day in pool.map(one_day, days) for ev in day]
    seen = set()
    for ev in events:
        if ev.get("id") in seen:
            continue
        seen.add(ev.get("id"))
        try:
            comp = (ev.get("competitions") or [{}])[0]
            sides = {}
            for c in comp.get("competitors", []):
                t = c.get("team") or {}
                names = {norm(t.get(k)) for k in ("displayName", "shortDisplayName", "name", "location", "abbreviation", "nickname")}
                names.discard(frozenset())
                own = {norm(t.get(k)) for k in ("displayName", "shortDisplayName", "name", "nickname")}
                own.discard(frozenset())
                sides[c.get("homeAway", "home" if "home" not in sides else "away")] = {
                    "names": names, "own": own, "short": t.get("shortDisplayName") or t.get("displayName") or "",
                    "full": t.get("displayName") or "", "logo": t.get("logo") or "",
                    "colour": t.get("color") or ""}
            if "home" in sides and "away" in sides:
                when = datetime.fromisoformat(ev["date"].replace("Z", "+00:00"))
                games.append((when, sides["home"], sides["away"]))
        except Exception as e:
            errors.append(str(e))
    print(f"espn {sport}/{league}: {len(games)} games" + (f", {len(errors)} errors ({errors[0]})" if errors else ""))
    BOARDS[key] = games
    return games


def matches(listing, side):
    words = norm(listing)
    # "New York" fits "New York Knicks"; "Knicks" in "NY Knicks" fits too, but a bare city never stands in for a club
    return bool(words) and (any(words <= n for n in side["names"]) or any(n <= words for n in side["own"]))


def find_game(text, home, away, start):
    """The ESPN game for a listing, with the sides the right way round, or None."""
    low = text.lower()
    for pattern, sport, leagues in LEAGUES:
        if not re.search(pattern, low):
            continue
        for league in leagues:
            for when, h, a in board(sport, league):
                if start and abs((when - start).total_seconds()) > 36 * 3600:
                    continue
                if matches(home, h) and matches(away, a):
                    return h, a
                if matches(home, a) and matches(away, h):
                    return a, h
        return None
    return None


def logo(address):
    if not address:
        return None
    if address in LOGOS:
        return LOGOS[address]
    from PIL import Image
    img = None
    for url in (address.replace("/500/", "/500-dark/"), address):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "sports-epg"})
            with urllib.request.urlopen(req, timeout=30) as r:
                img = Image.open(io.BytesIO(r.read())).convert("RGBA")
            break
        except Exception:
            continue
    LOGOS[address] = img
    return img


# ---- games in other languages ---------------------------------------------------------
# (ESPN sport, league code, the name the guide gives the competition)
SPOT_BOARDS = [
    ("soccer", "eng.1", "Premier League"), ("soccer", "eng.2", "EFL Championship"), ("soccer", "eng.3", "EFL League One"),
    ("soccer", "eng.4", "EFL League Two"), ("soccer", "eng.fa", "FA Cup"), ("soccer", "eng.league_cup", "Carabao Cup"),
    ("soccer", "sco.1", "Scottish Premiership"), ("soccer", "uefa.champions", "Champions League"),
    ("soccer", "uefa.europa", "Europa League"), ("soccer", "uefa.europa.conf", "Conference League"),
    ("soccer", "uefa.nations", "Nations League"), ("soccer", "esp.1", "LaLiga"), ("soccer", "esp.2", "LaLiga 2"),
    ("soccer", "esp.copa_del_rey", "Copa del Rey"), ("soccer", "ita.1", "Serie A"), ("soccer", "ita.2", "Serie B"),
    ("soccer", "ita.coppa_italia", "Coppa Italia"), ("soccer", "ger.1", "Bundesliga"), ("soccer", "ger.2", "2. Bundesliga"),
    ("soccer", "ger.dfb_pokal", "DFB-Pokal"), ("soccer", "fra.1", "Ligue 1"), ("soccer", "fra.2", "Ligue 2"),
    ("soccer", "fra.coupe_de_france", "Coupe de France"), ("soccer", "ned.1", "Eredivisie"), ("soccer", "por.1", "Primeira Liga"),
    ("soccer", "tur.1", "Super Lig"), ("soccer", "ksa.1", "Saudi Pro League"), ("soccer", "aus.1", "A-League"),
    ("soccer", "afc.champions", "AFC Champions League"),
    ("basketball", "nba", "NBA"), ("football", "nfl", "NFL"), ("hockey", "nhl", "NHL"), ("baseball", "mlb", "MLB"),
]
OTHER_SPORT = re.compile(
    r"basket|kosark|koszyk|kosarlabda|krepsin|mpasket|баскет|μπασκετ|籃球|농구|euroleag|eurolig|evrolig|euroliig|euroliga|aba lig"
    r"|handbal|handball|handbol|hand-?ball|rukomet|haz[ae]na|pilka reczna|kezilabda|гандбол|futsal|футзал|voll?ey|volei|odbojk|siatk|волейб"
    r"|hockey|hokej|hokey|хокке|хокей|jaakiekko|jegkorong|rugby|рагб|regbi|waterpolo|water polo|e-?sport|efootball|ea sports fc \d")
WOMEN = re.compile(r"\bwomen|femin|femen|feminin|\bfrauen|\bdamen|\bdamer|\bdames\b|\bkvinn|\bkvind|\bzen[eya]?\b|\bzien\b|\bkobiet|\bnaiset|\bnoi\b|жен|жін|γυναικ|\(z\)|\(k\)|\(w\)|\bwsl\b|\bnwsl\b", re.I)
SEPARATOR = re.compile(r"\s+(?:-|–|—|x|vs?\.?|/|gegen|contre)\s+", re.I)
EXTRA_NAMES = {"munchen": "munich", "monachium": "munich", "munique": "munich", "utd": "united", "marsylia": "marseille",
               "lipsk": "leipzig", "londyn": "", "olympique lyon": "lyon", "wolverhampton": "wolverhampton wanderers",
               "inter milan": "internazionale", "sporting cp": "sporting", "liverpul": "liverpool", "mediolan": "milan",
               "man": "manchester", "b": "bayern", "neapol": "napoli", "rzym": "roma", "turin": "torino"}
CYRILLIC = {"а": "a", "б": "b", "в": "v", "г": "g", "ґ": "g", "д": "d", "е": "e", "є": "e", "ё": "e", "ж": "j", "з": "z", "и": "i",
            "і": "i", "ї": "i", "й": "i", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
            "у": "u", "ү": "u", "ў": "u", "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ы": "i", "э": "e",
            "ю": "yu", "я": "ya", "ь": "", "ъ": "", "'": "", "ʼ": "",
            "α": "a", "β": "v", "γ": "g", "δ": "d", "ε": "e", "ζ": "z", "η": "i", "θ": "th", "ι": "i", "κ": "k", "λ": "l", "μ": "m",
            "ν": "n", "ξ": "x", "ο": "o", "π": "p", "ρ": "r", "σ": "s", "ς": "s", "τ": "t", "υ": "i", "φ": "f", "χ": "h", "ψ": "ps", "ω": "o"}
GAMES = []


def plain(text):
    """Lower case without accents; Cyrillic and Greek stay in their letters."""
    text = unicodedata.normalize("NFKD", unescape(text or "").lower())
    return "".join(c for c in text if not unicodedata.combining(c)).replace("ł", "l").replace("ø", "o").replace("đ", "d").replace("ı", "i")


def spell(name):
    """A club name from another language in the letters and words that English listings use."""
    name = plain(name)
    if re.search(r"[α-ωа-яґєіїў]", name):
        name = "".join(CYRILLIC.get(c, c) for c in name).replace("mp", "b") if re.search(r"[α-ω]", name) else "".join(CYRILLIC.get(c, c) for c in name)
    name = " ".join(re.sub(r"[^a-z0-9& ]", " ", name).split())
    return " ".join(EXTRA_NAMES.get(w, w) for w in EXTRA_NAMES.get(name, name).split())


def load_games():
    if not GAMES:
        for sport, league, comp in SPOT_BOARDS:
            GAMES.extend((when, comp, sport, h, a) for when, h, a in board(sport, league))
        GAMES.sort(key=lambda g: g[0])
    return GAMES


def alike(listing, side):
    """For names spelled out from another alphabet: does it sound like this club?"""
    from difflib import SequenceMatcher
    mine = "".join(listing.split())
    return len(mine) > 3 and any(SequenceMatcher(None, mine, "".join(sorted_name)).ratio() >= 0.74
                                 for sorted_name in (plain(side["short"]).replace(" ", ""), plain(side["full"]).replace(" ", "")))


def sides(text):
    """Every 'A - B' in a listing, with the round, date or competition around it cut away."""
    text = re.sub(r"[\"“”„«»]", "", unescape(text or ""))
    found = []
    for m in SEPARATOR.finditer(text):
        for cut in (r"[:;,|·()\[\]]|\.\s", r"[:;|·()\[\]]"):
            left = [s for s in re.split(cut, text[:m.start()]) if s.strip()]
            right = [s for s in re.split(cut, text[m.end():]) if s.strip()]
            if not left or not right:
                continue
            a = SEPARATOR.split(left[-1])[-1].strip()
            b = re.sub(r"\s+\d[\d/.\-']*.*$", "", SEPARATOR.split(right[0])[0]).strip()
            if a and b and len(a) <= 45 and len(b) <= 45 and (a, b) not in found:
                found.append((a, b))
    return found


def side_name(side):
    """The short name, unless it ends in a lone letter ("Melbourne V")."""
    short = side["short"] or side["full"]
    return side["full"] if re.search(r"\s[A-Z]$", short) else short


def spot(title, sub, desc, start, stop):
    """The fixture that a listing in any language is about: (competition, home, away, sport, live) or None."""
    from bisect import bisect_left
    pairs = sides(sub) + sides(title)
    if not pairs:
        return None
    words = plain(f"{title} {sub} {desc}")
    if WOMEN.search(words):
        return None
    other = bool(OTHER_SPORT.search(words))
    games = load_games()
    times = [g[0] for g in games]
    span = timedelta(hours=36)
    near = games[bisect_left(times, start - span):bisect_left(times, start + timedelta(hours=6))]
    for close in (False, True):  # first the names as written, then by sound for other alphabets
        for a, b in pairs:
            foreign = bool(re.search(r"[α-ωа-яґєіїў]", plain(a + b)))
            if close and not foreign:
                continue
            a2, b2 = spell(a), spell(b)
            if len(a2) < 3 or len(b2) < 3:
                continue
            test = alike if close else matches
            for when, comp, sport, h, away in near:
                if sport == "soccer" and other:
                    continue
                if (test(a2, h) and test(b2, away)) or (test(a2, away) and test(b2, h)):
                    live = start <= when + timedelta(minutes=20) and stop >= when + timedelta(minutes=70)
                    return comp, side_name(h), side_name(away), sport, live
    return None


# ---- recurring shows ------------------------------------------------------------------
SHOW_CACHE_FILE = "show_pictures.json"
SHOW_CACHE = {}   # normalised title -> picture address, or "" when TVmaze has none
SHOW_WANTED = {}
SHOW_LOOKUPS = 15
SHOW_NETWORKS = re.compile(r"sky|tnt|bt sport|eurosport|premier sports|itv|bbc|channel 4|espn|fox|nbc|cbs|tbs|nfl|nba|mlb|dazn", re.I)


def show_key(title):
    t = re.sub(r"^live\b[:\s]*", "", unescape(title or ""), flags=re.I)
    t = re.sub(r"\s*[-:(].*$", "", t) if len(t) > 40 else t
    return " ".join(sorted(norm(t))) or ""


def load_shows():
    try:
        with open(SHOW_CACHE_FILE, encoding="utf-8") as f:
            SHOW_CACHE.update(json.load(f))
    except Exception:
        pass


def show_picture(title):
    key = show_key(title)
    if not key:
        return None
    if key in SHOW_CACHE:
        return SHOW_CACHE[key] or None
    SHOW_WANTED[key] = unescape(title)
    return None


def find_shows():
    done = 0
    for key, title in list(SHOW_WANTED.items())[:SHOW_LOOKUPS]:
        name = re.sub(r"^live\b[:\s]*", "", title, flags=re.I).strip()
        pic = ""
        try:
            results = get_json("https://api.tvmaze.com/search/shows?q=" + urllib.parse.quote(name))
        except Exception as e:
            print(f"show pictures: {name}: {e}", file=sys.stderr)
            break
        for r in results:
            s = r.get("show") or {}
            net = ((s.get("network") or {}).get("name") or "") + " " + ((s.get("webChannel") or {}).get("name") or "")
            same = " ".join(sorted(norm(s.get("name")))) == key
            sporty = "Sports" in (s.get("genres") or []) or s.get("type") == "Sports" or bool(SHOW_NETWORKS.search(net))
            img = (s.get("image") or {}).get("original")
            if same and sporty and img:
                pic = img
                break
        SHOW_CACHE[key] = pic
        done += 1
        print(f"show pictures: {name}: {'found' if pic else 'none'}")
        time.sleep(0.6)
    print(f"show pictures: {done} looked up, {max(0, len(SHOW_WANTED) - SHOW_LOOKUPS)} still to look up")
    with open(SHOW_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(SHOW_CACHE, f, indent=1, sort_keys=True)
