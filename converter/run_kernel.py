"""Run hub_worker.mjs over stage/<ds>/ with N parallel shards -> final/<ds>/ and report/<ds>.jsonl. Resumable (skips parts already in final/ or already in the report)."""
import os,sys,subprocess,json,shutil
ds=sys.argv[1]; N=int(sys.argv[2]) if len(sys.argv)>2 else 6
W=os.environ['CK_WASM']      # path to the CivilKit kernel ck_wasm.wasm
os.makedirs('final/%s'%ds,exist_ok=True); os.makedirs('report',exist_ok=True)
done=set()
for l in (open('report/%s.jsonl'%ds) if os.path.exists('report/%s.jsonl'%ds) else []):
    try: done.add(json.loads(l)['id'])
    except Exception: pass
todo='todo/%s'%ds
os.makedirs(todo,exist_ok=True)
for f in os.listdir(todo): os.remove(os.path.join(todo,f))
n=0
for f in sorted(os.listdir('stage/%s'%ds)):
    if f.endswith('.ckpart') and f[:-7] not in done:
        os.symlink(os.path.abspath('stage/%s/%s'%(ds,f)),os.path.join(todo,f)); n+=1
print(ds,'to do',n,'already reported',len(done),flush=True)
env=dict(os.environ)
if os.path.exists('order_%s.json'%ds): env['ORDER']=os.path.abspath('order_%s.json'%ds)
procs=[subprocess.Popen(['node','hub_worker.mjs',W,todo,'final/%s'%ds,'report/%s.jsonl'%ds,str(k),str(N)],env=env) for k in range(N)]
for p in procs: p.wait()
print(ds,'finished',flush=True)
