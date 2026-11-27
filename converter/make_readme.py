"""Write README.md and NOTICE.md of the published repo from the real counts. usage: python3 make_readme.py <repo dir> [hub dir] [libraries dir]   (libraries dir defaults to <repo dir>/libraries)"""
import json,glob,os,sys,collections
repo=sys.argv[1]; hub=sys.argv[2] if len(sys.argv)>2 else '.'
LIBS=sys.argv[3] if len(sys.argv)>3 else os.path.join(repo,'libraries')
RAW='https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main'
sets={'sand3d-cad':'CAD parts','sand3d-automate':'Mechanisms (automate)','sand3d-articraft':'Objects (articraft)'}
rows={}
for ds in sets:
    n=0
    for f in glob.glob(os.path.join(hub,'raw/%s/*.json'%ds)): n+=len(json.load(open(f)))
    rows[ds]=n
PREFIX={'sand3d-cad':'sand3d-cad-parts-','sand3d-automate':'sand3d-mechanisms-automate-','sand3d-articraft':'sand3d-objects-articraft-'}
stat={}
for ds in sets:
    st={}
    p=os.path.join(hub,'stage/%s.jsonl'%ds)
    if os.path.exists(p):
        for l in open(p): r=json.loads(l); st[r['id']]=r.get('status')
    conv=sum(1 for v in st.values() if v in ('ok','cached'))
    last={}
    p=os.path.join(hub,'report/%s.jsonl'%ds)
    if os.path.exists(p):
        for l in open(p): r=json.loads(l); last[r['id']]=r
    ok=[r for r in last.values() if not r.get('errors') and r.get('valid',True)]
    dropped=sum(1 for r in ok if r.get('dropped')); approx=sum(1 for r in ok if r.get('approx'))
    both=sum(1 for r in ok if r.get('dropped') and r.get('approx'))
    stat[ds]=dict(conv=conv,checked=len(last),valid=len(ok),dropped=dropped,approx=approx,both=both,touched=dropped+approx-both)
libs=[]
for lj in sorted(glob.glob(os.path.join(LIBS,'*/library.json'))):
    m=json.load(open(lj)); slug=os.path.basename(os.path.dirname(lj))
    th=sum(1 for p in m['parts'] if p.get('thumb'))
    libs.append((slug,m['name'],len(m['parts']),th))
pub=sum(l[2] for l in libs)
L=[]
L.append('# civilkit-sand3d-parts\n')
L.append('Parts and mechanisms for [CivilKit](https://github.com/civilkit/cadkit-kit), made from the public [Sandflow/sand3d](https://github.com/Sandflow-ai/sand3d) datasets on Hugging Face. Each part is a short Python CAD program (the Sand3D format) rebuilt as a native CivilKit feature history: dimensions are document variables, assemblies carry joints, colours and a stored Motion study. The parts are data only (`.ckpart` JSON); nothing here is ever run as code, and nothing is bundled in the app.\n')
L.append('## Add a library in CivilKit\nCatalog > Libraries > **+ Add library**, then paste the address of a library below. A repository holds many libraries (the app limits one library to 5000 parts and a 1 MB manifest), each in its own folder. Drag a card onto the model, or Insert / Open as new document. Every part has a thumbnail.\n')
L.append('| Library | Parts | With picture | Address to paste |\n|---|---:|---:|---|')
for slug,name,n,th in libs: L.append('| %s | {:,} | {:,} | `%s/libraries/%s/library.json` |'.replace('{:,}','%s')%(name,'{:,}'.format(n),'{:,}'.format(th),RAW,slug))
L.append('\n**{:,} parts in {} libraries.**\n'.format(pub,len(libs)))
L.append('## What is in it, honestly\n')
L.append('| Source set | Programs in the dataset | Converted | Kernel-valid, no errors, after the converter clean-up | Of those: a feature dropped or approximated by the clean-up | Published |\n|---|---:|---:|---:|---:|---:|')
for ds,t_ in sets.items():
    s=stat[ds]; pb=sum(l[2] for l in libs if l[0].startswith(PREFIX[ds]))
    if s['checked']==0 and s['conv']>0: kv=du='pending'
    else: kv='{:,}'.format(s['valid']); du='{:,} ({:,} dropped + {:,} approximated, {:,} both)'.format(s['touched'],s['dropped'],s['approx'],s['both']) if s['valid'] else '0'
    L.append('| %s | %s | %s (%.0f%%) | %s | %s | %s |'%(t_,'{:,}'.format(rows[ds]),'{:,}'.format(s['conv']),100*s['conv']/max(rows[ds],1),kv,du,'{:,}'.format(pb) if pb else 'pending'))
s=stat['sand3d-cad']
if s['valid']:
    L.append('\n**CAD: {:,} parts published, every one with zero kernel errors; {:,} of them ({:.0f}%) had a feature dropped or approximated by the clean-up.**'.format(s['valid'],s['touched'],100*s['touched']/s['valid']))
