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


ES01 = "https://epgshare01.online/epgshare01/epg_ripper_{}.xml.gz"
IEPG = "https://iptv-epg.org/files/epg-{}.xml.gz"
# A second batch, from two sites that publish per-country guides. Brand names shared between countries
# (Sky Sport, DAZN, ESPN, beIN, Eurosport, Canal+ ...) get the country's letters added so they stay apart.
SHARED = re.compile(r"^(Sky Sport|Eurosport|DAZN|ESPN|beIN|CANAL\+|Canal\+|Viaplay|V Sport|Eleven|SPORT1|Sport 1|Golf)", re.I)
SOURCES += [
    {"tag": "Australia more", "url": ES01.format("AU1"), "dir": "australia", "cc": "au", "trim": True,
     "names": r"^(beIN Sports [1-3]|Sky Racing [12])$"},
    {"tag": "Italy", "url": ES01.format("IT1"), "dir": "italy", "cc": "it", "trim": True, "suffix": " IT",
     "names": r"^(Sky Sport (Uno|Calcio|Tennis|Golf|F1|MotoGP|NBA|Max|Arena|Mix|24)|DAZN 1|Eurosport Italia|Eurosport 2 Italia|RaiSport|SuperTennis HD)$",
     "rename": {"Eurosport Italia": "Eurosport 1", "Eurosport 2 Italia": "Eurosport 2", "RaiSport": "Rai Sport", "SuperTennis HD": "SuperTennis"}},
    {"tag": "Germany", "url": ES01.format("DE1"), "dir": "germany", "cc": "de", "trim": True, "suffix": " DE",
     "names": r"^(Sky Sport (Bundesliga|Premier League|F1|Top Event|Mix|Golf|Tennis|News|Austria)|Sky Sport [12]|DAZN [12]|SPORT1|Eurosport [12]|ORF SPORT \+|Servus TV Österreich)$",
     "rename": {"ORF SPORT +": "ORF Sport+", "Servus TV Österreich": "ServusTV"}},
    {"tag": "Netherlands", "url": ES01.format("NL1"), "dir": "netherlands", "cc": "nl", "trim": True, "suffix": " NL",
     "names": r"^(ESPN( [2-4])?|Ziggo Sport [1-6]|Viaplay TV)$"},
    {"tag": "Portugal", "url": ES01.format("PT1"), "dir": "portugal", "cc": "pt", "trim": True, "suffix": " PT",
     "names": r"^(SPORT TV[1-5] HD|SPORT TV\+ HD|DAZN [1-5]|Eurosport [12] HD)$",
     "rename_re": [(r"^SPORT TV(\d) HD$", r"Sport TV \1"), (r"^SPORT TV\+ HD$", "Sport TV+"), (r"^(Eurosport \d) HD$", r"\1")]},
    {"tag": "Turkey", "url": ES01.format("TR1"), "dir": "turkey", "cc": "tr", "trim": True, "suffix": " TR",
     "names": r"^(Beinsports( [2-4])?|SSport( 2)?)$",
     "rename_re": [(r"^Beinsports$", "beIN Sports 1"), (r"^Beinsports (\d)$", r"beIN Sports \1"),
                   (r"^SSport$", "S Sport"), (r"^SSport 2$", "S Sport 2")]},
    {"tag": "India", "url": ES01.format("IN1"), "dir": "india", "cc": "in", "trim": True,
     "names": r"^(Sony Ten [1235] HD|Star Sports 2 Hindi HD|Star Sports Khel)$",
     "rename_re": [(r"^(Sony Ten \d) HD$", r"\1"), (r"^Star Sports 2 Hindi HD$", "Star Sports 2 Hindi")]},
    {"tag": "Middle East", "url": ES01.format("BEIN1"), "dir": "world-middle-east", "cc": "mena", "trim": True,
     "names": r"^(beIN_SPORTS[1-7]_DIGITAL_Mono_EN|beIN_SPORTS[12]_ENGLISH_Digital_Mono_EN)$",
     "rename_re": [(r"^beIN_SPORTS(\d)_DIGITAL_Mono_EN$", r"beIN Sports \1 MENA"),
                   (r"^beIN_SPORTS(\d)_ENGLISH_Digital_Mono_EN$", r"beIN Sports English \1 MENA")]},
    {"tag": "Gulf", "url": ES01.format("AE1"), "dir": "united-arab-emirates", "cc": "ae", "trim": True,
     "names": r"^(en: Abu Dhabi Sports [12]|Alkass (One|Two) HD)$",
     "rename_re": [(r"^en: Abu Dhabi Sports (\d)$", r"Abu Dhabi Sports \1"), (r"^Alkass (One|Two) HD$", r"Alkass \1")]},
    {"tag": "Greece", "url": ES01.format("GR1"), "dir": "greece", "cc": "gr", "trim": True,
     "names": r"^(Novasports Premier League ?|Novasports[1-6]HD|COSMOTE Sport [1-9] HD)$",
     "rename_re": [(r"^Novasports(\d)HD$", r"Novasports \1"), (r"^COSMOTE Sport (\d) HD$", r"Cosmote Sport \1")]},
    {"tag": "Denmark", "url": ES01.format("DK1"), "dir": "denmark", "cc": "dk", "trim": True, "suffix": " DK",
     "names": r"^(TV3 SPORT|TV 2 Sport|TV 2 Sport X|Viaplay Sport [1-3])$", "rename": {"TV3 SPORT": "TV3 Sport"}},
    {"tag": "Malaysia", "url": ES01.format("MY1"), "dir": "malaysia", "cc": "my", "trim": True, "suffix": " MY",
     "names": r"^(Astro Premier League( [23])?|Astro Football|Astro Grandstand|Astro Arena|Astro Sports Plus|beIN SPORTS [1-3])$",
     "rename_re": [(r"^beIN SPORTS (\d)$", r"beIN Sports \1")]},
    {"tag": "Singapore", "url": ES01.format("SG1"), "dir": "singapore", "cc": "sg", "trim": True,
     "names": r"^(Hub Premier [1-3]|Hub Sports [1-4] HD)$", "rename_re": [(r"^(Hub Sports \d) HD$", r"\1")]},
    {"tag": "Argentina", "url": ES01.format("AR1"), "dir": "argentina", "cc": "ar", "trim": True,
     "names": r"^(Canal ESPN \(Argentina\)|Canal ESPN 3 \(Argentina\)|Canal TyC Sports)$",
     "rename": {"Canal ESPN (Argentina)": "ESPN Argentina", "Canal ESPN 3 (Argentina)": "ESPN 3 Argentina", "Canal TyC Sports": "TyC Sports"}},
    {"tag": "Mexico", "url": ES01.format("MX1"), "dir": "mexico", "cc": "mx", "trim": True,
     "names": r"^(ESPN MX|Claro Sports 1|FOX SPORTS PREMIUM|Canal Sky Sports 1 \(México\))$",
     "rename": {"ESPN MX": "ESPN México", "Claro Sports 1": "Claro Sports", "FOX SPORTS PREMIUM": "Fox Sports Premium MX",
                "Canal Sky Sports 1 (México)": "Sky Sports México"}},
    {"tag": "Japan", "url": ES01.format("JP1"), "dir": "japan", "cc": "jp", "trim": True, "names": r"^J SPORTS [1-4]$"},
    {"tag": "France", "url": IEPG.format("fr"), "dir": "france", "cc": "fr", "trim": True, "suffix": " FR", "strip": r"^FR - ",
     "names": r"^(beIN SPORTS [1-3]|RMC Sport [12]|Eurosport [12]|CANAL\+|CANAL\+ FOOT|CANAL\+ SPORT 360|Canal\+ Sport|infosport\+|L'Equipe)$",
     "rename_re": [(r"^beIN SPORTS (\d)$", r"beIN Sports \1")], "general": {"CANAL+ FR"}},
    {"tag": "Poland", "url": IEPG.format("pl"), "dir": "poland", "cc": "pl", "trim": True, "suffix": " PL", "strip": r"^PL - ",
     "names": r"^(Polsat Sport [1-3]|Eleven Sports [1-4]|CANAL\+ Sport( 2)?|TVP Sport|Eurosport [12])$"},
    {"tag": "Belgium", "url": IEPG.format("be"), "dir": "belgium", "cc": "be", "trim": True, "suffix": " BE", "strip": r"^BE - ",
     "names": r"^(Play Sports [1-4]|DAZN Pro League [12]|DAZN 1|Eleven Sports [23]|VOO Sport World [12])$"},
    {"tag": "Brazil", "url": IEPG.format("br"), "dir": "brazil", "cc": "br", "trim": True, "suffix": " BR", "strip": r"^BR - ",
     "names": r"^(SporTV|SporTV2|SporTV3|Premiere Clubes|ESPN|ESPN [2-4]|BandSports|Combate)$"},
    {"tag": "Sweden", "url": IEPG.format("se"), "dir": "sweden", "cc": "se", "trim": True, "suffix": " SE", "strip": r"^SE - ",
     "names": r"^(V Sport (1|Premium|Extra|Motor|Golf|Fotboll)|TV4 Sportkanalen|TV4 Fotboll|Eurosport [12])$"},
    {"tag": "Switzerland", "url": IEPG.format("ch"), "dir": "switzerland", "cc": "ch", "trim": True, "strip": r"^CH - ",
     "names": r"^(blue Sport [1-3]|mySports EDGE)$"},
]


