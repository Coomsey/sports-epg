"""Sports channels from other countries: the networks that hold the rights to the sports in Matchday
(per TheSportsDB's TV rights lists and the lists the leagues publish), from free guide sources that publish
current listings."""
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


# A third batch: the rest of the broadcasters of the Matchday competitions, from the rights lists that the
# leagues themselves publish (rights.json keeps who shows what). "all": the country's letters go on every name
# taken from that source; "general_re": channels that are not all sport (no sport card, no programme details);
# "icons": a second country guide to take a logo from when neither the catalogue nor the source has one.
# A channel here is only listed while its source has listings for it.
FIRST_LIVE_ONLY = len(SOURCES)
SOURCES += [
    # --- British Isles, North America, Pacific
    {"tag": "UK 4K and extra", "url": IEPG.format("uk"), "dir": "united-kingdom", "cc": "uk", "trim": True, "strip": r"^UK - ",
     "names": r"^(TNT Sports (9|Ultimate|Box Office)|Sky Sports (NFL|Box Office)|LaLiga TV|BBC Scotland|BBC Alba|S4C)$",
     "general_re": r"BBC|S4C"},
    {"tag": "UK Ultra HD", "url": ES01.format("UK1"), "dir": "united-kingdom", "cc": "uk", "trim": True,
     "names": r"^(Sky Sports Ultra HD [12]|TNT Sports 10 HD)$", "rename": {"TNT Sports 10 HD": "TNT Sports 10"},
     "logos": {"Sky Sports Ultra HD 1": "united-kingdom/sky-sports-main-event-uk.png",
               "Sky Sports Ultra HD 2": "united-kingdom/sky-sports-main-event-uk.png"}},
    {"tag": "Ireland", "url": IEPG.format("ie"), "dir": "ireland", "cc": "ie", "trim": True, "strip": r"^IE - ",
     "names": r"^(RTÉ 1|RTÉ2|TG4|Virgin Media (One|Two|Three)|Premier Sports [12] ROI)$",
     "rename": {"RTÉ 1": "RTÉ One"}, "rename_re": [(r"^Premier Sports (\d) ROI$", r"Premier Sports \1 IE")],
     "general_re": r"RTÉ|TG4|Virgin"},
    {"tag": "US networks", "url": ES01.format("US2"), "dir": "united-states", "cc": "us", "trim": True,
     "names": r"^(NBC East Stream|ABC National Feed|truTV HD|Willow Cricket HD|Willow 2 Xtra|beIN Sports En Español HD"
              r"|CBS Sports Golazo Network|MLB Network Strike Zone HD|NBC Sports Philadelphia HD|NESN\+ New England Sports Network Plus"
              r"|MASN - Mid Atlantic Sports Network|ROOT Sports Northwest HD|TyC Sports Internacional USA|NBA League Pass (10|[1-9]))$",
     "rename": {"NBC East Stream": "NBC", "ABC National Feed": "ABC US", "beIN Sports En Español HD": "beIN Sports en Español US",
                "MASN - Mid Atlantic Sports Network": "MASN", "MLB Network Strike Zone HD": "MLB Strike Zone",
                "TyC Sports Internacional USA": "TyC Sports Internacional", "Willow Cricket HD": "Willow", "Willow 2 Xtra": "Willow 2",
                "NESN+ New England Sports Network Plus": "NESN+"},
     "rename_re": [(r"^(.*) HD$", r"\1")],
     "logos": {"NBC": "united-states/nbc-us.png", "ABC US": "united-states/abc-us.png", "Willow": "united-states/willow-us.png"},
     "general": {"NBC", "ABC US", "truTV"}},
    {"tag": "Canada more", "url": ES01.format("CA2"), "dir": "canada", "cc": "ca", "trim": True,
     "names": r"^(Réseau des Sports \(RDS\) HD|RDS2 HD|Réseau des Sports Info|TVA Sports( [23])? HD|One Soccer|NBA TV Canada HD"
              r"|CTV Toronto HD|Noovo|beIN Sports HD \(Canada\)|The Fight Network HD|Sportsnet 4K|WFXT-DT|CTV Speed HD)$",
     "rename": {"Réseau des Sports (RDS) HD": "RDS", "RDS2 HD": "RDS 2", "Réseau des Sports Info": "RDS Info",
                "One Soccer": "OneSoccer", "NBA TV Canada HD": "NBA TV Canada", "CTV Toronto HD": "CTV",
                "beIN Sports HD (Canada)": "beIN Sports CA", "The Fight Network HD": "Fight Network", "WFXT-DT": "FOX US",
                "CTV Speed HD": "CTV Speed"},
     "rename_re": [(r"^(TVA Sports.*) HD$", r"\1")],
     "logos": {"FOX US": "united-states/fox-us.png"}, "general": {"CTV", "Noovo", "FOX US", "CTV Speed"}},
    {"tag": "New Zealand free-to-air", "url": MJH + "/nz/epg.xml.gz", "dir": "new-zealand", "cc": "nz", "trim": True,
     "names": r"^(TVNZ [12]|DUKE|Three)$", "rename": {"DUKE": "TVNZ DUKE", "Three": "Three NZ"},
     "logos": {"Three NZ": "new-zealand/three-nz.png"}, "general_re": r"."},
    {"tag": "New Zealand more", "url": ES01.format("NZ1"), "dir": "new-zealand", "cc": "nz", "trim": True,
     "names": r"^(Sky Sport 8|Sky Arena)$"},
    # --- Western Europe
    {"tag": "France more", "url": ES01.format("FR1"), "dir": "france", "cc": "fr", "trim": True, "suffix": " FR",
     "names": r"^(beIN SPORTS MAX ([4-9]|10)|DAZN 1|CANAL\+LIVE 1?[0-9]|CANAL\+ UHD|RMC Sport Live [2-4]|Sport en France|M6|W9|TF1|France [23])$",
     "rename_re": [(r"^beIN SPORTS MAX (\d+)$", r"beIN Sports MAX \1"), (r"^CANAL\+LIVE (\d+)$", r"CANAL+ Live \1")],
     "logos": {"M6": "france/m6-fr.png", "W9": "france/w9-fr.png", "TF1": "france/tf1-fr.png"},
     "general_re": r"^(M6|W9|TF1|France)"},
    {"tag": "France football", "url": IEPG.format("fr"), "dir": "france", "cc": "fr", "trim": True, "strip": r"^FR - ",
     "names": r"^(L'équipe|LIGUE 1\+( ([2-9]|10))?|TMC|NOVO19)$",
     "rename": {"L'équipe": "L'Équipe", "NOVO19": "Novo19"}, "rename_re": [(r"^LIGUE 1\+(.*)$", r"Ligue 1+\1")],
     "logos": {"L'Équipe": "france/lequipe-fr.png", "Ligue 1+": "france/ligue-1plus-fr.png"},
     "patterns": [(r"^Ligue 1\+ (\d+)$", "france/ligue-1plus-{}-fr.png")], "general_re": r"TMC|Novo19"},
    {"tag": "Germany more", "url": ES01.format("DE1"), "dir": "germany", "cc": "de", "trim": True, "suffix": " DE",
     "names": r"^(sportdigital Fussball|SportDigital1\+|SPORT1\+|RTL|NITRO|SAT\.1|ProSieben|ZDF|Das Erste|PULS 4)$",
     "rename": {"sportdigital Fussball": "Sportdigital Fussball", "SportDigital1+": "Sportdigital1+", "RTL": "RTL DE",
                "NITRO": "RTL NITRO", "PULS 4": "PULS 4 AT"},
     "logos": {"RTL DE": "germany/rtl-de.png", "PULS 4 AT": "austria/puls4-at.png", "RTL NITRO": "germany/nitro-de.png"}, "icons": "lu",
     "general_re": r"RTL|SAT|Pro|ZDF|Erste|PULS"},
    {"tag": "Austria", "url": IEPG.format("at"), "dir": "austria", "cc": "at", "trim": True, "strip": r"^AT - ",
     "names": r"^(ORF 1|Dyn Sport|CL Sky Sport[1-8])$", "rename_re": [(r"^CL Sky Sport(\d)$", r"Sky Sport \1 AT")],
     "general": {"ORF 1"}},
    {"tag": "Italy more", "url": ES01.format("IT1"), "dir": "italy", "cc": "it", "trim": True,
     "names": r"^(TV8 HD|Sportitalia HD|Italia 1|Canale 5|Rai [12] HD.*|Nove|cielo)$",
     "rename_re": [(r"^(Rai \d) HD.*$", r"\1"), (r"^TV8 HD$", "TV8 IT"), (r"^Sportitalia HD$", "Sportitalia")],
     "logos": {"TV8 IT": "italy/tv8-it.png"}, "general_re": r"TV8|Italia 1|Canale|Rai|Nove|cielo"},
    {"tag": "Italy games", "url": IEPG.format("it"), "dir": "italy", "cc": "it", "trim": True, "strip": r"^IT - ",
     "names": r"^(20Mediaset|Sky Sport 25[1-7]|Sky Sport Legend)$",
     "rename": {"20Mediaset": "20 Mediaset", "Sky Sport Legend": "Sky Sport Legend IT"},
     "rename_re": [(r"^(Sky Sport 25\d)$", r"\1 IT")], "general": {"20 Mediaset"}},
    {"tag": "Portugal more", "url": ES01.format("PT1"), "dir": "portugal", "cc": "pt", "trim": True,
     "names": r"^(Canal 11 HD|Sport TV [67] HD|RTP 1 HD|SIC HD|TVI HD)$", "rename_re": [(r"^(.*) HD$", r"\1")],
     "general": {"RTP 1", "SIC", "TVI"}},
    {"tag": "Spain more", "url": IEPG.format("es"), "dir": "spain", "cc": "es", "trim": True, "strip": r"^ES - ",
     "names": r"^(GOL|Esport 3|Cuatro|Telecinco|beIN LaLiga MAX 1)$", "rename": {"GOL": "GOL PLAY"},
     "general": {"Cuatro", "Telecinco"}},
    {"tag": "Belgium more", "url": ES01.format("BE2"), "dir": "belgium", "cc": "be", "trim": True,
     "names": r"^(EEN|CANVAS|VTM|VTM2|LA UNE|TIPIK|RTL TVI|CLUB RTL|Play)$",
     "rename": {"EEN": "VRT 1", "CANVAS": "VRT Canvas", "VTM2": "VTM 2", "LA UNE": "La Une", "TIPIK": "Tipik",
                "CLUB RTL": "RTL Club", "Play": "Play BE"}, "general_re": r"."},
    {"tag": "Netherlands more", "url": ES01.format("NL1"), "dir": "netherlands", "cc": "nl", "trim": True, "suffix": " NL",
     "names": r"^(Eurosport [12]|NPO [13]|SBS6|RTL 7|Viaplay TV\+)$", "general_re": r"NPO|SBS|RTL"},
    {"tag": "Luxembourg", "url": IEPG.format("lu"), "dir": "luxembourg", "cc": "lu", "trim": True, "strip": r"^LU - ",
     "names": r"^(RTL Lëtzebuerg|RTL Zwee)$", "general_re": r"."},
    {"tag": "Switzerland more", "url": ES01.format("CH1"), "dir": "switzerland", "cc": "ch", "trim": True,
     "names": r"^(SRF 1|SRF zwei|RTS [12]|RSI L[aA] [12]|MySports (Eins|Un)|MySports [2-7] F|Sky Sport [12] D|Sky Sport|CANAL\+ PREMIER LEAGUE"
              r"|blue Sport ([4-9]|10) Live)$",
     "rename": {"MySports Eins": "mySports One", "MySports Un": "mySports Un", "Sky Sport": "Sky Sport CH",
                "CANAL+ PREMIER LEAGUE": "CANAL+ Premier League", "RTS 1": "RTS 1 CH", "RTS 2": "RTS 2 CH"},
     "rename_re": [(r"^Sky Sport (\d) D$", r"Sky Sport \1 CH"), (r"^(blue Sport \d+) Live$", r"\1"), (r"^MySports (\d) F$", r"mySports \1"), (r"^RSI L[aA] (\d)$", r"RSI La \1")],
     "logos": {"RTS 1 CH": "switzerland/rts-un-ch.png", "RTS 2 CH": "switzerland/rts-deux-ch.png"},
     "general_re": r"SRF|RTS|RSI"},
    # --- Nordics and Baltics
    {"tag": "Denmark more", "url": IEPG.format("dk"), "dir": "denmark", "cc": "dk", "trim": True, "strip": r"^DK - ",
     "names": r"^(TV3 MAX|V sport golf|V sport ultra|V sport live [1-5]|Eurosport [12]|6'eren|Kanal 5|DR1|DR2|TV 2|TV3\+)$",
     "rename": {"TV3 MAX": "TV3 Max DK", "V sport golf": "V Sport Golf DK", "V sport ultra": "V Sport Ultra DK",
                "Eurosport 1": "Eurosport 1 DK", "Eurosport 2": "Eurosport 2 DK", "Kanal 5": "Kanal 5 DK", "TV 2": "TV 2 DK",
                "TV3+": "TV3+ DK"},
     "rename_re": [(r"^V sport live (\d)$", r"V Sport Live \1")], "general_re": r"6'eren|Kanal|DR\d|^TV 2 DK|TV3\+"},
    {"tag": "Norway", "url": IEPG.format("no"), "dir": "norway", "cc": "no", "trim": True, "strip": r"^NO - ",
     "names": r"^(TV 2 Sport [12]|TV 2 Sport Premium|TV 2 Direkte|V sport [123]|V sport \+|V sport golf|V sport ultra"
              r"|V sport Premier League( [1-4])?|Eurosport 1|Eurosport Norge|NRK1|NRK2|REX|TVNorge|VGTV)$",
     "rename": {"Eurosport 1": "Eurosport 1 NO", "Eurosport Norge": "Eurosport Norge", "V sport +": "V Sport+ NO"},
     "rename_re": [(r"^V sport (Premier League.*)$", r"V Sport \1 NO"), (r"^V sport (\d|golf|ultra)$", r"V Sport \1 NO"),
                   (r"^(TV 2 Sport.*|TV 2 Direkte)$", r"\1 NO")],
     "general_re": r"Direkte|NRK|REX|TVNorge|VGTV"},
    {"tag": "Finland", "url": IEPG.format("fi"), "dir": "finland", "cc": "fi", "trim": True, "strip": r"^FI - ",
     "names": r"^(V [sS]port [12] Suomi|V sport (1|premium|football|vinter|golf|ultra)|Viaplay [1-3] Urheilu|MTV Urheilu( [1-3])?"
              r"|MTV3|Nelonen|Yle TV[12]|TV5|Eurosport [12])$",
     "rename_re": [(r"^V [sS]port (\d) Suomi$", r"V Sport \1 Suomi"), (r"^V sport (.+)$", r"V Sport \1 FI"),
                   (r"^(MTV3|TV5|Eurosport \d)$", r"\1 FI")],
     "general_re": r"MTV3|Nelonen|Yle|TV5"},
    {"tag": "Sweden more", "url": ES01.format("SE1"), "dir": "sweden", "cc": "se", "trim": True, "strip": r"^\[\w+\] ",
     "names": r"^(TV4 Tennis|TV4 Hockey|TV4 Motor|TV4 Sport Live [1-4]|V Sport Vinter|TV4 HD|Kanal 9 HD|KANAL 5 HD|SVT[12] HD)$",
     "rename": {"KANAL 5 HD": "Kanal 5 SE", "V Sport Vinter": "V Sport Vinter SE", "TV4 HD": "TV4 SE"},
     "rename_re": [(r"^(.*) HD$", r"\1")], "general_re": r"^(TV4 SE|Kanal|SVT)"},
    {"tag": "Iceland", "url": IEPG.format("is"), "dir": "iceland", "cc": "is", "trim": True, "strip": r"^IS - ",
     "names": r"^Stöð 2 Sport( [23])?$"},
    {"tag": "Baltics", "url": IEPG.format("ee"), "dir": "lithuania", "cc": "lt", "trim": True, "strip": r"^EE - ",
     "names": r"^(Go3 Sport [1-3]|Go3 Sport Open|Setanta Sports [12]|TV3 EE)$",
     "rename_re": [(r"^Setanta Sports (\d)$", r"Setanta Sports \1 Baltics")], "general_re": r"TV3"},
    {"tag": "Latvia", "url": ES01.format("LV1"), "dir": "lithuania", "cc": "lv", "trim": True,
     "names": r"^(Best4Sport TV HD|Best4Sport TV-2 HD|TV3 HD)$",
     "rename": {"Best4Sport TV HD": "Best4Sport", "Best4Sport TV-2 HD": "Best4Sport 2", "TV3 HD": "TV3 LV"}, "general_re": r"TV3"},
    {"tag": "Lithuania", "url": ES01.format("LT1"), "dir": "lithuania", "cc": "lt", "trim": True,
     "names": r"^(Sport 1|TV3 LT)$", "rename": {"Sport 1": "Sport 1 LT"}, "general_re": r"TV3"},
    # --- Central and Eastern Europe
    {"tag": "Poland more", "icons": "pl", "url": ES01.format("PL1"), "dir": "poland", "cc": "pl", "trim": True, "suffix": " PL",
     "names": r"^(CANAL\+ EXTRA [1-7] HD|CANAL\+ Sport [345]|Polsat Sport (Extra|Fight|News HD|Premium [1-6])|TVP 1|Sportklub|Golf Channel|Fightklub)$",
     "rename": {"Sportklub": "Sportklub PL", "Golf Channel": "Golf Channel PL"},
     "rename_re": [(r"^CANAL\+ EXTRA (\d) HD$", r"CANAL+ Extra \1"), (r"^(Polsat Sport News) HD$", r"\1")], "general": {"TVP 1"}},
    {"tag": "Czechia", "icons": "cz", "url": ES01.format("CZ1"), "dir": "czech-republic", "cc": "cz", "trim": True,
     "names": r"^(Nova Sport [1-6]|ČT sport|Canal plus Sport (CZ|[2-6])|Oneplay Sport [1-4]|PREMIER SPORT 1|PREMIER SPORT 2 CZ"
              r"|Premier Sport 3|PREMIER_SPORT_4_CZ|Sport[12]|Prima sport)$",
     "rename": {"PREMIER SPORT 1": "Premier Sport 1 CZ", "PREMIER SPORT 2 CZ": "Premier Sport 2 CZ", "Premier Sport 3": "Premier Sport 3 CZ",
                "PREMIER_SPORT_4_CZ": "Premier Sport 4 CZ", "Canal plus Sport CZ": "CANAL+ Sport CZ", "Prima sport": "Prima Sport CZ"},
     "rename_re": [(r"^Canal plus Sport (\d)$", r"CANAL+ Sport \1 CZ"), (r"^Sport(\d)$", r"Sport \1 CZ"),
                   (r"^(Nova Sport \d)$", r"\1 CZ")]},
    {"tag": "Slovakia", "url": IEPG.format("sk"), "dir": "slovakia", "cc": "sk", "trim": True, "strip": r"^SK - ",
     "names": r"^(Arena Sport [12]|JOJ Sport|JOJ Šport 2|STVR Šport|Markiza|JOJ)$",
     "rename": {"JOJ Sport": "JOJ Šport", "Markiza": "Markíza"}, "rename_re": [(r"^(Arena Sport \d)$", r"\1 SK")],
     "general": {"Markíza", "JOJ"}},
    {"tag": "Slovakia more", "icons": "sk", "url": ES01.format("SK1"), "dir": "slovakia", "cc": "sk", "trim": True,
     "names": r"^(CANAL\+ Sport( [4-8])? HD|Nova Sport [1-6] HD|PREMIER SPORT [1-3] HD|Eurosport [12] HD)$",
     "rename_re": [(r"^PREMIER SPORT (\d) HD$", r"Premier Sport \1 SK"), (r"^(.*) HD$", r"\1 SK")]},
    {"tag": "Hungary more", "url": ES01.format("HU1"), "dir": "hungary", "cc": "hu", "trim": True,
     "names": r"^(TV2|RTL)$", "rename_re": [(r"^(.*)$", r"\1 HU")], "general_re": r"."},
    {"tag": "Hungary", "url": IEPG.format("hu"), "dir": "hungary", "cc": "hu", "trim": True, "strip": r"^HU - ",
     "names": r"^(M4 Sport|Sport[12]|Spiler TV|SPILER 2 TV|Arena4|Match4|Eurosport [12])$",
     "rename": {"Spiler TV": "Spíler 1", "SPILER 2 TV": "Spíler 2", "Arena4": "Arena 4", "Match4": "Match 4"},
     "rename_re": [(r"^Sport(\d)$", r"Sport \1 HU"), (r"^(Eurosport \d)$", r"\1 HU")]},
    {"tag": "Romania", "url": ES01.format("RO1"), "dir": "romania", "cc": "ro", "trim": True,
     "names": r"^(Digi Sport [1-4]|Prima Sport [1-5]|Pro Arena|Antena 1|TVR Sport HD|TVR 1|Sport Extra|Eurosport [12])$",
     "rename": {"Antena 1": "Antena 1 RO", "TVR Sport HD": "TVR Sport", "TVR 1": "TVR 1"},
     "rename_re": [(r"^(Eurosport \d)$", r"\1 RO")], "general": {"Antena 1 RO", "TVR 1"}},
    {"tag": "Bulgaria", "url": ES01.format("BG1"), "dir": "bulgaria", "cc": "bg", "trim": True,
     "names": r"^(Diema Sport HD|Diema Sport 2 HD|Diema Sport 3|MAX Sport [1-4]|RING\.BG|Vivacom Arena|bTV)$",
     "rename": {"Diema Sport HD": "Diema Sport", "Diema Sport 2 HD": "Diema Sport 2", "Vivacom Arena": "Vivacom Arena BG"}, "general": {"bTV"}},
    {"tag": "Bulgaria more", "url": IEPG.format("bg"), "dir": "bulgaria", "cc": "bg", "trim": True, "strip": r"^BG - ",
     "names": r"^(Nova Sport|Nova TV)$", "rename": {"Nova Sport": "Nova Sport BG", "Nova TV": "Nova TV BG"}, "general": {"Nova TV BG"}},
    {"tag": "Serbia", "icons": "rs", "url": ES01.format("RS1"), "dir": "serbia", "cc": "rs", "trim": True,
     "names": r"^(Arena Sport ([1-9]|10)|Arena PREMIUM [1-5]|Arena Tenis|Arena Adrenalin|Arena Fight|Premier League TV|RTS 1)$",
     "rename_re": [(r"^(Arena Sport \d+|RTS 1|Arena Tenis|Arena Fight|Premier League TV)$", r"\1 RS"), (r"^Arena PREMIUM (\d)$", r"Arena Premium \1 RS")],
     "general": {"RTS 1 RS"}},
    {"tag": "Croatia", "url": ES01.format("HR1"), "dir": "croatia", "cc": "hr", "trim": True,
     "names": r"^(Arena Sport ([1-9]|10) HD|Sportska TV|RTL HD|RTL 2 HD)$",
     "rename": {"RTL HD": "RTL HR", "RTL 2 HD": "RTL 2 HR"}, "rename_re": [(r"^(Arena Sport \d+) HD$", r"\1 HR")], "general": {"RTL HR", "RTL 2 HR"}},
    {"tag": "Croatia more", "url": IEPG.format("hr"), "dir": "croatia", "cc": "hr", "trim": True, "strip": r"^HR - ",
     "names": r"^(SK 1|SK ([2-9]|1[0-2]) HRhr|HRT ?[12].*)$", "rename_re": [(r"^SK (\d+)( HRhr)?$", r"Sport Klub \1 HR")], "general_re": r"HRT"},
    {"tag": "Slovenia", "url": IEPG.format("si"), "dir": "slovenia", "cc": "si", "trim": True, "strip": r"^SI - ",
     "names": r"^(Arena Sport [1-4]si|Arena Sport 1 Premium|Sport Klub [1-6]|Šport TV [1-3]|Sport TV [1-3] Slovenia|Sport TV [12]HD|Kanal A|TV Slovenija 2|Planet TV(si)?)$",
     "rename_re": [(r"^(Arena Sport \d)si$", r"\1 SI"), (r"^Arena Sport 1 Premium$", "Arena Sport 1 Premium SI"),
                   (r"^(Sport Klub \d)$", r"\1 SI"), (r"^Sport TV (\d)( Slovenia|HD)$", r"Šport TV \1"), (r"^Planet TVsi$", "Planet TV")],
     "general_re": r"Kanal A|TV Slovenija|Planet"},
    {"tag": "Albania", "url": ES01.format("AL1"), "dir": "albania", "cc": "al", "trim": True,
     "names": r"^(SuperSport [1-7]|K-Sport [1-4]|TOP Channel|RTSH 1)$", "rename": {"TOP Channel": "Top Channel"},
     "rename_re": [(r"^(SuperSport \d)$", r"\1 AL")], "general": {"Top Channel", "RTSH 1"}},
    {"tag": "Albania more", "url": IEPG.format("al"), "dir": "albania", "cc": "al", "trim": True, "strip": r"^AL - ",
     "names": r"^TRING SPORT ([1-7]|NEWS)$", "rename_re": [(r"^TRING SPORT NEWS$", "Tring Sport News"), (r"^TRING SPORT (\d)$", r"Tring Sport \1")]},
    {"tag": "Eurosport Bulgaria", "url": ES01.format("BG1"), "dir": "bulgaria", "cc": "bg", "trim": True,
     "names": r"^Eurosport( 2)?$", "rename": {"Eurosport": "Eurosport 1 BG", "Eurosport 2": "Eurosport 2 BG"}},
    {"tag": "Eurosport Croatia", "url": ES01.format("HR1"), "dir": "croatia", "cc": "hr", "trim": True,
     "names": r"^Eurosport [12]$", "rename_re": [(r"^(.*)$", r"\1 HR")]},
    {"tag": "Eurosport Bosnia", "url": ES01.format("BA1"), "dir": "serbia", "cc": "ba", "trim": True,
     "names": r"^Eurosport [12] HD \(BIH\)$", "rename_re": [(r"^(Eurosport \d).*$", r"\1 BA")]},
    {"tag": "Eurosport Serbia", "url": IEPG.format("rs"), "dir": "serbia", "cc": "rs", "trim": True, "strip": r"^RS - ",
     "names": r"^Eurosport [12]$", "rename_re": [(r"^(.*)$", r"\1 RS")]},
    {"tag": "Eurosport Slovenia", "url": IEPG.format("si"), "dir": "slovenia", "cc": "si", "trim": True, "strip": r"^SI - ",
     "names": r"^(Eurosport|Eurosport 2si|HR SPORT KLUB [56]|Sport Klub 4 SL)$",
     "rename": {"Eurosport": "Eurosport 1 SI", "Eurosport 2si": "Eurosport 2 SI", "Sport Klub 4 SL": "Sport Klub 4 SI"},
     "rename_re": [(r"^HR SPORT KLUB (\d)$", r"Sport Klub \1 SI")]},
    {"tag": "Eurosport Czechia", "url": ES01.format("CZ1"), "dir": "czech-republic", "cc": "cz", "trim": True,
     "names": r"^Eurosport [12]$", "rename_re": [(r"^(.*)$", r"\1 CZ")]},
    {"tag": "Eurosport Greece", "url": ES01.format("GR1"), "dir": "greece", "cc": "gr", "trim": True,
     "names": r"^Eurosport [12] HD$", "rename_re": [(r"^(Eurosport \d) HD$", r"\1 GR")]},
    {"tag": "Eurosport Turkey", "url": ES01.format("TR3"), "dir": "turkey", "cc": "tr", "trim": True,
     "names": r"^EUROSPORT [12] HD$", "rename_re": [(r"^EUROSPORT (\d) HD$", r"Eurosport \1 TR")]},
    {"tag": "Greece more", "icons": "gr", "url": ES01.format("GR1"), "dir": "greece", "cc": "gr", "trim": True,
     "names": r"^(Novasports (Prime|Start|News)|Novasportsextra[1-3]HD|Novasports[12] League HD|Magenta Sport [1-4] L|Magenta Sport HL|ANT1|MEGA HD|OPEN BEYOND)$",
     "rename": {"MEGA HD": "MEGA GR", "ANT1": "ANT1 GR", "OPEN BEYOND": "OPEN GR"},
     "rename_re": [(r"^Novasportsextra(\d)HD$", r"Novasports Extra \1"), (r"^Novasports(\d) League HD$", r"Novasports League \1"),
                   (r"^Magenta Sport (\d) L$", r"Magenta Sport League \1"), (r"^Magenta Sport HL$", "Magenta Sport Highlights")], "general": {"MEGA GR", "ANT1 GR", "OPEN GR"}},
    {"tag": "Cyprus", "icons": "cy", "url": ES01.format("CY1"), "dir": "greece", "cc": "cy", "trim": True,
     "names": r"^(Cytavision Sports ([1-8]HD|Premier League)|Cablenet ?Sports [1-3]HD|OMEGA)$",
     "rename": {"OMEGA": "Omega TV CY"},
     "rename_re": [(r"^Cytavision Sports (\d)HD$", r"Cytavision Sports \1"), (r"^Cablenet ?Sports (\d)HD$", r"Cablenet Sports \1")],
     "general": {"Omega TV CY"}},
    {"tag": "Malta", "url": ES01.format("MT1"), "dir": "malta", "cc": "mt", "trim": True, "names": r"^TVMSport\+$"},
    {"tag": "Turkey more", "url": ES01.format("TR1"), "dir": "turkey", "cc": "tr", "trim": True,
     "names": r"^(TRT 1|TRT SPOR|A SPOR|TV8|Bein Sports Haber)$",
     "rename": {"TV8": "TV8 TR", "A SPOR": "A Spor", "TRT SPOR": "TRT Spor", "Bein Sports Haber": "beIN Sports Haber TR"}, "general": {"TRT 1", "TV8 TR"}},
    {"tag": "Turkey more 2", "url": ES01.format("SSPORTPLUS1"), "dir": "turkey", "cc": "tr", "trim": True, "names": r"^S Sport Plus$"},
    {"tag": "Israel", "url": IEPG.format("il"), "dir": "israel", "cc": "il", "trim": True, "strip": r"^IL - ",
     "names": r"^(Sport [1-4]|Sport 5 (Live|Gold|Max|Stars)|Sport 6)$", "rename_re": [(r"^(Sport .*)$", r"\1 IL")]},
    {"tag": "Israel more", "url": ES01.format("IL1"), "dir": "israel", "cc": "il", "trim": True,
     "names": r"^(5SPORT HD|5PLUS HD|כאן 11)$", "rename": {"5SPORT HD": "Sport 5 IL", "5PLUS HD": "Sport 5+ IL", "כאן 11": "Kan 11"}, "general": {"Kan 11"}},
    {"tag": "Ukraine and Russia", "icons": "ua", "url": ES01.format("UA1"), "dir": "ukraine", "cc": "ua", "trim": True,
     "names": r"^(Megogo Футбол (Перший|Другий|Третій) \[UA-UA\]|Megogo Спорт \[UA-UA\]|Setanta Sports Ukraine \+? ?\(на укр\.\) \[EU\]"
              r"|Setanta Sports Premium \[EU\]|Суспільне Спорт \[UA-UA\]|Матч! Футбол [123] \[RU\]|Матч ТВ \[RU\]|Окко\.Прайм\.Спорт \[RU\]|Setanta Qazaqstan \[CIS\])$",
     "rename": {"Megogo Футбол Перший [UA-UA]": "Megogo Football 1", "Megogo Футбол Другий [UA-UA]": "Megogo Football 2",
                "Megogo Футбол Третій [UA-UA]": "Megogo Football 3", "Megogo Спорт [UA-UA]": "Megogo Sport",
                "Setanta Sports Ukraine (на укр.) [EU]": "Setanta Sports Ukraine", "Setanta Sports Ukraine + (на укр.) [EU]": "Setanta Sports Ukraine+",
                "Setanta Sports Premium [EU]": "Setanta Sports Premium", "Суспільне Спорт [UA-UA]": "Suspilne Sport",
                "Матч ТВ [RU]": "Match TV", "Окко.Прайм.Спорт [RU]": "Okko Prime Sport", "Setanta Qazaqstan [CIS]": "Setanta Qazaqstan"},
     "rename_re": [(r"^Матч! Футбол (\d) \[RU\]$", r"Match! Football \1")]},
    # --- Caucasus and Central Asia
    {"tag": "Georgia", "url": IEPG.format("ge"), "dir": "ukraine", "cc": "ge", "trim": True, "strip": r"^GE - ",
     "names": r"^(Setanta Sports [1-3]|Silk Sport [12]|1TV)$", "rename_re": [(r"^(Setanta Sports \d|1TV)$", r"\1 GE")], "general": {"1TV GE"}},
    {"tag": "Armenia", "url": IEPG.format("am"), "dir": "ukraine", "cc": "am", "trim": True, "strip": r"^AM - ",
     "names": r"^Fast Sports( [12])?$"},
    {"tag": "Kazakhstan", "url": IEPG.format("kz"), "dir": "ukraine", "cc": "kz", "trim": True, "strip": r"^KZ - ",
     "names": r"^(QazSport|Q Sport League|QSport Arena|QFootball|Q Arena|Sport Plus Qazaqstan)$", "rename": {"QSport Arena": "Q Sport Arena"}},
    # --- Asia
    {"tag": "India more", "url": ES01.format("IN4"), "dir": "india", "cc": "in", "trim": True,
     "names": r"^(STAR SPORTS [12] HD|STAR SPORTS 3|STAR SPORTS SELECT [12] HD|STAR SPORTS 1 HD HINDI|STAR SPORTS 1 TAMIL HD|DD Sports|EUROSPORTS HD|SONY SPORTS TEN 3 HD|SONY SPORTS TEN 4 TAMIL)$",
     "rename": {"STAR SPORTS 1 HD": "Star Sports 1", "STAR SPORTS 2 HD": "Star Sports 2", "STAR SPORTS 3": "Star Sports 3",
                "STAR SPORTS SELECT 1 HD": "Star Sports Select 1", "STAR SPORTS SELECT 2 HD": "Star Sports Select 2",
                "STAR SPORTS 1 HD HINDI": "Star Sports 1 Hindi", "STAR SPORTS 1 TAMIL HD": "Star Sports 1 Tamil", "EUROSPORTS HD": "Eurosport IN",
                "SONY SPORTS TEN 3 HD": "Sony Ten 3", "SONY SPORTS TEN 4 TAMIL": "Sony Ten 4"}},
    {"tag": "Pakistan", "url": IEPG.format("pk"), "dir": "india", "cc": "pk", "trim": True, "strip": r"^PK - ",
     "names": r"^(PTV SPORTS|A SPORTS)$", "rename": {"PTV SPORTS": "PTV Sports", "A SPORTS": "A Sports"}},
    {"tag": "Hong Kong", "url": IEPG.format("hk"), "dir": "hong-kong", "cc": "hk", "trim": True, "strip": r"^HK - ",
     "names": r"^(Now Sports (Premier League TV|Premier League [1-7]|Prime|[1-7]|641|651)|beIN SPORTS [1-6]|ViuTV)$",
     "rename_re": [(r"^beIN SPORTS (\d)$", r"beIN Sports \1 HK")], "general": {"ViuTV"}},
    {"tag": "Hong Kong 4K", "url": ES01.format("HK1"), "dir": "hong-kong", "cc": "hk", "trim": True,
     "names": r"^(Now Sports 4K [1-3]|Premier Sports|ViuTVsix)$", "rename": {"Premier Sports": "Premier Sports Asia"}, "general": {"ViuTVsix"}},
    {"tag": "Taiwan", "url": IEPG.format("tw"), "dir": "world-asia", "cc": "tw", "trim": True, "strip": r"^TW - ",
     "names": r"^(愛爾達體育[1-4]台|博斯運動[一二]台|博斯網球|博斯無限台|博斯無限二台|EUROSPORT)$",
     "rename": {"博斯運動一台": "Sportcast 1 TW", "博斯運動二台": "Sportcast 2 TW", "博斯網球": "Sportcast Tennis TW",
                "博斯無限台": "Sportcast Unlimited TW", "博斯無限二台": "Sportcast Unlimited 2 TW", "EUROSPORT": "Eurosport TW"},
     "rename_re": [(r"^愛爾達體育(\d)台$", r"ELTA Sports \1")]},
    {"tag": "Japan more", "url": IEPG.format("jp"), "dir": "japan", "cc": "jp", "trim": True, "strip": r"^JP - (FJTV\] )?",
     "names": r"^(WOWOWプライム WOWOW Prime|WOWOWライブ WOWOW Live)$",
     "rename": {"WOWOWプライム WOWOW Prime": "WOWOW Prime", "WOWOWライブ WOWOW Live": "WOWOW Live"}, "general": {"WOWOW Prime"}},
    {"tag": "Japan more 2", "url": ES01.format("JP2"), "dir": "japan", "cc": "jp", "trim": True, "names": r"^GAORA SPORTS HD$",
     "rename": {"GAORA SPORTS HD": "GAORA Sports"}},
    {"tag": "South Korea", "icons": "kr", "url": ES01.format("KR1"), "dir": "world-asia", "cc": "kr", "trim": True,
     "names": r"^(SPOTV2?|SPOTV PLUS|SPOTV Prime2?\+?\(유료\)|tvN SPORTS|KBS N Sports|MBC SPORTS\+|SBS Sports|JTBC SPORTS)$",
     "rename": {"SPOTV": "SPOTV KR", "SPOTV2": "SPOTV2 KR", "SPOTV PLUS": "SPOTV+ KR", "tvN SPORTS": "tvN Sports",
                "MBC SPORTS+": "MBC Sports+", "JTBC SPORTS": "JTBC Sports"},
     "rename_re": [(r"^(SPOTV Prime.*)\(유료\)$", r"\1 KR")]},
    {"tag": "Indonesia", "icons": "id", "url": ES01.format("ID1"), "dir": "indonesia", "cc": "id", "trim": True,
     "names": r"^(beIN Sports [1-3] HD|beIN SPORTS [45]|SPOTV HD|SPOTV 2 HD|Champions TV [12356]|SCTV HD|Indosiar HD|Moji|Sportstars( 2)? HD|Premier League TV)$",
     "rename": {"SPOTV HD": "SPOTV ID", "SPOTV 2 HD": "SPOTV 2 ID", "Premier League TV": "Premier League TV ID", "Indosiar HD": "Indosiar", "SCTV HD": "SCTV"},
     "rename_re": [(r"^beIN S\w+ (\d)( HD)?$", r"beIN Sports \1 ID"), (r"^(Sportstars.*) HD$", r"\1")], "general": {"SCTV", "Indosiar", "Moji"}},
    {"tag": "Thailand", "icons": "th", "url": ES01.format("TH1"), "dir": "world-asia", "cc": "th", "trim": True, "strip": r"^EN - ",
     "names": r"^(BEIN[1-3]|TRUESPORT [1-4]|TRSP[57]|TR TENNIS|SPOTV2?|PPTV)$",
     "rename": {"TR TENNIS": "True Tennis", "SPOTV": "SPOTV TH", "SPOTV2": "SPOTV 2 TH"},
     "rename_re": [(r"^BEIN(\d)$", r"beIN Sports \1 TH"), (r"^TRUESPORT (\d)$", r"True Sport \1"), (r"^TRSP(\d)$", r"True Sport \1")], "general": {"PPTV"}},
    {"tag": "Vietnam", "url": ES01.format("VN1"), "dir": "world-asia", "cc": "vn", "trim": True,
     "names": r"^(ON (Sports|Football) \(HD\)|On Sports\+ HD|ON Sports News|ON Golf|SPOTV2? \(HD\)|SCTV15 - SSportT2|SCTV17 - Ssport|SCTV 22 - SSportT1|HTV Thể thao|VTV[23] HD)$",
     "rename": {"On Sports+ HD": "ON Sports+", "SCTV15 - SSportT2": "SCTV15 Sport", "SCTV17 - Ssport": "SCTV17 Sport",
                "SCTV 22 - SSportT1": "SCTV22 Sport", "SPOTV (HD)": "SPOTV VN", "SPOTV2 (HD)": "SPOTV 2 VN"},
     "rename_re": [(r"^(.*?) \(?HD\)?$", r"\1")], "general_re": r"VTV"},
    {"tag": "Philippines", "url": ES01.format("PH2"), "dir": "philippines", "cc": "ph", "trim": True,
     "names": r"^(One Sports HD|One Sports\+|Premier Sports 2|SPOTV HD|SPOTV 2 HD|Tap Sports|NBA TV Philippines|RPTV HD)$",
     "rename": {"One Sports HD": "One Sports", "SPOTV HD": "SPOTV PH", "SPOTV 2 HD": "SPOTV 2 PH", "RPTV HD": "RPTV", "Premier Sports 2": "Premier Sports 2 PH"},
     "general": {"RPTV"}},
    {"tag": "Singapore more", "url": ES01.format("SG1"), "dir": "singapore", "cc": "sg", "trim": True,
     "names": r"^(Hub Premier [4-6]|SPOTV \(HD\)|SPOTV 2 \(HD\)|Premier Sports|beIN SPORTS \d.*)$",
     "rename": {"SPOTV (HD)": "SPOTV SG", "SPOTV 2 (HD)": "SPOTV 2 SG", "Premier Sports": "Premier Sports SG"}, "rename_re": [(r"^beIN SPORTS (\d).*$", r"beIN Sports \1 SG")]},
    {"tag": "Malaysia more", "url": IEPG.format("my"), "dir": "malaysia", "cc": "my", "trim": True, "strip": r"^MY - ",
     "names": r"^(Astro Premier League [45]|Astro Cricket|Astro Badminton|Astro Golf|Astro Sports|SPOTV.*)$", "rename_re": [(r"^(SPOTV.*)$", r"\1 MY")]},
    {"tag": "Mongolia", "url": ES01.format("MN1"), "dir": "world-asia", "cc": "mn", "trim": True,
     "names": r"^PSN[1-5]$", "rename_re": [(r"^PSN(\d)$", r"Premier Sports Network \1 MN")]},
    # --- Middle East and Africa
    {"tag": "Middle East more", "url": IEPG.format("qa"), "dir": "world-middle-east", "cc": "mena", "trim": True, "strip": r"^QA - ",
     "names": r"^(beIN SPORTS [689]|beIN SPORTS MAX ([789]|10)|beIN SPORTS NEWS|beIN SPORTS Global|beIN 4K|beIN SPORTS XTRA [1-9]|Al Kass [3-7])$",
     "rename": {"beIN SPORTS NEWS": "beIN Sports News MENA", "beIN SPORTS Global": "beIN Sports Global MENA", "beIN 4K": "beIN 4K MENA"},
     "rename_re": [(r"^beIN SPORTS (XTRA \d|MAX \d+|\d)$", r"beIN Sports \1 MENA"), (r"^Al Kass (\d)$", r"Alkass \1")],
     "logos": {}, "fallback": "world-middle-east/bein-sports-mea.png"},
    {"tag": "Saudi Arabia", "url": IEPG.format("sa"), "dir": "world-middle-east", "cc": "sa", "trim": True, "strip": r"^SA - ",
     "names": r"^KSA Sports 1$"},
    {"tag": "West Africa", "url": IEPG.format("ng"), "dir": "world-africa", "cc": "ng", "trim": True, "strip": r"^NG - ",
     "names": r"^(Canal\+ Sport [1-3]|Sporty TV Nigeria)$", "rename_re": [(r"^(Canal\+ Sport \d)$", r"\1 Africa")]},
    {"tag": "East Africa", "url": IEPG.format("ke"), "dir": "world-africa", "cc": "ke", "trim": True, "strip": r"^KE - ",
     "names": r"^(Sporty TV Africa|SuperSport Swahili)$", "fallback": "south-africa/supersport-za.png"},
    # --- Latin America and the Caribbean
    {"tag": "Argentina more", "url": IEPG.format("ar"), "dir": "argentina", "cc": "ar", "trim": True, "strip": r"^AR - ",
     "names": r"^(ESPN2 Argentina|ESPN [456]|ESPN Premium Argentina|FOX Sports( [23])?|TNT Sports Premium|TyC Sports 2|TV Pública)$",
     "rename": {"ESPN2 Argentina": "ESPN 2 Argentina", "ESPN Premium Argentina": "ESPN Premium Argentina", "TNT Sports Premium": "TNT Sports Argentina"},
     "rename_re": [(r"^(ESPN \d)$", r"\1 Argentina"), (r"^FOX Sports( \d)?$", r"Fox Sports\1 Argentina")], "general": {"TV Pública"}},
    {"tag": "South America", "url": ES01.format("DIRECTVSPORTS1"), "dir": "argentina", "cc": "ar", "trim": True,
     "names": r"^(DSPORTS \(ARG\)|DSPORTS \+ HD|DSPORTS 2 HD|DSports Motor)$",
     "rename": {"DSPORTS (ARG)": "DSports", "DSPORTS + HD": "DSports+", "DSPORTS 2 HD": "DSports 2"}},
    {"tag": "Brazil more", "url": IEPG.format("br"), "dir": "brazil", "cc": "br", "trim": True, "strip": r"^BR - ",
     "names": r"^(Globo São Paulo|SBT São Paulo|TNT|ESPN [56]|Premiere [2-7]|Band São Paulo|Band)$",
     "rename": {"Globo São Paulo": "Globo", "SBT São Paulo": "SBT", "TNT": "TNT BR", "Band São Paulo": "Band"}, "rename_re": [(r"^(ESPN \d)$", r"\1 BR")],
     "general": {"Globo", "SBT", "TNT BR", "Band"}},
    {"tag": "Chile", "url": IEPG.format("cl"), "dir": "chile", "cc": "cl", "trim": True, "strip": r"^CL - ",
     "names": r"^(ESPN( [2-7])?|TNT Sports Premium)$", "rename": {"ESPN": "ESPN Chile", "TNT Sports Premium": "TNT Sports Chile"},
     "rename_re": [(r"^(ESPN \d)$", r"\1 Chile")]},
    {"tag": "Colombia", "url": ES01.format("CO1"), "dir": "world-latin-america", "cc": "co", "trim": True,
     "names": r"^(ESPN( [2-7])?( HD)?|Win Sports\+?|RCN)$", "rename": {"RCN": "Canal RCN"},
     "rename_re": [(r"^ESPN( \d)?( HD)?$", r"ESPN\1 Colombia")], "general": {"Canal RCN"}, "icons": "co"},
    {"tag": "Colombia more", "url": IEPG.format("co"), "dir": "world-latin-america", "cc": "co", "trim": True, "strip": r"^CO - ",
     "names": r"^Caracol$", "rename": {"Caracol": "Caracol TV"}, "general_re": r"."},
    {"tag": "Peru", "url": IEPG.format("pe"), "dir": "world-latin-america", "cc": "pe", "trim": True, "strip": r"^PE - ",
     "names": r"^(ESPN( [2-7])?|FOX Sports( [23])?|GOL PERU)$", "rename": {"GOL PERU": "GOLPERU"},
     "rename_re": [(r"^ESPN( \d)?$", r"ESPN\1 Perú"), (r"^FOX Sports( \d)?$", r"Fox Sports\1 Perú")]},
    {"tag": "Ecuador", "url": ES01.format("EC1"), "dir": "world-latin-america", "cc": "ec", "trim": True,
     "names": r"^Canal ESPN( [234])? \(Ecuador\)$", "rename_re": [(r"^Canal ESPN( \d)? \(Ecuador\)$", r"ESPN\1 Ecuador")]},
    {"tag": "Paraguay", "url": IEPG.format("py"), "dir": "world-latin-america", "cc": "py", "trim": True, "strip": r"^PY - ",
     "names": r"^(Tigo Sports|ESPN( [234])?)$", "rename_re": [(r"^ESPN( \d)?$", r"ESPN\1 Paraguay")]},
    {"tag": "Uruguay", "url": ES01.format("UY1"), "dir": "world-latin-america", "cc": "uy", "trim": True, "strip": r"^\[\w+\] ",
     "names": r"^(VTV PLUS|ESPN HD|ESPN [2-7] HD)$", "icons": "uy", "rename": {"VTV PLUS": "VTV+ Uruguay"}, "rename_re": [(r"^ESPN( \d)? HD$", r"ESPN\1 Uruguay")]},
    {"tag": "Central America", "url": ES01.format("CR1"), "dir": "costa-rica", "cc": "cr", "trim": True,
     "names": r"^Canal ESPN( [2-6])? \(Costa Rica\)$", "rename_re": [(r"^Canal ESPN( \d)? \(Costa Rica\)$", r"ESPN\1 Centroamérica")]},
    {"tag": "Mexico more", "url": IEPG.format("mx"), "dir": "mexico", "cc": "mx", "trim": True, "strip": r"^MX - ",
     "names": r"^(ESPN [234]|FOX Sports( [23])?|TUDN|Azteca 7|Azteca Deportes|Canal 5|Nu9ve)$",
     "rename": {"TUDN": "TUDN México", "Canal 5": "Canal 5 MX"},
     "rename_re": [(r"^(ESPN \d)$", r"\1 México"), (r"^FOX Sports( \d)?$", r"Fox Sports\1 México")], "general": {"Azteca 7", "Canal 5 MX", "Nu9ve"}},
    {"tag": "Caribbean", "url": IEPG.format("jm"), "dir": "caribbean", "cc": "jm", "trim": True, "strip": r"^JM - ",
     "names": r"^(SportsMax TV|SportsMax 2|SportsMax\+|SportsMax Racing|Flow Sports|TVJ Sports|ESPN Caribbean|ESPN 2)$",
     "rename": {"SportsMax TV": "SportsMax", "ESPN 2": "ESPN 2 Caribbean"}},
]


