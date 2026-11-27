"""Convert every fetched row to a ck-part (CAD: one part with document variables; automate/articraft: an assembly with live joints and studies).
Writes stage/<set>/<id>.ckpart and one JSON line per row to stage/<set>.jsonl (status, reason). Resumable."""
import json,glob,os,sys,re,hashlib,traceback,multiprocessing as mp
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import s3d2ck2 as m, s3d_art, s3d_joints
KW=[('gear','Gears'),('flange','Flanges'),('bracket','Brackets'),('plate','Plates'),('housing','Housings'),('shell','Housings'),('cover','Covers'),('lid','Covers'),('tube','Tubes and pipes'),('pipe','Tubes and pipes'),('collar','Collars and bushings'),('bushing','Collars and bushings'),('sleeve','Collars and bushings'),('clip','Clips'),('hinge','Hinges'),('handle','Handles'),('knob','Knobs'),('block','Blocks'),('base','Bases'),('mount','Mounts'),('rail','Rails and profiles'),('beam','Rails and profiles'),('channel','Rails and profiles'),('frame','Frames'),('boss','Bosses'),('disc','Discs'),('wheel','Discs'),('hub','Discs'),('coupler','Couplers'),('adapter','Adapters'),('spacer','Spacers'),('rib','Brackets')]
def classify(names):
    low=' '.join(n.lower() for n in names)
    for k,c in KW:
        if k in low: return c
    return 'Parts'
def title_of(row,names):
    e=row.get('entry')
    if e: return re.sub(r'[_]+',' ',e).strip().capitalize()
    base=[n for n in names if n and not re.search(r'cutter|tool|void',n,re.I)] or names
    if base: return re.sub(r'[_]+',' ',base[0]).strip().capitalize()
    return 'Part '+row['id'][-6:]
def meta(row,part,kind,names):
    part['name']=title_of(row,names)
    part['attribution']=row.get('attribution'); part['license']=row.get('license'); part['sourceLicense']=row.get('source_license')
    part['source']='https://huggingface.co/datasets/Sandflow/%s/viewer?q=%s'%(kind,row['id'])
    part['sand3d']={'id':row['id'],'programSha256':row.get('program_sha256'),'version':row.get('sand3d_version'),'fScore':row.get('f_score')}
    return part
def work(args):
    ds,row=args
    out='stage/%s/%s.ckpart'%(ds,row['id'])
    if os.path.exists(out): return {'id':row['id'],'status':'cached'}
    if row.get('license_status')!='ok': return {'id':row['id'],'status':'skipped','why':'license_status '+str(row.get('license_status'))}
    try:
        articulated = ('s3d.joint(' in row['program']) or ('s3d.assembly(' in row['program'])
        if not articulated:
            part,c=m.convert(row['program'],row['id'])
            names=list(part.get('bodyNames',{}).values())
            meta(row,part,ds,names); part['category']=classify(names)
            json.dump(part,open(out,'w'))
            return {'id':row['id'],'status':'ok','title':part['name'],'category':part['category'],'features':len(part['features']),'vars':len(part['variables']),'joints':0}
        else:
            entry=row.get('entry')
            doc,c=s3d_art.convert_articulated(row['program'],row['id'],entry)
            live=s3d_joints.add_study(s3d_joints.make_live(doc))
            names=[x.split(' / ')[0] for x in live.get('bodyNames',{}).values()][:6]
            fam=re.sub(r'_',' ',row.get('family') or '')
            meta(row,live,ds,[entry or fam]+names); live['name']=(re.sub(r'_',' ',entry).capitalize() if entry else fam.capitalize()) if (entry or fam) else live['name']
            live['category']=fam.capitalize() or 'Mechanisms'
            json.dump(live,open(out,'w'))
            J=live['sand3dJoints']
            return {'id':row['id'],'status':'ok','title':live['name'],'category':live['category'],'features':len(live['features']),'joints':len(J),'live':sum(1 for j in J if j.get('live'))}
    except m.Unsupported as e:
        return {'id':row['id'],'status':'unsupported','why':str(e)[:80]}
    except Exception as e:
        tb=traceback.extract_tb(e.__traceback__)[-1]
        return {'id':row['id'],'status':'crash','why':'%s %s @%s:%d'%(type(e).__name__,str(e)[:60],tb.name,tb.lineno)}
if __name__=='__main__':
    ds=sys.argv[1]; os.makedirs('stage/%s'%ds,exist_ok=True)
    rows=[]
    for f in sorted(glob.glob('raw/%s/*.json'%ds)): rows+=json.load(open(f))
    if os.environ.get('LIMIT'): rows=rows[:int(os.environ['LIMIT'])]
    print(ds,len(rows),'rows')
    with mp.Pool(6) as pool, open('stage/%s.jsonl'%ds,'a') as rep:
        n=0
        for r in pool.imap(work,[(ds,x) for x in rows],chunksize=20):
            rep.write(json.dumps(r)+'\n'); n+=1
            if n%2000==0: print(n,flush=True)