def final_name(raw, src):
    """The channel's name in this guide: renamed, and with the country added where the brand is shared."""
    name = src.get("rename", {}).get(raw, raw)
    for pattern, repl in src.get("rename_re", []):
        if re.match(pattern, name):
            name = re.sub(pattern, repl, name)
            break
    if "prefix" in src and name.startswith(src["prefix"][0]):
        name = src["prefix"][1] + name[len(src["prefix"][0]):]
    base = name
    if src.get("suffix") and SHARED.match(name):
        name += src["suffix"]
    return name, base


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


ANY_COUNTRY = {  # logos the name match cannot find by itself
    "Eurosport 1": "germany/eurosport-1-de.png", "Eurosport 2": "germany/eurosport-2-de.png",
    "ESPN Argentina": "argentina/espn-ar.png", "ESPN 3 Argentina": "argentina/espn-3-ar.png",
    "ESPN México": "argentina/espn-ar.png", "ORF Sport+": "austria/orf-sport-plus-at.png",
    "ServusTV": "austria/servus-tv-at.png", "Premiere Clubes": "brazil/premiere-br.png",
    "Sport TV+": "portugal/sport-tv-mais-pt.png", "BandSports": "brazil/band-sports-br.png",
    "SporTV2": "brazil/sportv2-br.png", "SporTV3": "brazil/sportv3-br.png",
    "Abu Dhabi Sports 1": "united-arab-emirates/abu-dhabi-sports-tv-ae.png",
    "Abu Dhabi Sports 2": "united-arab-emirates/abu-dhabi-sports-tv-ae.png",
    "Fox Sports Premium MX": "mexico/fox-sports-premium-mx.png",
}
SHARED_DIRS = ["international", "world-europe", "world-middle-east", "world-latin-america", "world-asia", "world-africa"]
NORDIC = {"dk", "se", "no", "fi"}
_STEMS = {}


