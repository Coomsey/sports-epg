#!/usr/bin/env python3
"""Makes playlist.json: which guide channel each sports channel of the owner's playlist belongs to.

    python3 match_playlist.py streams.json known_ids.json

streams.json is the playlist's channel list (player_api.php ... &action=get_live_streams: names, guide ids and
groups, no login). channels.json comes from the last guide build. known_ids.json lists the guide ids that may
already be mapped by hand in the player app and so must stay as they are. Only channel names and guide ids are
written to playlist.json, because the guide is public."""
import collections, difflib, json, re, sys, unicodedata

with open(sys.argv[1], encoding="utf-8") as f:
    R = [{"name": " ".join((r.get("name") or "").split()), "epg": r.get("epg") or r.get("epg_channel_id") or "",
          "cat": str(r.get("cat") or r.get("category_id") or "")} for r in json.load(f)]
with open("channels.json", encoding="utf-8") as f:
    G = json.load(f)
with open(sys.argv[2], encoding="utf-8") as f:
    KNOWN = set(json.load(f))
PRE={'UK':'uk','ENG':'uk','EPL':'uk','EN':'uk','USA':'us','US':'us','SP':'us','NFL':'us','FR':'fr','CAFR':'ca','CA':'ca','CAN':'ca','NA':'us','DE':'de','AU':'au','IT':'it','ES':'es','PT':'pt','NL':'nl','BE':'be','SW':'ch','CH':'ch',
 'PL':'pl','GR':'gr','CY':'cy','CZ':'cz','SK':'sk','ALB':'al','RO':'ro','RS':'rs','CR':'hr','HR':'hr','BA':'ba','SI':'si','MK':'mk','MNG':'me','BG':'bg','HU':'hu','RUS':'ru','LT':'lt','LV':'lv','EE':'lt','UA':'ua','SE':'se','DK':'dk','NOR':'no','NO':'no','FIN':'fi','FI':'fi','ISL':'is',
 'MT':'mt','IE':'ie','NZ':'nz','BR':'br','IN':'in','SPORTS':'in','PSL':'pk','PAK':'pk','PK':'pk','TR':'tr','IS':'il','LAT':'latam','PE':'pe','VIP':'za','AF':'africa','AZ':'ke','NIG':'ng','GHA':'gh','VN':'vn','HK':'hk','PH':'ph','KR':'kr','MY':'my','TH':'th','JP':'jp','ID':'id','SG':'sg','AR':'mena','AE':'ae','QA':'mena','GE':'ge','ARM':'am','CAR':'jm','EG':'mena','KW':'mena','MA':'mena','TN':'mena','SA':'sa','KZ':'kz','F1':'uk','8K':'mena','4K':'4k','IR':'x','OSN':'mena','KU':'x','CAS':'x'}
CAT={'808':'at','1316':'mx','1320':'co','1315':'ar','1319':'cl','1578':'cl','1317':'ec','1325':'pe','1326':'uy','1327':'cr','831':'latam','1321':'cr','1322':'cr','1164':'mena','1478':'mena','1533':'mena','789':'mena','1433':'mena','1425':'mena','1397':'mena','1488':'mena','1014':'in','950':'us','1052':'x','1443':'x','821':'al','1286':'us','1192':'rs','1366':'uk','816':'au','1169':'nz','949':'us','1055':'us','1056':'us','861':'za','1580':'4k','948':'ca','947':'ca','820':'cz','1293':'cy','1295':'cy'}
ALLOW={'4k':['uk','us','fr','ca','es','de','it','au'],'uk':['uk','ie','za'],'us':['us','ca'],'ca':['ca','us'],'ie':['ie','uk'],'at':['at','de'],'de':['de'],'ch':['ch','de','fr','it'],'be':['be','nl','fr'],'cz':['cz','sk'],'sk':['sk','cz'],'rs':['rs','hr','ba','si'],'hr':['hr','rs'],'ba':['ba','rs','hr'],'si':['si','hr','rs'],'mk':['rs','hr'],'me':['rs','hr'],
 'mena':['mena','ae','sa','fr'],'ae':['ae','mena'],'sa':['sa','mena'],'latam':['mx','ar','co','cl','pe','cr','uy','ec','py'],'africa':['ng','ke','za'],'za':['za','ng','ke'],'ng':['ng','za','ke'],'ke':['ke','za','ng'],'gh':['ng','ke','za'],'pk':['pk','in','uk','us'],'in':['in','uk'],'cy':['cy','gr'],'gr':['gr','cy'],'lt':['lt','lv'],'lv':['lv','lt'],'nz':['nz','au'],'au':['au'],'my':['my','sg'],'sg':['sg','my'],'ru':['ua','kz'],'ua':['ua'],'ge':['ge','ua'],'am':['am'],'jm':['jm','us'],'fr':['fr','ch','be'],'is':['is'],'mt':['mt','it'],
 'mx':['mx','cr'],'ar':['ar'],'co':['co'],'cl':['cl'],'pe':['pe'],'uy':['uy','ar'],'cr':['cr'],'ec':['ec','co']}