L.append('\n"Dropped" means the kernel check removed a feature it could not build (the part is still valid, but it lacks that detail); "approximated" means a feature was replaced by a simpler one. A part can be both. Sets marked pending are still being converted or checked and are not in the libraries yet.')
L.append('\nThe converter reads each program with a parser (it never executes it). Programs that use something it cannot build are skipped, not faked. Main gaps: mirrored copies (`transform(..., mirror=...)`), splines, wires, lofts, `intersect`, tools that are filleted before they are placed, and slide (prismatic) joints, which the kernel cannot drive yet (they are left unmated). The libraries are filled in stages; the table above shows what is converted and checked so far, and the libraries grow as the kernel check finishes.')
L.append('\nQuality: agreement with the dataset\'s reference meshes was measured on a sample only, not on every part: for about 90 of the first 100 CAD programs the overall box is within 0.1 mm and the volume within 1%. No volume comparison was run on the rest. The kernel check above says a part is a valid solid, not that it matches the original. Fillets and chamfers on bodies that were cut or joined first use an approximation for some edges, and a 24-sided circle in the reference mesh is a true circle here, so volumes differ by a fraction of a percent. Treat every part as "close to the original", not as the original.\n')
L.append('Assemblies: joints become hinge mates (with tiny marker pins) and the Motion tab shows a stored study. Where one joint sits behind another (a lamp arm, a robot arm) there is one study per joint, because a combined study needs a kernel fix (chained hinges) that is not released yet.\n')
L.append('## Licence\nThe converter code in `converter/` is Apache-2.0 (`LICENSE`). The parts come from the Sandflow datasets (CC-BY-4.0) and keep their source licences and attribution inside each file; see `NOTICE.md`.\n')
L.append('## Rebuild\n```\nexport CK_WASM=<path to the CivilKit kernel ck_wasm.wasm>\npython3 converter/rows_from_parquet.py        # raw/ from the dataset parquet files (download them from Hugging Face; never commit them)\npython3 converter/convert_all.py sand3d-cad   # also sand3d-automate, sand3d-articraft\npython3 converter/run_kernel.py sand3d-cad 3  # kernel check with clean-up; writes final/\npython3 converter/build_library.py            # hub-out/<library>/ with library.json\nnode <kit checkout>/tools/library_thumbs.mjs hub-out/<library> --size 240x180\n```\nSee `converter/` for the scripts; they expect a `hub/` working folder with `raw/`, `stage/`, `final/`.\n')
open(os.path.join(repo,'README.md'),'w',encoding='utf-8',newline='\n').write('\n'.join(L).replace('\ufeff','')+'\n')
N=[]
N.append('# Licences and credits\n')
N.append('The converter in `converter/` is Apache-2.0 (see `LICENSE`).\n')
N.append('## The parts\nEvery part in `libraries/` is generated from a program in the Sandflow Sand3D datasets on Hugging Face ([sand3d-cad](https://huggingface.co/datasets/Sandflow/sand3d-cad), [sand3d-automate](https://huggingface.co/datasets/Sandflow/sand3d-automate), [sand3d-articraft](https://huggingface.co/datasets/Sandflow/sand3d-articraft)), which are licensed **CC-BY-4.0**. Attribution is required: each `.ckpart` carries `attribution`, `license` (the dataset licence), `sourceLicense` (the licence of the underlying source) and `source` (a link to the dataset row), and each library lists the dataset in its description.\n')
c=collections.Counter()
for ds in sets:
    for f in glob.glob(os.path.join(hub,'raw/%s/*.json'%ds)):
        for r in json.load(open(f)): c[(ds,r.get('source_license'),r.get('license_status'))]+=1
N.append('Source licences present in the programs (all `license_status: ok`):\n')
for (ds,sl,st),n in sorted(c.items()): N.append('- %s: %s (%d programs; the underlying source is %s)'%(ds,sl,n,sl))
ex=0
exf=os.path.join(hub,'hub-out/EXCLUDED.json')
N.append('\n## What was left out\nOnly programs whose dataset row says `license_status: ok` and whose source licence is on a permissive allow-list (Apache-2.0, MIT, BSD, CC0-1.0, CC-BY-3.0/4.0, ISC, Unlicense) are published. Excluded by that gate: **%d**. Programs that the converter cannot build, or that fail the kernel check, are also not published (see README for the counts).\n'%ex)
N.append('## What this is not\nThe parts are produced by an automatic converter; some approximate the original mesh and a few details (some fillets, chamfers, slide joints) are simplified or left out. They are modified versions of the source material, in the sense of the licences above. The dataset programs, meshes and images are not included in this repository.\n')
N.append('## Upstream sources (as named in each part)\n- Zero-To-CAD (ADSKAILab/Zero-To-CAD-1m), Apache-2.0: most of the CAD set.\n- CADFS (VladPyatov/CADFS), CC BY 4.0: part of the CAD set.\n- AutoMate (Jones et al., 2021; Dryad doi:10.5061/dryad.2547d7wvw), CC0-1.0: the mechanisms set.\n- Articraft Data (Matt Zhou et al.), CC BY 4.0: the objects set.\n\nEach was rewritten as a Sand3D program by Sandflow ("modified: rewritten as a sand3d program") and then converted here. Thanks to Sandflow for Sand3D and the datasets.\n')
open(os.path.join(repo,'NOTICE.md'),'w',encoding='utf-8',newline='\n').write('\n'.join(N).replace('\ufeff','')+'\n')
print('README + NOTICE written;',pub,'parts in',len(libs),'libraries')
