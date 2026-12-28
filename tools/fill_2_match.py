import json,re,sys,collections,io,contextlib,os
os.chdir('/home/claude/sports-epg'); sys.argv=['x','/tmp/iptv.json','known_ids.json']
src=open('match_playlist.py',encoding='utf8').read().split('if __name__ == "__main__":')[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
S=json.load(open('/tmp/fill/src.json')); P=json.load(open('playlist.json')); hit={n for p in P for n in p['names']}
chan=json.load(open('channels.json')); 
import xml.etree.ElementTree as ET
low={c.get('id').lower() for c in ET.parse('/tmp/live.xml').getroot().findall('channel')}
SP={'BEIN':'mena','DIRECTVSPORTS':'ar','SPORTKLUB':'hr','SSPORTPLUS':'tr','THESPORTPLUS':'x','QA':'mena','SA':'mena','EG':'mena','AE':'mena','LB':'mena','IQ':'mena','JO':'mena','OM':'mena','KW':'mena','BH':'mena','MA':'mena','DZ':'mena','TN':'mena','LY':'mena','SD':'mena','PS':'mena','GB':'uk','IR':'ir','US_LOCALS':'uslocal'}
FC={}
for f in S:
    b=re.sub(r'\d+$','',f.split('_',1)[1]).upper(); FC[f]=SP.get(b,b.lower())
idx=collections.defaultdict(dict)   # country -> key -> best (count,file,id,name,icon)
def clean_src(n):
    n=re.sub(r'^\[[^\]]*\] ?','',n); n=re.sub(r'^[A-Z]{2} - ','',n); n=re.sub(r'^Canal (?=.*\()','',n) 
    return n
for f,v in S.items():
    pref=1 if f.startswith('ie_') else 0
    for cid,n,k,ic in v:
        nn=clean_src(n)
        west=re.search(r'\(?\b(Pacific|West)\b\)?',nn,re.I) if FC[f] in('us','ca') else None
        base=re.sub(r'\s*\([^)]*\)','',nn)
        ks={key(nn),key(base)} if not west else {key(re.sub(r'\s*\(?\b(Pacific|West)( Feed)?\b\)?','',nn,flags=re.I))+'west'}
        for kk in ks:
            if len(kk)<2: continue
            cur=idx[FC[f]].get(kk); cand=(min(k,60),pref,f,cid,nn,ic)
            if not cur or cand[:2]>cur[:2]: idx[FC[f]][kk]=cand
call=collections.defaultdict(tuple)
for cid,n,k,ic in S.get('es_US_LOCALS1',[]):
    m=re.match(r'^([KW][A-Z]{2,3})(-?DT)?$',n.replace('-DT','').strip()); 
    if m and (not call[m.group(1)] or k>call[m.group(1)][0]): call[m.group(1)]=(k,0,'es_US_LOCALS1',cid,n,ic)
TLD={'uk':'uk','us':'us','ca':'ca','qa':'mena','ae':'mena','sa':'mena','eg':'mena','lb':'mena','ma':'mena'}
BADNAME=re.compile(r'EVENT|REPLAY|SPARK SPORT|BIG BROTHER',re.I)
hdr=re.compile(r'^\W*[#=\-]{3,}')
EXTRA={'uk':['uk','ie'],'be':['be','nl','fr','lu'],'ch':['ch','de','fr','it','at'],'at':['at','de'],'de':['de','at'],'nl':['nl','be'],'ca':['ca','us'],'us':['us','ca'],'latam':['mx','co','ar','cl','pe','uy','ec','cr','do','gt','sv','pa'],'jm':['jm','us','ca'],'mena':['mena'],'za':['za','ng','ke','gh'],'africa':['ng','gh','ke','sn','ci','fr'],'fr':['fr','be','ch'],'al':['al'],'rs':['rs','hr','ba','si'],'ba':['ba','rs','hr'],'hr':['hr','rs','si','ba'],'mk':['mk','rs'],'me':['me','rs'],'si':['si','hr'],'cz':['cz','sk'],'sk':['sk','cz'],'cy':['cy','gr'],'ru':['ru','ua','kz'],'ua':['ua','ru'],'lt':['lt','lv','ee'],'lv':['lv','lt','ee'],'my':['my','sg'],'pk':['pk','in','uk'],'in':['in','uk','ca','us'],'ke':['ke','ng'],'il':['il'],'4k':['fr','uk','us','de','es','it'],'dk':['dk','no','se'],'no':['no','dk','se'],'se':['se','no','dk'],'fi':['fi','se'],'mt':['mt','it'],'nz':['nz','au']}
got=collections.OrderedDict(); un=[]; loc=0; byid=[]
for x in R:
    n=x['name']
    if hdr.match(n) or n in hit or x['epg'].lower() in low: continue
    p=parse(x)
    if not p or not p[0]: 
        un.append((x,None)); continue
    cc,b=p; k=key(b); g=None
    if cc in('us','ca') and re.search(r'\b(WEST|PACIFIC)\b',n): k=key(re.sub(r'\(?\b(WEST|PACIFIC)\b\)?','',b))+'west'
    elif cc in('us','ca'): k=key(re.sub(r'\(?\bEAST\b\)?','',b))
    m=re.search(r'\(([KW][A-Z]{2,3})(TV)?\)',n) 
    if cc in('us','ca') and m and m.group(1) in call and call[m.group(1)]: g=call[m.group(1)]; loc+=1
    if not g and len(k)>1:
        for kk in (k,re.sub(r'(tv|channel)$','',k),re.sub(r'^(tv)','',k),k+'tv',k+'channel'):
            for c in EXTRA.get(cc,[cc]):
                if kk in idx[c]: g=idx[c][kk]; break
            if g: break
    if not g and x['epg']:   # second way: the id the provider gives the channel, such as 'BBCBrit.pl'
        m=re.match(r'^(.+)\.([a-z]{2})$',x['epg']) or re.match(r'^()([a-z]{2})\.(.+)$',x['epg'])
        if m:
            base,tld=(m.group(1),m.group(2)) if m.group(1) else (m.group(3),m.group(2))
            base=re.sub(r'(?<=[a-z])(?=[A-Z0-9])',' ',base.replace('.',' ').replace('Plus','+'))
            kk=key(base); c='mena' if cc=='mena' else TLD.get(tld,tld)
            import difflib
            if len(kk)>2 and kk in idx[c] and not k.endswith('west') and difflib.SequenceMatcher(None,k,key(idx[c][kk][4])).ratio()>=0.62: g=idx[c][kk]; byid.append((n,g[4]))
    if g and BADNAME.search(n): g=None
    if g: got.setdefault((g[2],g[3]),{'name':g[4],'n':g[0],'icon':g[5],'cc':cc,'names':[],'epg':[]}); e=got[(g[2],g[3])]; (n in e['names']) or e['names'].append(n); x['epg'] and (x['epg'] in e['epg'] or e['epg'].append(x['epg']))
    else: un.append((x,cc))
if __name__=='__main__':
    print('sources',len(S),'filled guide channels',len(got),'playlist entries',sum(len(e['names']) for e in got.values()),'locals',loc)
    print(collections.Counter(e['cc'] for e in got.values()).most_common(60))
    print('sample west',[(e['names'][:2],e['name']) for e in got.values() if any('WEST' in q for q in e['names'])][:12])
    print('files used',len({f for f,_ in got}),collections.Counter(f for f,_ in got).most_common(80))
    print('programmes in 2 days (capped)',sum(e['n'] for e in got.values()))
    c=collections.Counter(cc for _,cc in un); print('left',len(un),c.most_common(40))
    print('by id',len(byid),byid[:40])
    import random; random.seed(5); print(random.sample([(e['names'][0],e['name'],f) for (f,_),e in got.items()],70))

    json.dump([[f,cid,e] for (f,cid),e in got.items()],open('/tmp/fill/got.json','w'),ensure_ascii=False)