QUAL=re.compile(r"\b(U?F?HD\+?|FHD|UHD|[48]K\+?|SD|LQ|HEVC|H\.?26[45]|RAW|HDR|VIP|BK|BACK ?UP|LOW BW|50 ?FPS|60 ?FPS|720P?|1080P?|3840P|2160P|HQ|DOLBY|AMZ|PPPV|◉|MULTI|SAT)\b",re.I)
def clean(n):
    n=unicodedata.normalize('NFKC',n); n=''.join(c for c in unicodedata.normalize('NFKD',n) if not unicodedata.combining(c))
    n=re.sub(r"\[[^\]]*\]|\([^)]*\)|[◉•*⁽⁾]"," ",n); n=n.replace('⁄','/')
    n=re.sub(r"\b[48]K\+|\bUHD/4K\b|\bHD/UHD\b"," ",n); n=QUAL.sub(' ',n); return ' '.join(n.split())
def key(n):
    n=re.sub(r"(?i)\bbein sports?\s*(\d)\s*(uhd8k|guhd)","BEIN SPORTS \\1",n)
    n=clean(n).lower().replace('+',' plus ').replace('&',' and ')
    n=n.replace("sports","sport"); n=re.sub(r"\b(480|ultra|eon|guhd|uhd8k|low|nba only|full|na|bar|extra low)\b$","",n.strip()).strip(); n=re.sub(r"\bdazn bar\b","dazn",n); n=re.sub(r"\b(main event)s\b",r"\1",n)
    n=re.sub(r"(sky sport|supersport|super sport|canal plus|now sport) pl\b",r"\1 premier league",n); n=re.sub(r"premiere league","premier league",n)
    n=re.sub(r"\bm\. ?","m plus ",n); n=re.sub(r"movistar plus|movistar","m plus",n); n=re.sub(r"\bla liga\b","laliga",n)
    return re.sub(r"[^a-z0-9\u0370-\u03ff\u0400-\u04ff\u4e00-\u9fff]+","",n)
SUF=re.compile(r" (AU|US|UK|IE|CA|NZ|FR|DE|AT|IT|PT|ES|BE|NL|LU|CH|DK|NO|FI|SE|LV|LT|EE|PL|CZ|SK|HU|RO|BG|RS|HR|SI|BA|AL|GR|CY|TR|IL|GE|IN|HK|TW|KR|ID|TH|VN|PH|SG|MY|MN|BR|MX|SA|MENA|Africa|Baltics|Argentina|Chile|Colombia|Perú|Ecuador|Paraguay|Uruguay|Centroamérica|México|Caribbean|Nigeria|Suomi|Premium SI)$")
bare=lambda n: n if n=='SuperSport Africa' else SUF.sub('',n)
AU=re.compile(r" (Melbourne|Sydney|Brisbane|Perth|Adelaide)$")
idx=collections.defaultdict(dict)
def add(cc,k,cid):
    if k and k not in idx[cc]: idx[cc][k]=cid
name={c:n for c,n,_ in G}; country={c:cc for c,_,cc in G}
for cid,n,cc in G: add(cc,key(n),cid)
for cid,n,cc in G:
    b=bare(n)
    if cc=='au' and AU.search(n): add(cc,key(AU.sub('',n)),cid)
    add(cc,key(b),cid); 
for cid,n,cc in G:
    k=key(bare(n))
    if re.search(r'[a-z]1$',k): add(cc,k[:-1],cid)
    elif not re.search(r'\d$',k) and k+'2' in {key(bare(m)) for _,m,c in G if c==cc}: add(cc,k+'1',cid)
