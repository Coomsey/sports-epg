import json,re,sys,collections,difflib
sys.path.insert(0,'/home/claude/sports-epg'); import world
import xml.etree.ElementTree as ET
got=json.load(open('/tmp/fill/got.json')); logo={(f,c):u for f,c,u in json.load(open('/tmp/fill/logos.json'))}; index=world.load_logo_index()
B='https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/'
used={c.get('id').lower() for c in ET.parse('/tmp/live.xml').getroot().findall('channel')}|{i.lower() for p in json.load(open('/home/claude/sports-epg/playlist.json')) for i in p['ids']}
votes=collections.defaultdict(collections.Counter); R=json.load(open('/tmp/iptv.json')); own={n:(f,c) for f,c,e in got for n in e['names']}
for x in R:
    if x['epg'] and x['name'] in own: votes[x['epg']][own[x['name']]]+=1
winner={i:c.most_common(1)[0][0] for i,c in votes.items()}
SPORT=re.compile(r"sport|bein|espn|dazn|supersport|racing|golf|tennis|nfl|nba|nhl|mlb|cricket|fight|\bf1\b|motor|laliga|arena|wwe|ufc|futbol|football|soccer|setanta|poker|wrestl|equidia|billiard|outdoor|betis|sevilla|real madrid|barca|\bol tv\b|mutv|rmtv|chelsea",re.I)
def fallback(e,f):
    n=e['names'][0].upper()
    for pat,p in ((r'\bCBS\b','united-states/cbs-logo-white-us.png'),(r'SVT ?1','nordic/sweden/svt1-se.png'),(r'NRK ?1','nordic/norway/nrk1-no.png'),(r'TV 2 /','nordic/denmark/tv2-dk.png'),(r'EUROSPORT 2','germany/eurosport-2-de.png'),(r'HGTV','united-states/hgtv-us.png'),(r'FREEFORM','united-states/freeform-us.png'),(r'SPECTRUM NEWS','united-states/spectrum-news-us.png'),(r'M4','hungary/m4-sport-hu.png'),(r'MOVISTAR','spain/movistar-plus-es.png'),(r'M\. GOLF','spain/golf-por-movistar-plus-es.png'),(r'CARTOON NET','united-states/cartoon-network-us.png'),(r'DISNEY JUNIOR','united-states/disney-junior-us.png'),(r'DISNEY CHANNEL','united-states/disney-channel-us.png'),(r'NICKELODEON','united-states/nickelodeon-us.png'),(r'DISCOVERY SCIENCE','united-states/discovery-science-us.png'),(r'BBC EARTH','united-kingdom/bbc-earth-uk.png'),(r'ALTITUDE','united-states/altitude-sports-us.png'),(r'BOOMERANG','united-states/boomerang-us.png')):
        if re.search(pat,n):
            if p in index: return B+p
            print('no file',p)
    return ''
out=collections.OrderedDict(); plain=[]
for f,cid,e in got:
    url='ES:'+f[3:] if f.startswith('es_') else 'IE:'+f[3:]
    i=next((x for x in e['epg'] if winner.get(x)==(f,cid) and x.lower() not in used),None)
    if not i:
        i=cid; k=2
        while i.lower() in used: i=f'{cid}.{k}'; k+=1
    used.add(i.lower())
    l=logo.get((f,cid)) or fallback(e,f)
    if not l: plain.append(e['names'][0])
    row={'id':i,'names':e['names']}
    if l: row['logo']=l
    if SPORT.search(e['name']+' '+e['names'][0]): row['sport']=1
    out.setdefault(url,{})[cid]=row
json.dump(out,open('/home/claude/sports-epg/fill.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
import os; print(sum(map(len,out.values())),'channels',len(out),'sources',os.path.getsize('/home/claude/sports-epg/fill.json')//1024,'KB; sport',sum('sport' in r for v in out.values() for r in v.values()),'own ids',sum(r['id']!=c for v in out.values() for c,r in v.items()),'plain',len(plain),plain)
# plain name tiles for the few with no published logo
from PIL import Image,ImageDraw,ImageFont; import hashlib
os.makedirs('/home/claude/sports-epg/art/names',exist_ok=True); F='/home/claude/sports-epg/fonts/InterDisplay-Black.otf'
fill=json.load(open('/home/claude/sports-epg/fill.json')); made=0
for v in fill.values():
    for r in v.values():
        if 'logo' in r: continue
        t=re.sub(r'^[A-Z]{2,5}(-AMP)?\s*[|\-]\s*','',r['names'][0]); t=re.sub(r'\b(HEVC|UHD|FHD|HD|LQ)\b|[◉:]|\([KW][A-Z]{2,3}\)','',t); t=' '.join(t.split()).strip(' -')
        h=hashlib.sha1(t.encode()).hexdigest()[:12]+'.png'; W=t.split(); 
        lines=[t] if len(t)<=12 or len(W)<2 else min(([' '.join(W[:i]),' '.join(W[i:])] for i in range(1,len(W))),key=lambda l:max(map(len,l)))
        im=Image.new('RGBA',(400,240),(0,0,0,0)); d=ImageDraw.Draw(im); d.rounded_rectangle((4,30,396,210),28,fill=(28,40,66,255)); s=76
        while s>20 and max(d.textlength(l,font=ImageFont.truetype(F,s)) for l in lines)>350 or s*len(lines)>150: s-=2
        f=ImageFont.truetype(F,s); y=120-s*0.55*len(lines)
        for l in lines: d.text((200-d.textlength(l,font=f)/2,y),l,font=f,fill='white'); y+=s*1.08
        im.save('/home/claude/sports-epg/art/names/'+h); r['logo']='https://raw.githubusercontent.com/Coomsey/sports-epg/main/art/names/'+h; made+=1
json.dump(fill,open('/home/claude/sports-epg/fill.json','w',encoding='utf8'),ensure_ascii=False,indent=0); print('tiles',made,len(os.listdir('/home/claude/sports-epg/art/names')))
