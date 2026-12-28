import json,re,sys,csv,collections,urllib.request,io,concurrent.futures as cf
sys.path.insert(0,'/home/claude/sports-epg'); import world
from PIL import Image
got=json.load(open('/tmp/fill/got.json')); index=world.load_logo_index()
DIR={'us':'united-states','uk':'united-kingdom','ca':'canada','fr':'france','de':'germany','pl':'poland','rs':'serbia','in':'india','es':'spain','ro':'romania','hu':'hungary','tr':'turkey','pt':'portugal','jm':'caribbean','br':'brazil','al':'albania','nl':'netherlands','it':'italy','il':'israel','be':'belgium','gr':'greece','se':'sweden','cz':'czech-republic','id':'indonesia','bg':'bulgaria','za':'south-africa','dk':'denmark','latam':'world-latin-america','ru':'russia','no':'norway','hr':'croatia','ba':'croatia','africa':'world-africa','ch':'switzerland','my':'malaysia','fi':'finland','mx':'mexico','cl':'chile','ph':'philippines','ar':'argentina','lt':'lithuania','lv':'lithuania','ua':'ukraine','mt':'malta','at':'austria','nz':'new-zealand','mena':'united-arab-emirates','cy':'greece','mk':'serbia','me':'serbia','pk':'india','ke':'world-africa','4k':'international'}
iso={'uk':'UK','mena':None,'latam':None,'jm':None,'africa':None,'4k':None}
org=collections.defaultdict(list); chan={r['id']:r for r in csv.DictReader(open('/tmp/iptvorg_channels.csv',encoding='utf8'))}
def k(n): return re.sub(r'[\W_]+','',re.sub(r'\b(hd|fhd|uhd|4k|tv|channel)\b','',n.lower().replace('+',' plus ')))
for r in csv.DictReader(open('/tmp/iptvorg_logos.csv',encoding='utf8')):
    c=chan.get(r['channel']); 
    if not c or r['format'].upper()=='SVG': continue
    for n in [c['name']]+[a for a in c['alt_names'].split(';') if a]:
        if len(k(n))>1: org[(c['country'],k(n))].append(r['url']); org[(None,k(n))].append(r['url'])
stems=world.stems(index)
def exact(name,cc):
    n=re.sub(r'\s*\([^)]*\)','',name); n=re.sub(r'\b(U?HD|FHD|SD|4K)\b','',n,flags=re.I)
    t=world.slug(n); 
    for d in [DIR.get(cc)]+(['nordic'] if cc in world.NORDIC or cc=='is' else [])+world.SHARED_DIRS:
        tb=stems.get(d,{}); 
        for q in (t,t.replace('-',''),t+'-tv',t.replace('-tv',''),t.replace('-channel','')):
            if q and q in tb: return world.LOGO_BASE+tb[q] if hasattr(world,'LOGO_BASE') else 'https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/'+tb[q]
def net(name):  # US local stations carry their network's logo
    m=re.search(r'\b(ABC|CBS|NBC|FOX|CW|PBS|TELEMUNDO|UNIVISION|UNIMAS|ION|MY ?(NETWORK)?|COZI|METV)\b',name)
    f={'ABC':'abc','CBS':'cbs','NBC':'nbc','FOX':'fox','CW':'the-cw','PBS':'pbs','TELEMUNDO':'telemundo','UNIVISION':'univision','UNIMAS':'unimas','ION':'ion-television'}.get(m.group(1) if m else '')
    if f:
        for q in (f,f.replace('the-',''),f.replace('-television','')):
            p=f'united-states/{q}-us.png'
            if p in index: return 'https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/'+p
bad=re.compile(r"sms\.cz|a1\.hr|skylife|psn\.mn/?$|telerama|^http://|[^\x21-\x7e]")
opts={}
for f,cid,e in got:
    cc=e['cc']; o=[]
    if 'US_LOCALS' in f: o.append(net(e['names'][0]))
    o.append(exact(e['name'],cc)); 
    if e['icon'] and not bad.search(e['icon']): o.append(e['icon'])
    C=iso.get(cc,cc.upper()); kk=k(re.sub(r'\s*\([^)]*\)','',e['name'])); o+=org.get((C,kk),[])[:2]
    k2=k(re.sub(r'^[^-|]*[-|]\s*','',e['names'][0])); o+=org.get((C,k2),[])[:2]
    if C is None or not any(o): o+=org.get((None,kk),[])[:2]
    opts[(f,cid)]=list(dict.fromkeys(x for x in o if x))
print('with a candidate',sum(bool(v) for v in opts.values()),'of',len(opts))
def ok(u):
    for t in range(2):
        try:
            b=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=15).read()
            im=Image.open(io.BytesIO(b)); im.verify(); return u,True
        except Exception as x: pass
    return u,False
good={}; todo={v[0] for v in opts.values() if v}
rnd=0
pick={}
while todo and rnd<4:
    with cf.ThreadPoolExecutor(24) as p: good.update(p.map(ok,todo))
    todo=set()
    for q,v in opts.items():
        if q in pick: continue
        for u in v:
            if u not in good: todo.add(u); break
            if good[u]: pick[q]=u; break
    rnd+=1; print('round',rnd,len(pick),'still',len(todo),flush=True)
json.dump([[f,cid,pick.get((f,cid),'')] for f,cid,_ in got],open('/tmp/fill/logos.json','w'))
miss=[(e['names'][0],e['cc']) for f,cid,e in got if (f,cid) not in pick]; print('no logo',len(miss),collections.Counter(c for _,c in miss).most_common(20)); print([n for n,_ in miss][:150])
