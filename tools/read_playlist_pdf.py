import re,json,collections
L=[l.rstrip('\n').lstrip('\x0c') for l in open('/tmp/iptv.txt',encoding='utf8',errors='replace')]
L=[l.strip() for l in L]; L=[l for l in L if l and l!=':']
W=max(len(l) for l in L); print('widest',W,collections.Counter(len(l) for l in L).most_common(8))
out=[]
full=[len(l) for l in L]
M=collections.Counter(full).most_common(1)[0][0]
s=''
for l in L:
    s+=l+('' if len(l)>=81 or re.search(r'[^\s]-$',l) else '\x01')
s=s.replace('\x01',' ')
rows=[]
for part in re.split(r'(?=\{\s?"num"\s?:)',s):
    n=re.search(r'"name"\s?:\s?"((?:[^"\\]|\\.)*)"',part); e=re.search(r'"epg_channel_id"\s?:\s?(?:"((?:[^"\\]|\\.)*)"|null)',part); c=re.search(r'"category_id"\s?:\s?"\s?(\d[\d ]*)',part); i=re.search(r'"num"\s?:\s?([\d ]+)',part)
    if n:
        try: nm=json.loads('"'+n.group(1)+'"')
        except Exception: nm=n.group(1).replace('\\/','/')
        rows.append({'num':int(i.group(1).replace(' ','')) if i else None,'name':' '.join(nm.split()),'epg':(e.group(1) or '').replace('\\/','/') if e else None,'cat':c.group(1).replace(' ','') if c else None})
print(len(rows),'channels; with a guide id:',sum(bool(r['epg']) for r in rows),'; no epg field',sum(r['epg'] is None for r in rows))
nums=[r['num'] for r in rows]; print('number gaps',len(set(range(1,21852))-set(nums)))
json.dump(rows,open('/tmp/iptv.json','w'),ensure_ascii=False)
pre=collections.Counter(re.match(r'^\W*([A-Z0-9+]{2,8})\W*[|\-:]',r['name']).group(1) if re.match(r'^\W*([A-Z0-9+]{2,8})\W*[|\-:]',r['name']) else '?' for r in rows); print(pre.most_common(90))