_A={
 'uk':{'Sky Sports Arena':'Sky Sports+','Sky Sports Darts':'Sky Sports F1','TNT Sports ESPN':'TNT Sports 4','TNT Sport Ultimate':'TNT Sports Ultimate','Viaplay Sport 1':'Premier Sports 1','Viaplay Sport 2':'Premier Sports 2',
   'Racing UK':'Racing TV','Premier Sport LaLiga TV':'LaLiga TV','BBC 1':'BBC One','BBC 2':'BBC Two','BBC 3':'BBC Three','ITV 1':'ITV1','ITV 4':'ITV4','Sky Sports Cricket 1':'Sky Sports Cricket','BT Box Office':'TNT Sports Box Office'},
 'za':{'SuperSport Liga':'SuperSport La Liga','SuperSport LaLiga':'SuperSport La Liga'},
 'us':{'NBC Sports':'NBC Sport Network','CBS Sports':'CBS Sports Network','AT&T SportsNet Pittsburgh':'Sportsnet Pittsburgh','AT&T SportsNet Southwest':'Space City Home Network','Fox Sports 1 USA':'FOX Sports 1','Fox Sports 2 USA':'FOX Sports 2',
   'Fox Sports Mid West':'Fanduel Sports Network Midwest','Fox Sports Wisconsin':'Fanduel Sports Network Wisconsin','CBS Sports Golazo':'CBS Sports Golazo Network','Sportsnet LA Dodgers':'Spectrum SportsNet LA','Sportsnet LA Lakers':'Spectrum SportsNet',
   'Sportsnet New York':'SNY','Tennis':'Tennis Channel','ROOT Sports':'ROOT Sports Northwest','Willow Cricket':'Willow','Willow Cricket Extra':'Willow Xtra','Detroit Sportsnet':'Fanduel Sports Network Detroit','CSN Boston':'NBC Sports Boston','CSN California':'NBC Sports California',
   'CSN Chicago':'Chicago Sports Network','CSN Washington':'Monumental Sports Network','NBCS Washington':'Monumental Sports Network','CSN Philadelphia':'NBC Sports Philadelphia','CSN Bay Area':'NBC Sports Bay Area','NBCS Network':'NBC Sport Network','ESPN (ACCN)':'Accn Espn','ACC Network':'Accn Espn',
   'NBC Golf':'Golf Channel','Fox Sports 1':'FOX Sports 1','ABC East':'ABC US','ABC':'ABC US','NBC East':'NBC','CBS East':'CBS','FOX East':'FOX US','Telemundo (East)':'Telemundo','Univision Network':'Univision','NFL Red Zone':'NFL Redzone','TBS':'TBS East','TBS East':'TBS East','BeIN Sports N':'beIN Sports en Español US',
   'BeIN Sports Xtra N':'beIN Sports en Español US','ESPN U':'ESPNU','ESPN News':'ESPN News','ESPN':'ESPN','ESPN 1':'ESPN','ESPN 2':'ESPN 2 US','Universo':'NBC Universo','MSG':'MSG Network','NESN Plus':'NESN+','Fox Deportes':'Fox Sports Deportes','Altitude Sports':'Altitude Sports','Big Ten Network':'Big Ten Network','USA Network':'USA Network'},
 'it':{'Sky Super Tennis':'SuperTennis','DAZN Channel':'DAZN 1 IT','DAZN':'DAZN 1 IT','Italia 1':'Italia 1','TV 8':'TV8 IT','20':'20 Mediaset',**{f'Sky Calcio {k}':f'Sky Sport 25{k} IT' for k in range(1,7)}},
 'fr':{'Sports en France':'Sport en France FR','RMC Sport 3 Live':'RMC Sport Live 3','RMC Sport 4 Live':'RMC Sport Live 4',**{f'beIN Sports {k} {e}':f'beIN Sports {k} FR' for k in (1,2,3) for e in ('France','FR')},**{f'beIN Sports French {k}':f'beIN Sports {k} FR' for k in (1,2,3)},'Canal+ 360':'CANAL+ SPORT 360 FR','Infosport':'infosport+','L\'Equipe':"L'Équipe",'L\'Equipe Sport':"L'Équipe",'Equipe 21':"L'Équipe",'L\'Equipe 21':"L'Équipe",'DAZN':'DAZN 1 FR','Ligue1 +':'Ligue 1+',**{f'Ligue1 + {k}':f'Ligue 1+ {k}' for k in range(2,11)},'Ligue1 + 1':'Ligue 1+'},
 'ch':{'Canal+ PL':'CANAL+ Premier League','Mysports':'mySports One','My Sports 1':'mySports One'},
 'es':{'LaLiga Hypermotion TV':'LaLiga TV Hypermotion','LaLiga Hypermotion':'LaLiga TV Hypermotion','LaLiga Hypermotion TV 2':'LaLiga TV Hypermotion 2','DAZN Formula1':'DAZN F1','DAZN Formula 1':'DAZN F1','GOL':'GOL PLAY','#Vamos':'M+ Vamos','Vamos':'M+ Vamos','M. Vamos':'M+ Vamos','TDP':'Teledeporte','Esport 3 Catalunya':'Esport 3','M. LaLiga 1':'M+ LaLiga','M. Deportes 1':'M+ Deportes','M. Liga de Campeones 1':'M+ Liga de Campeones'},
 'de':{'Sky Bundesliga 1':'Sky Sport Bundesliga DE','Sky Bundesliga':'Sky Sport Bundesliga DE','Sky Sport Bundesliga 1':'Sky Sport Bundesliga DE','Sky Sport Austria 1':'Sky Sport Austria DE','ARD':'Das Erste','Sport 1':'SPORT1 DE','Sport 1+':'SPORT1+ DE','Sky Sports F1':'Sky Sport F1 DE','Sportdigital':'Sportdigital Fussball','Nitro':'RTL NITRO','RTL Nitro':'RTL NITRO'},
 'at':{'Sky Sport Austria 1':'Sky Sport Austria DE','ORF Sport +':'ORF Sport+'},
 'nl':{'ESPN 1':'ESPN NL','Viaplay':'Viaplay TV NL','Ziggo Sport':'Ziggo Sport 1'},
 'be':{'Eleven Pro Leagues 1':'DAZN Pro League 1 BE','Eleven Pro League 1':'DAZN Pro League 1 BE','Eleven Pro Leagues 2':'DAZN Pro League 2 BE','VRT Een':'VRT 1','Een':'VRT 1','Canvas':'VRT Canvas','VTM2':'VTM 2'},
 'tr':{'TRT Sport':'TRT Spor','A Sport':'A Spor','beIN Sports Haber':'beIN Sports Haber TR','TV 8':'TV8 TR'},
 'gr':{'Nova Sports 1 League':'Novasports League 1','Nova Sports 2 League':'Novasports League 2',**{f'Magenta Sport {k}':f'Cosmote Sport {k}' for k in range(1,10)},'Mega':'MEGA GR','Open':'OPEN GR','Open TV':'OPEN GR','Ant1':'ANT1 GR'},
 'cy':{**{f'Cyta Sport {k}':f'Cytavision Sports {k}' for k in range(1,9)},'Omega':'Omega TV CY'},
 'mena':{**{f'beIN Sports {k} Xtra':f'beIN Sports XTRA {k} MENA' for k in range(1,10)},**{f'beIN Sports {k} Xstra':f'beIN Sports XTRA {k} MENA' for k in range(1,10)},**{f'beIN Sports {k} {e}':f'beIN Sports English {k} MENA' for k in (1,2) for e in ('English','EN')},**{f'beIN Sports {e} {k}':f'beIN Sports English {k} MENA' for k in (1,2) for e in ('English','EN')},
   'beIN Sports AR 4K':'beIN 4K MENA','beIN Sports AR':'beIN 4K MENA','beIN Sports News':'beIN Sports News MENA','Alkass 1':'Alkass One','Alkass 2':'Alkass Two','Al Kass 1':'Alkass One','Al Kass 2':'Alkass Two'},
 'ae':{'Abu Dhabi Sport 1':'Abu Dhabi Sports 1'},
 'fr2':{},
 'rs':{**{f'Arena Sport {k} Premium':f'Arena Premium {k} RS' for k in range(1,6)},**{f'Arena Sport Premium {k}':f'Arena Premium {k} RS' for k in range(1,6)}},
 'si':{'Sport TV 1':'Šport TV 1','Sport TV 2':'Šport TV 2'},
 'hr':{**{f'SK {k}':f'Sport Klub {k} HR' for k in range(1,13)},'Sport Klub':'Sport Klub 1 HR'},
 'ua':{**{f'Match! Futbol {k}':f'Match! Football {k}' for k in (1,2,3)},**{f'Match Futbol {k}':f'Match! Football {k}' for k in (1,2,3)}},
 'ro':{**{f'Look Sport {k}':f'Prima Sport {k}' for k in range(1,5)},'Look Sport':'Prima Sport 1','Look Sport +':'Prima Sport 2','Antena 1':'Antena 1 RO'},
 'al':{**{f'Super Sport {k}':f'SuperSport {k} AL' for k in range(1,8)}},
 'in':{'Star Sports Tamil':'Star Sports 1 Tamil','Star Sports 1 English':'Star Sports 1','Star Sports Hindi 1':'Star Sports 1 Hindi','Sony Six':'Sony Ten 5',**{f'Ten {k}':f'Sony Ten {k}' for k in range(1,6)}},
 'jm':{'ESPN':'ESPN Caribbean','ESPN 2':'ESPN 2 Caribbean','Flowsports':'Flow Sports'},
 'ar':{'DirecTV Sports 1':'DSports','DirecTV Sports 2':'DSports 2','DirecTV Sports':'DSports','Direct TV Sports 1':'DSports','Direct TV Sports 2':'DSports 2','TyC':'TyC Sports','Fox Sports Premium':'Fox Sports Argentina','TNT Sports':'TNT Sports Argentina'},
 'mx':{'ESPN':'ESPN México','Fox Sports 1':'Fox Sports México','Claro-Fox Sports 3 MX':'Fox Sports 3 México'},
 'br':{'ESPN Brasil':'ESPN BR','Premiere 1':'Premiere Clubes'},
 'au':{'Fox Sports 501':'Fox Cricket','Fox Sports 502':'Fox League','Fox Sports 504':'Fox Footy','Racing':'Racing.com','Racing.com Melbourne':'Racing.com','Racing.com National':'Racing.com','Racing.com Perth':'Racing.com',
   **{f'ABC {c}':f'ABC TV {c}' for c in ('Melbourne','Sydney','Brisbane','Perth')},'ABC News Sydney':'ABC NEWS','ABC Kids National':'ABC Kids','ABC Kids Perth':'ABC Kids','ABC ME Melbourne':'ABC Entertains','ABC ME National':'ABC Entertains','ABC Comedy Melbourne':'ABC Family',
   **{f'Channel 7 {c}':f'Seven {c}' for c in ('Melbourne','Sydney','Brisbane','Perth')},**{f'SBS {c}':'SBS' for c in ('Melbourne','Sydney','Brisbane','Perth')},**{f'SBS Viceland {c}':'SBS2' for c in ('Melbourne','Sydney','National','Perth')},**{f'SBS Food {c}':'SBS Food' for c in ('Melbourne','National','Perth')},**{f'SBS World Movies {c}':'SBS World Movies' for c in ('National','Perth')},
   'Redbull TV (NZ)':'Redbull TV','Redbull TV Melbourne':'Redbull TV','Redbull TV National':'Redbull TV','Redbull TV Perth':'Redbull TV','Al Jazeera (NZ)':'Al Jazeera'},
 'nz':{'Sky Sport 10 Select':'Sky Sport Select','Three':'Three NZ'},
 'no':{'TV2 Sport 1':'TV 2 Sport 1 NO','TV2 Sport 2':'TV 2 Sport 2 NO','TV2 Sport Premium 1':'TV 2 Sport Premium NO','Viasport 1':'V Sport 1 NO','Viasport 2':'V Sport 2 NO','Viasport 3':'V Sport 3 NO','Viasport Plus':'V Sport+ NO','Viasat Golf':'V Sport golf NO','Viasat Sport Ultra':'V Sport ultra NO','Eurosport 1':'Eurosport 1 NO'},
 'dk':{'Viasat Golf':'V Sport Golf DK','Viasat Sport Ultra':'V Sport Ultra DK'},
 'fi':{'Viasat Sport 1 Suomi':'V Sport 1 Suomi','Viasat Sport 2 Suomi':'V Sport 2 Suomi','C More Sport 1':'MTV Urheilu 1','C More Sport 2':'MTV Urheilu 2'},
 'lt':{'Sport 1 Baltic':'Sport 1 LT'},'pk':{'A Sport':'A Sports'},
 'pl':{'Eleven Sport 1':'Eleven Sports 1 PL'},
}
FOUR_K={'tntultimate':'TNT Sports Ultimate','tntsport':'TNT Sports Ultimate','skysport':'Sky Sports Ultra HD 1','skysport1':'Sky Sports Ultra HD 1','skysport2':'Sky Sports Ultra HD 2'}
ALIAS={}; _bad=[]
_byname={(cc,n):cid for cid,n,cc in G}
for cc,d in _A.items():
    for a,b in d.items():
        hit=[c for c in {x for *_,x in G} if (c,b) in _byname]
        if not hit: _bad.append((cc,b)); continue
        tgt=cc if cc in hit else hit[0]
        kk='@'+_byname[(tgt,b)]; idx[cc][kk]=_byname[(tgt,b)]; ALIAS[(cc,key(a))]=kk
