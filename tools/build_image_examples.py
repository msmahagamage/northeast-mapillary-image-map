"""Create one navigation destination for each nonempty state/year/image-type group."""
from pathlib import Path
import json,math
import numpy as np
root=Path(__file__).resolve().parents[1]
summary=json.loads((root/'site/data/summary.json').read_text(encoding='utf-8'))
dtype=np.dtype([('tile','<u4'),('id','<u8'),('x','<u2'),('y','<u2'),('d','<u2'),('p','u1'),('s','u1')])
source=np.memmap(root/'.cache/points.bin',dtype=dtype,mode='r')
needed=np.array(summary['counts']).reshape(-1)>0;target=int(needed.sum());examples={}
year_lookup=(np.arange(65536).astype('datetime64[D]').astype('datetime64[Y]').astype(int)+1970-2014).astype(np.int16)
for start in range(0,len(source),1000000):
    chunk=source[start:start+1000000]
    keys=chunk['s'].astype(np.int16)*39+year_lookup[chunk['d']]*3+chunk['p']
    where=np.flatnonzero(needed[keys])
    if len(where):
        unique,first=np.unique(keys[where],return_index=True)
        for key,index in zip(unique,where[first]):
            row=chunk[index];code=int(row['tile']);x=code>>14;y=code&16383
            lon=(x+int(row['x'])/65536)/16384*360-180
            lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*(y+int(row['y'])/65536)/16384))))
            state=summary['state_codes'][int(row['s'])];year=2014+int(year_lookup[int(row['d'])]);p=int(row['p'])
            examples[f'{state}/{year}/{p}']={'lon':lon,'lat':lat,'image_id':str(int(row['id']))}
            needed[key]=False
    if not needed.any():break
assert len(examples)==target and not needed.any()
path=root/'site/data/image-examples.json';path.write_text(json.dumps(examples,separators=(',',':')),encoding='utf-8')
print(json.dumps({'filter_combinations':target,'navigation_examples':len(examples),'image_records_unchanged':True}),flush=True)
