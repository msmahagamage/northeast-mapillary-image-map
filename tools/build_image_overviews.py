"""Draw every retained image into transparent, filterable overview maps.

Pixels indicate image presence, never sequence lines or interpolated coverage.
Overlapping locations share a pixel at overview scale; detail tiles retain IDs.
"""
from pathlib import Path
import json, math
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
summary = json.loads((root/'site/data/summary.json').read_text(encoding='utf-8'))
dtype = np.dtype([('tile','<u4'),('id','<u8'),('x','<u2'),('y','<u2'),('d','<u2'),('p','u1'),('s','u1')])
source = np.memmap(root/'.cache/points.bin', dtype=dtype, mode='r')
size = 4096
west,south,east,north = summary['bounds']
mx = lambda lon: (lon+180)/360
my = lambda lat: (1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2
x0,x1,y0,y1 = mx(west),mx(east),my(north),my(south)
years = np.arange(65536).astype('datetime64[D]').astype('datetime64[Y]').astype(int)+1970-2014
counts = np.array(summary['counts'])
masks = {i:np.zeros(size*size//8,dtype=np.uint8) for i in np.flatnonzero(counts.reshape(-1))}
processed = 0
for start in range(0,len(source),1000000):
    a = source[start:start+1000000]
    wx = ((a['tile']>>14).astype(float)+a['x']/65536)/16384
    wy = ((a['tile']&16383).astype(float)+a['y']/65536)/16384
    x = np.clip(((wx-x0)/(x1-x0)*(size-1)).round(),0,size-1).astype(np.uint32)
    y = np.clip(((wy-y0)/(y1-y0)*(size-1)).round(),0,size-1).astype(np.uint32)
    pixels = y*size+x
    keys = a['s'].astype(np.int16)*39+years[a['d']]*3+a['p']
    for key in np.unique(keys):
        indices = np.unique(pixels[keys==key])
        np.bitwise_or.at(masks[int(key)],indices>>3,(1<<(indices&7)).astype(np.uint8))
    processed += len(a)
    if start%10000000==0: print(f'[WORKING] {processed:,}/{len(source):,} image locations',flush=True)
assert processed == summary['image_count']
output = root/'site/data/image-overview'
keys_out = []
colors = [(240,59,18),(0,140,69),(120,137,147)]
def save(key,mask,p):
    alpha = np.unpackbits(mask,bitorder='little').reshape(size,size)*255
    rgba = np.empty((size,size,4),dtype=np.uint8)
    rgba[:,:,:3] = colors[p]; rgba[:,:,3] = alpha
    path = output/(key+'.png');path.parent.mkdir(parents=True,exist_ok=True)
    Image.fromarray(rgba).save(path,optimize=True)
    keys_out.append(key)
for key,mask in masks.items():
    si,rem = divmod(key,39);yi,p = divmod(rem,3)
    save(f'{summary["state_codes"][si]}/{2014+yi}/{p}',mask,p)
for p in range(3):
    overall = np.zeros(size*size//8,dtype=np.uint8)
    for si,state in enumerate(summary['state_codes']):
        combined = np.zeros_like(overall)
        for yi in range(13):
            mask = masks.get(si*39+yi*3+p)
            if mask is not None: combined |= mask
        if combined.any(): save(f'{state}/all/{p}',combined,p)
        overall |= combined
    if overall.any():save(f'all/all/{p}',overall,p)
    for yi in range(13):
        combined = np.zeros_like(overall)
        for si in range(9):
            mask = masks.get(si*39+yi*3+p)
            if mask is not None:combined |= mask
        if combined.any():save(f'all/{2014+yi}/{p}',combined,p)
report = dict(image_count=processed,size=size,keys=sorted(keys_out),representation='Image-presence pixels from every image location; overlapping points share pixels; no sequence interpolation.')
(output/'index.json').write_text(json.dumps(report,separators=(',',':')),encoding='utf-8')
print(f'[FINISHED] {processed:,} images represented in {len(keys_out)} overview maps',flush=True)