print('nicknames without a channel here:',_bad)
def parse(r):
    n=unicodedata.normalize('NFKC',r['name'])
    if re.match(r'^\W*[#=\-]{3,}',n) or re.search(r'NO EVENT|EXCLUSIVE|\bPPV\b|\bENDED\b',n): return None
    n=re.sub(r'^CA-BK-\s*(TSN)?\s*',lambda k:'CA - '+(k.group(1)+' ' if k.group(1) else ''),n)
    m=re.match(r'^\W*([A-Z0-9]{2,6})\W*\s*[|\-:]\s*(.+)$',n)
    pre=m.group(1) if m else None
    body=m.group(2) if m and pre in PRE else n
    inner=re.match(r'^(RS|HR|SI|BA|MXC|AMP)\s*[|\-:]\s*(.+)$',body)
    cc=CAT.get(r['cat']) or (PRE.get(pre) if m else None)
    if pre=='AU' and r['cat']=='808': cc='at'
    if inner: body=inner.group(2); cc={'RS':'rs','HR':'hr','SI':'si','BA':'ba','MXC':'mx','AMP':'jm'}[inner.group(1)]
    if pre=='8K' or (pre=='AR' and cc is None): cc='mena'
    return cc,body
def find(cc,body):
    k=key(body)
    if not k: return None
    if cc=='4k' and k in FOUR_K: return next((c for c,n,_ in G if n==FOUR_K[k]),None)
    for c in ALLOW.get(cc,[cc] if cc else []):
        for kk in (ALIAS.get((c,k)),ALIAS.get((None,k)),k):
            if kk and kk in idx[c]: return idx[c][kk]
        k2=re.sub(r'(live|tv|channel|eventsonly|bar)$','',k)
        if k2!=k and k2 in idx[c]: return idx[c][k2]
    return None
