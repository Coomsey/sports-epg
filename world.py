"""Sports channels from other countries: the networks that hold the rights to the sports in Matchday
(per TheSportsDB's TV rights lists), from free guide sources that publish current listings."""
import html, os, re

MJH = "https://raw.githubusercontent.com/matthuisman/i.mjh.nz/master"
FARLEY = "https://raw.githubusercontent.com/farleyflex/epg-guide/main/epg.xml.gz"
EPGTALK = "https://raw.githubusercontent.com/acidjesuz/EPGTalk/master/guide.xml.gz"
DAYS = 4

# names: which channels to take (matched on the source's channel name); rename: source name -> name here;
# logo: where to look in the logo catalogue; general: channels that are not all sport (no sport card fallback)
SOURCES = [
    {"tag": "New Zealand", "url": MJH + "/SkyGo/epg.xml.gz", "dir": "new-zealand", "cc": "nz",
     "names": r"^(Sky Open|Sky Sport Select|Sky Sport [1-9]|Sky Sport Premier League|ESPN2?)$",
     "rename": {"ESPN": "ESPN NZ", "ESPN2": "ESPN2 NZ"},
     "logos": {"Sky Sport Premier League": "new-zealand/sky-sport-nz.png", "Sky Open": "new-zealand/sky-sport-now-nz.png",
               "ESPN NZ": "australia/espn-au.png", "ESPN2 NZ": "australia/espn-2-au.png"},
     "general": {"Sky Open"}},
    {"tag": "South Africa", "url": MJH + "/DStv/za.xml.gz", "dir": "south-africa", "cc": "za",
     "names": r"^(SS .+|ESPN( 2)?)$",
     "rename": {"ESPN": "ESPN Africa", "ESPN 2": "ESPN 2 Africa"}, "prefix": ("SS ", "SuperSport "),
     "logos": {"SuperSport La Liga": "south-africa/supersport-laliga-za.png",
               "SuperSport Maximo": "south-africa/supersport-maximo1-za.png",
               "ESPN Africa": "united-states/espn-us.png", "ESPN 2 Africa": "united-states/espn-2-us.png"},
     "fallback": "south-africa/supersport-za.png"},
    {"tag": "Spain", "url": "https://raw.githubusercontent.com/davidmuma/EPG_dobleM/master/guiatv.xml.gz",
     "dir": "spain", "cc": "es", "spanish": True,
     "names": r"^(M\+ LaLiga( [2-4])?|DAZN LaLiga( [2-3])?|LaLiga TV Hypermotion( 2)?|M\+ Liga de Campeones( [2-6])?"
              r"|DAZN [1-4]|DAZN F1|DAZN Baloncesto|Eurosport [12]|Teledeporte|M\+ Deportes( [2-4])?|M\+ Vamos|M\+ Golf|La 1)$",
     "rename": {"Eurosport 1": "Eurosport 1 ES", "Eurosport 2": "Eurosport 2 ES"},
     "logos": {"M+ LaLiga": "spain/laliga-tv-por-movistar-plus-es.png", "M+ LaLiga 2": "spain/laliga-tv-2-por-movistar-plus-es.png",
               "M+ LaLiga 3": "spain/laliga-tv-3-por-movistar-plus-es.png", "M+ LaLiga 4": "spain/laliga-tv-4-por-movistar-plus-es.png",
               "M+ Liga de Campeones": "spain/liga-de-campeones-por-movistar-plus-es.png",
               "M+ Liga de Campeones 2": "spain/liga-de-campeones-2-uhd-por-movistar-plus-es.png",
               "M+ Deportes": "spain/deportes-por-movistar-plus-es.png", "M+ Vamos": "spain/vamos-por-movistar-plus-es.png",
               "M+ Golf": "spain/golf-por-movistar-plus-es.png", "La 1": "spain/tve-1-es.png",
               "Eurosport 1 ES": "spain/eurosport-1-es.png", "Eurosport 2 ES": "spain/eurosport-2-es.png",
               "LaLiga TV Hypermotion": "spain/laliga-tv-hypermotion-es.png"},
     "patterns": [(r"^M\+ Liga de Campeones (\d+)$", "spain/liga-de-campeones-{}-por-movistar-plus-es.png"),
                  (r"^M\+ Deportes (\d)$", "spain/deportes-{}-por-movistar-plus-es.png")],
     "general": {"La 1"}},
    {"tag": "UK more", "url": FARLEY, "dir": "united-kingdom", "cc": "uk",
     "names": r"^(Premier Sports [12]|BBC One|BBC Two|Channel 4|Channel 5)$",
     "general": {"BBC One", "BBC Two", "Channel 4", "Channel 5"}},
    {"tag": "UK more 2", "url": EPGTALK, "dir": "united-kingdom", "cc": "uk",
     "names": r"^(UK - ITV1 HD|UK - ITV4 HD|UK - BBC Three HD|Racing TV)$",
     "rename": {"UK - ITV1 HD": "ITV1", "UK - ITV4 HD": "ITV4", "UK - BBC Three HD": "BBC Three"},
     "logos": {"ITV1": "united-kingdom/itv-1-uk.png", "ITV4": "united-kingdom/itv-4-uk.png"},
     "general": {"ITV1", "ITV4", "BBC Three"}},
    {"tag": "Canada", "url": FARLEY, "dir": "canada", "cc": "ca",
     "names": r"^(Sportsnet (360|One|Ontario|East|Pacific|West|World)|TSN [1-5])$"},
    {"tag": "US more", "url": EPGTALK, "dir": "united-states", "cc": "us",
     "names": r"^(CBS|Univision|UniMAS|TUDN|NBC Universo|Fox Sports Deportes|ESPN Deportes|Fox Soccer Plus|Willow Xtra"
              r"|US - Telemundo Chicago|MSG Network|Yes Network|SNY SportsNet New York|Marquee Sports Network"
              r"|Altitude Sports|Spectrum SportsNet( LA)?|Space City Home Network|Sportsnet Pittsburgh"
              r"|Fanduel Sports Network (South|Southeast|Sun|Florida|Ohio|Detroit|North|Wisconsin|Midwest|Oklahoma|Southwest|West|SoCal))$",
     "rename": {"US - Telemundo Chicago": "Telemundo", "SNY SportsNet New York": "SNY", "Yes Network": "YES Network"},
     "logos": {"CBS": "united-states/cbs-logo-white-us.png", "MSG Network": "united-states/msg-us.png",
               "Fox Sports Deportes": "united-states/fox-deportes-us.png"},
     "patterns": [(r"^Fanduel Sports Network (.+)$", "united-states/bally-sports-{}-us.png")],
     "general": {"CBS", "Univision", "UniMAS", "Telemundo"}},
]