# Logos that neither the catalogue nor the guide sources have right (addresses from the iptv-org logo list).
IMGUR = "https://i.imgur.com/"
WIKIA = "https://static.wikia.nocookie.net/logopedia/images/"
LOGO_LINKS = {
    "Main Event UFC": IMGUR + "uO7usc5.png", "Star Sports Khel": "https://dtil.tmsimg.com/assets/s143809_ld_h15_ab.png?lock=720x540",
    "Sportdigital1+": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3e/Sportdigital1%2B_Logo_2025.svg/960px-Sportdigital1%2B_Logo_2025.svg.png",
    "Sportska TV": IMGUR + "TbLLi8j.png", "GAORA Sports": IMGUR + "UgKRfuw.png", "KBS N Sports": IMGUR + "xZ2s9eY.png",
    "MBC Sports+": WIKIA + "8/84/Mbcsports_logo2.svg/revision/latest/scale-to-width-down/512", "tvN Sports": IMGUR + "NUKYwPr.png",
    "SBS Sports": IMGUR + "L2SdLkb.png", "PPTV": IMGUR + "GZhuLxL.png", "VTV+ Uruguay": IMGUR + "HndFaFP.png",
    "True Sport 1": IMGUR + "JGXzw5v.png", "True Sport 2": IMGUR + "l11xhF2.png", "True Sport 3": IMGUR + "rsAqjtw.png",
    "True Sport 4": IMGUR + "WxAQArO.png", "True Sport 5": IMGUR + "XlIQTJR.png", "True Sport 7": IMGUR + "bW79Nal.png",
    "True Tennis": IMGUR + "Zu72OYA.png", "CANAL+ Sport 3 CZ": WIKIA + "4/4c/CANAL%2B_SPORT_3.svg/revision/latest/scale-to-width-down/512",
    "CANAL+ Sport CZ": WIKIA + "2/25/Canal%2B_Sport_2023.svg/revision/latest/scale-to-width-down/512",
    "Premier Sports SG": IMGUR + "8V6xddy.png", "Premier Sports Asia": IMGUR + "8V6xddy.png", "Premier Sports 1 MN": IMGUR + "t5qCejI.png",
    "Premier Sports Network 1 MN": IMGUR + "t5qCejI.png", "Premier Sports Network 2 MN": IMGUR + "eMNWhDq.png",
    "Premier Sports Network 3 MN": IMGUR + "KSBrV8Q.png", "Premier Sports Network 4 MN": IMGUR + "XHBJ7UB.png",
    "Premier Sports Network 5 MN": IMGUR + "LkIe9gR.png", "Sporty TV Africa": IMGUR + "OwXiKMH.jpeg", "Sporty TV Nigeria": IMGUR + "OwXiKMH.jpeg",
    "Sportcast Tennis TW": "https://www.sportcast.com.tw/images/logo.png",
    "TNT Sports Ultimate": IMGUR + "fAyvqdH.png",
    "CANAL+ Sport 4 SK": WIKIA + "8/82/CANAL%2B_SPORT_4.svg/revision/latest/scale-to-width-down/512",
    "CANAL+ Sport 5 SK": WIKIA + "3/39/CANAL%2B_SPORT_5.svg/revision/latest/scale-to-width-down/512",
    "CANAL+ Sport 6 SK": WIKIA + "3/3b/Canal%2B_Sport_6.svg/revision/latest/scale-to-width-down/512",
    "CANAL+ Sport 7 SK": WIKIA + "0/03/Canal%2B_Sport_7.svg/revision/latest/scale-to-width-down/512",
    "CANAL+ Sport 8 SK": WIKIA + "6/64/Canal%2B_Sport_8.svg/revision/latest/scale-to-width-down/512",
}
FANDUEL = "https://upload.wikimedia.org/wikipedia/commons/thumb/9/94/FanDuel_Sports_Network_logo.svg/960px-FanDuel_Sports_Network_logo.svg.png"


