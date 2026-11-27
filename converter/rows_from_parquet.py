"""parquet/*.parquet -> raw/<dataset>/NNNNNN.json (100 rows per file, no image columns). Datasets: sand3d-cad, sand3d-automate (automate + automate-parts), sand3d-articraft."""
import json,glob,os,sys
import pyarrow.parquet as pq
groups={'sand3d-cad':'sand3d-cad__*','sand3d-automate':'sand3d-automate__*','sand3d-articraft':'sand3d-articraft__*'}
for ds,pat in groups.items():
    os.makedirs('raw/%s'%ds,exist_ok=True); rows=[]; seen=set()
    for f in sorted(glob.glob('parquet/'+pat)):
        if f.endswith('.part'): continue
        t=pq.ParquetFile(f); cols=[c for c in t.schema_arrow.names if c not in ('render','image','usda_data')]
        for b in t.iter_batches(batch_size=500,columns=cols):
            for r in b.to_pylist():
                if r['id'] in seen: continue
                seen.add(r['id']); r.pop('render',None); rows.append(r)
        print(ds,os.path.basename(f),len(rows),flush=True)
    for i in range(0,len(rows),100): json.dump(rows[i:i+100],open('raw/%s/%06d.json'%(ds,i),'w'))
    print(ds,'total',len(rows))
