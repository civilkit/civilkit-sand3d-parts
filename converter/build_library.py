"""final/<ds>/*.ckpart + stage meta -> hub-out/<library>/library.json + p/<id>.ckpart. Libraries of at most PER parts (the app allows 5000 per library and a 1 MB manifest)."""
import os,sys,json,hashlib,re,glob,shutil,collections,collections
PER=int(os.environ.get('PER','3000'))   # dataset rows per library (about 85 % become parts; keeps the manifest under 1 MB with thumbnails)
OUT_ROOT=os.environ.get('OUT_ROOT','hub-out')
LIMIT=int(os.environ.get('LIMIT','0'))
ALLOW={'Apache-2.0','MIT','BSD-2-Clause','BSD-3-Clause','CC0-1.0','CC-BY-4.0','CC-BY-3.0','ISC','Unlicense'}
SETS={'sand3d-cad':('Sand3D CAD parts','Parametric CAD parts: each is a short Sand3D program rebuilt as a CadKit history with its dimensions as document variables.'),
      'sand3d-automate':('Sand3D mechanisms (automate)','Mechanism assemblies from the Sand3D automate set, rebuilt as CadKit assemblies with joints, colours and a stored motion study.'),
      'sand3d-articraft':('Sand3D objects (articraft)','Everyday articulated objects from the Sand3D articraft set (lamps, tools, appliances), rebuilt as CadKit assemblies with joints and a stored motion study.')}
CREDIT=' Source programs: Sandflow/sand3d datasets on Hugging Face (CC-BY-4.0; each part also credits its own source licence and attribution inside the file). Converted to CivilKit parts by an automatic converter (see the converter folder of the repository); some parts approximate the original mesh.'
meta={}
# licence gate: only rows that say license_status ok and carry a permissive source licence
gate={}; excluded=collections.Counter(); order={}
for ds in SETS:
    for f in glob.glob('raw/%s/*.json'%ds):
        for r in json.load(open(f)):
            order[(ds,r['id'])]=len(order)
            ok = r.get('license_status')=='ok' and r.get('source_license') in ALLOW
            gate[(ds,r['id'])]=ok
            if not ok: excluded[(ds,r.get('license_status'),r.get('source_license'))]+=1
for ds in SETS:
    for l in open('stage/%s.jsonl'%ds):
        r=json.loads(l)
        if r.get('status') in('ok','cached'): meta[(ds,r['id'])]=r
out_root=OUT_ROOT; os.makedirs(out_root,exist_ok=True)
summary=[]
for ds,(title,desc) in SETS.items():
    files=[f for f in sorted(glob.glob('final/%s/*.ckpart'%ds)) if gate.get((ds,os.path.basename(f)[:-7]),False)]
    if LIMIT: files=files[:LIMIT]
    items=[]
    for f in files:
        d=json.load(open(f)); rid=os.path.basename(f)[:-7]
        m=meta.get((ds,rid),{})
        cat=(m.get('category') or d.get('category') or 'parts').lower()[:40]
        items.append((cat,rid,d,f))
    # stable slicing: a library is a fixed range of dataset rows, so later parts fill the same libraries and urls never move
    base=min([v for (d,_),v in order.items() if d==ds] or [0])
    byc=collections.defaultdict(list)
    for it in items: byc[(order[(ds,it[1])]-base)//PER].append(it)
    chunks=[(k,sorted(v,key=lambda x:(x[0],x[1]))) for k,v in sorted(byc.items())]
    nlib=max([k for k,_ in chunks]+[0])+1
    for ck,ch in chunks:
        ci=ck+1
        name='%s %02d'%(title,ci)
        slug=re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-')
        d_out=os.path.join(out_root,slug); os.makedirs(d_out+'/p',exist_ok=True)
        parts=[]
        for cat,rid,d,f in ch:
            short=hashlib.sha1(rid.encode()).hexdigest()[:12]
            body=json.dumps(d,separators=(',',':')).encode()
            open('%s/p/%s.ckpart'%(d_out,short),'wb').write(body)
            tags=[]
            if d.get('variables'): tags.append('parametric')
            J=d.get('sand3dJoints') or []
            if any(j.get('live') for j in J): tags.append('joints')
            if J: tags.append('assembly')
            parts.append({'id':short,'title':(d.get('name') or 'Part')[:100],'category':cat,'tags':tags,'file':'p/%s.ckpart'%short,'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest()})
        man={'format':'fwlib','version':1,'name':name,'description':(desc+CREDIT)[:2000],'homepage':'https://huggingface.co/datasets/Sandflow/'+ds,'licence':'CC-BY-4.0','parts':parts}
        mb=json.dumps(man,indent=0,separators=(',',':')).encode(); open(d_out+'/library.json','wb').write(mb)
        summary.append((slug,len(parts),len(mb),sum(p['bytes'] for p in parts)))
        print(slug,len(parts),'parts, manifest %.0f KB, parts %.1f MB'%(len(mb)/1e3,sum(p['bytes'] for p in parts)/1e6))
json.dump(summary,open(out_root+'/SUMMARY.json','w'))
json.dump([[list(k),v] for k,v in excluded.items()],open(out_root+'/EXCLUDED.json','w'))
print('excluded by licence gate:',sum(excluded.values()),dict(excluded))