def linked_logo(name):
    """The address of a listed logo: as a plain PNG through the image relay where the site allows that."""
    from urllib.parse import quote
    link = FANDUEL if name.startswith("Fanduel Sports Network") else LOGO_LINKS.get(name)
    if link and link.startswith(IMGUR):  # imgur turns the relay away, and loads directly
        return link
    return link and f"https://wsrv.nl/?url={quote(link.split('://', 1)[1], safe='')}&w=400&output=png&filename=logo.png"


def brand_logo(name, index):
    return next((path for pattern, path in BRANDS if re.match(pattern, name) and path in index), None)


def icon_key(name):
    """A channel name reduced to its letters and digits, to compare names between two guides."""
    name = re.sub(r"\[[^\]]*\]|\([^)]*\)|\b(HD|TV)\b", "", name, flags=re.I)
    return re.sub(r"[\W_]+", "", re.sub(r"^[A-Z]{2} - ", "", name).lower())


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
    "RTL Lëtzebuerg": "luxembourg/rtl-letzebuerg-lu.png", "RTL Zwee": "luxembourg/rtl-zwee-lu.png",
    "JOJ Šport": "slovakia/joj-sport-sk.png", "JOJ Šport 2": "slovakia/joj-sport-2-sk.png",
    "Eurosport 1 TR": "germany/eurosport-1-de.png", "Eurosport 2 TR": "germany/eurosport-2-de.png",
}
BRANDS = [  # last resort: the brand's own logo
    (r"^ESPN\b", "world-latin-america/espn-lam.png"), (r"^SPOTV ?2", "philippines/spotv2-ph.png"), (r"^SPOTV", "philippines/spotv-ph.png"),
    (r"^CANAL\+ Extra .* PL$", "poland/canal-plus-sport-pl.png"), (r"^CANAL\+ Sport .*CZ$", "czech-republic/canal-plus-sport-2-cz.png"),
    (r"^Match TV$", "russia/match-tv-ru.png"), (r"^Premier Sports", "united-kingdom/premier-sports-1-uk.png"),
    (r"^Sky Sport CH", "germany/sky-sport/sky-sport-de.png"), (r"^Prima Sport CZ", "czech-republic/prima-cz.png"), (r"^CTV Speed", "canada/ctv-ca.png"),
    (r"^TyC Sports", "argentina/tyc-sports-ar.png"), (r"^Sportklub PL$", "croatia/sportklub-hr.png"),
    (r"^PULS 4", "austria/puls4-at.png"), (r"^Eurosport 1", "germany/eurosport-1-de.png"), (r"^Eurosport 2", "germany/eurosport-2-de.png"), (r"^MLB Strike", "united-states/mlb-network-strike-zone-us.png"),
]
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


def is_general(name, src):
    """True for a channel that is not all sport."""
    return name in src.get("general", ()) or bool(src.get("general_re") and re.search(src["general_re"], name))


def logo_for(name, src, index):
    """The logo file for a channel: a set one, a pattern, the catalogue entry of the same name in that
    country, or failing that the brand's logo (beIN Sports 3 -> beIN Sports)."""
    choice = src.get("logos", {}).get(name) or ANY_COUNTRY.get(name)
    name = re.sub(r" [A-Z]{2}$", "", name) if not choice else name  # "ANT1 GR" is "ANT1" in the catalogue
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