res=[];un=[]
for r in R:
    p=parse(r)
    if not p: continue
    cc,b=p
    if cc in (None,'x'): 
        continue
    g=find(cc,b)
    (res if g else un).append((r,cc,b,g))

if __name__ == "__main__":
    names, votes = collections.OrderedDict(), collections.defaultdict(collections.Counter)
    seen = {}  # one playlist name belongs to one guide channel, also where the playlist repeats it in other groups
    for r, cc, body, g in res:
        g = seen.setdefault(r["name"], g)
        names.setdefault(g, [])
        if r["name"] not in names[g]:
            names[g].append(r["name"])
        if r["epg"]:
            votes[r["epg"]][g] += 1
    users = collections.Counter(r["epg"] for r in R if r["epg"])
    ids = collections.defaultdict(list)
    for epg, c in votes.items():
        if sum(c.values()) * 2 < users[epg]:  # the provider mostly uses this id for something else
            continue
        like = lambda g: difflib.SequenceMatcher(None, key(epg.rsplit(".", 1)[0]), key(name[g])).ratio()
        ids[max(c, key=lambda g: (c[g], like(g)))].append(epg)
    out = [{"id": g, "name": name[g], "names": n, "ids": ids.get(g, []), **({} if g in KNOWN else {"own": True})}
           for g, n in names.items()]
    with open("playlist.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=0)
    print(f"{len(res)} playlist channels on {len(out)} guide channels, {sum(len(o['ids']) for o in out)} guide ids")