def slug(name):
    name = name.lower().replace("+", " plus ").replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-")


def load_logo_index():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo_index.txt")
    try:
        with open(path, encoding="utf-8") as f:
            return {line.strip() for line in f if line.strip()}
    except OSError:
        return set()


def logo_for(name, src, index):
    """The logo file for a channel: a set one, a pattern, or the catalogue entry with the same name."""
    choice = src.get("logos", {}).get(name)
    if not choice:
        for pattern, template in src.get("patterns", []):
            m = re.match(pattern, name)
            if m:
                choice = template.format(slug(m.group(1)))
                break
    if not choice:
        choice = f"{src['dir']}/{slug(name)}-{src['cc']}.png"
    if choice in index:
        return choice
    return src.get("fallback") if src.get("fallback") in index else None


COLOR = re.compile(r"\[/?COLOR[^\]]*\]")
SPANISH_GAME = re.compile(r"^(.*?)\s*·\s*(?:[^:·]{2,40}:\s*)?(.{2,40}?) - (.{2,40})$")


def clean_spanish(prog):
    """The Spanish source gives every text twice (plain, and coloured for one player app): keep the plain
    one, and turn 'LALIGA · Jornada 19: Home - Away' into the competition plus 'Home v Away'."""
    prog = re.sub(r'\s*<(title|sub-title|desc) lang="es">.*?</\1>', "", prog, flags=re.S)
    prog = COLOR.sub("", prog)
    t = re.search(r"<title[^>]*>([^<]*)</title>", prog)
    if t:
        m = SPANISH_GAME.match(html.unescape(t.group(1)).strip())
        if m:
            comp, home, away = (html.escape(x.strip(), quote=False) for x in m.groups())
            prog = prog.replace(t.group(0), f'<title lang="es">{comp}</title>', 1)
            game = f'<sub-title lang="es">{home} v {away}</sub-title>'
            if re.search(r"<sub-title[^>]*>.*?</sub-title>", prog, re.S):
                prog = re.sub(r"<sub-title[^>]*>.*?</sub-title>", lambda _: game, prog, count=1, flags=re.S)
            else:
                prog = prog.replace("</title>", "</title>" + game, 1)
    return prog
