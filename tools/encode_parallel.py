from pathlib import Path
import subprocess,time,json,csv
import numpy as np
from build_assets import ROOT,PROJECT,CACHE,ASSETS,SITE
meta=json.loads((CACHE/'image_metadata.json').read_text());n=meta['image_count']
dtype=np.dtype([('tile','<u4'),('id','<u8'),('x','<u2'),('y','<u2'),('d','<u2'),('p','u1'),('s','u1')])
a=np.memmap(CACHE/'points.bin',dtype=dtype,mode='r');cuts=[0]
for i in range(1,4):
 at=n*i//4;cuts.append(int(np.searchsorted(a['tile'],a['tile'][at],side='right')))
cuts.append(n);del a
workers=[]
for i,(start,end) in enumerate(zip(cuts,cuts[1:])):
 log=(CACHE/f'encoder_{i}.log').open('w');manifest=CACHE/f'point_tile_counts_{i}.csv'
 p=subprocess.Popen([str(CACHE/'TileBuilder.exe'),'points',str(CACHE/'points.bin'),str(ASSETS),str(manifest),str(start),str(end)],stdout=log,stderr=subprocess.STDOUT)
 workers.append((p,log,manifest,start,end));print(f'[START] Image tile partition {i+1}: {end-start:,} images',flush=True)
while any(p.poll() is None for p,*_ in workers):time.sleep(2)
for i,(p,log,manifest,start,end) in enumerate(workers):
 log.close()
 if p.returncode:raise RuntimeError(f'Encoder {i} failed: '+(CACHE/f'encoder_{i}.log').read_text())
 done=json.loads(Path(str(manifest)+'.json').read_text());assert done['image_count']==end-start
 print(f'[FINISHED] Image tile partition {i+1}: {done["image_count"]:,}',flush=True)
assert sum(json.loads(Path(str(m)+'.json').read_text())['image_count'] for _,_,m,_,_ in workers)==n
print('[START] Encoding state-clipped sequence lines',flush=True)
subprocess.run([str(CACHE/'TileBuilder.exe'),'sequences',str(CACHE/'sequences.bin'),str(ASSETS),str(SITE/'data/overview'),*map(str,meta['bounds'])],check=True)
paths=[m for _,_,m,_,_ in workers]+[ASSETS/'sequence_tile_counts.csv'];records=[]
for path in paths:
 with path.open() as f:records.extend(csv.DictReader(f))
with (ASSETS/'tile_counts.csv').open('w',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=['layer','tile_code','features','bytes']);writer.writeheader();writer.writerows(records)
inventory={'images':[],'sequences':[],'overviews':(SITE/'data/overview/keys.txt').read_text().splitlines()}
for r in records:inventory[r['layer']].append(int(r['tile_code']))
assert len(set(inventory['images']))==len(inventory['images'])
assert sum(int(r['features']) for r in records if r['layer']=='images')==n
(SITE/'data/inventory.json').write_text(json.dumps(inventory,separators=(',',':')))
report={'all_image_ids_encoded':True,'source_image_count':n,'encoded_image_count':sum(int(r['features']) for r in records if r['layer']=='images'),'image_tiles':len(inventory['images']),'sequence_tiles':len(inventory['sequences']),'overview_layers':len(inventory['overviews']),'tile_bytes':sum(int(r['bytes']) for r in records),'source_sequence_components':json.loads((CACHE/'sequence_metadata.json').read_text())['state_fragments'],**{k:v for k,v in json.loads((ASSETS/'sequence_encoding_complete.json').read_text()).items() if k!='tiles'}}
(ROOT/'data_validation.json').write_text(json.dumps(report,indent=2));(ASSETS/'encoding_complete.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
