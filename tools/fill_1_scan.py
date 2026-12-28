import gzip,re,html,glob,json,sys,collections,os
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime,timedelta,timezone
now=datetime.now(timezone.utc); lo=now-timedelta(hours=4); hi=now+timedelta(hours=48)
def one(f):
    try: d=gzip.open(f).read().decode('utf8','replace')
    except Exception as e: return f,str(e)[:60],[]
    cnt=collections.Counter()
    for m in re.finditer(r'<programme\b([^>]*)>',d):
        s=re.search(r'start="(\d{14}) ?([+-]\d{4})?"',m.group(1)); c=re.search(r'channel="([^"]+)"',m.group(1))
        if not s or not c: continue
        z=s.group(2) or '+0000'
        try: t=datetime.strptime(s.group(1)+' '+z,'%Y%m%d%H%M%S %z')
        except ValueError: continue
        if lo<=t<=hi: cnt[c.group(1)]+=1
    out=[]
    for m in re.finditer(r'<channel\b[^>]*?\bid="([^"]+)"[^>]*>(.*?)</channel>',d,re.S):
        if cnt[m.group(1)]<4: continue
        n=re.search(r'<display-name[^>]*>([^<]*)',m.group(2)); i=re.search(r'<icon src="(https?://[^"]+)"',m.group(2))
        if n: out.append([m.group(1),html.unescape(n.group(1)).strip(),cnt[m.group(1)],html.unescape(i.group(1)) if i else ''])
    return f,len(d),out
if __name__=='__main__':
    fs=[f for f in sorted(glob.glob('/home/claude/probe3/es_*.gz')+glob.glob('/home/claude/probe3/ie_*.gz')) if os.path.getsize(f)>1000]
    res={}
    with ProcessPoolExecutor(2) as p:
        for f,n,o in p.map(one,fs,chunksize=1):
            res[os.path.basename(f)[:-3]]=o
            if not o: print(os.path.basename(f),n)
    json.dump(res,open('/tmp/fill/src.json','w'),ensure_ascii=False); print(len(res),sum(map(len,res.values())))