def stems(index):
    """The catalogue by folder: plain channel name (no country letters, no -hd) -> logo file."""
    if not _STEMS:
        for path in sorted(index, key=lambda p: ("/old/" in p or "-alt-" in p or "-hz-" in p, len(p))):
            folder = path.split("/", 1)[0]
            stem = path.rsplit("/", 1)[-1][:-4]
            stem = re.sub(r"-[a-z]{2,4}$", "", stem)
            stem = re.sub(r"-(hd|uhd|4k|alt|hz|icon|dark|light|white)$", "", stem)
            _STEMS.setdefault(folder, {}).setdefault(stem, path)
            _STEMS.setdefault(folder, {}).setdefault(stem.replace("-", ""), path)
    return _STEMS


def logo_for(name, src, index):
    """The logo file for a channel: a set one, a pattern, the catalogue entry of the same name in that
    country, or failing that the brand's logo (beIN Sports 3 -> beIN Sports)."""
    choice = src.get("logos", {}).get(name) or ANY_COUNTRY.get(name)
    if not choice:
        for pattern, template in src.get("patterns", []):
            m = re.match(pattern, name)
            if m:
                choice = template.format(slug(m.group(1)))
                break
    if choice and choice in index:
        return choice
    by_folder = stems(index)
    folders = [src["dir"]] + (["nordic"] if src["cc"] in NORDIC else []) + SHARED_DIRS
    tokens = slug(name).split("-")
    while len(tokens) >= 1:
        key = "-".join(tokens)
        for folder in folders:
            table = by_folder.get(folder, {})
            for k in (key, key.replace("-", ""), key.replace("sports", "sport"), key.replace("sport", "sports")):
                if k in table:
                    return table[k]
        if len(tokens) <= 2 and not tokens[-1].isdigit():
            break
        tokens = tokens[:-1]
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
