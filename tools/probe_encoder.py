from pathlib import Path
import struct,json,subprocess,gzip
import pyarrow.parquet as pq
import geopandas as gpd
import mapbox_vector_tile
from build_assets import ROOT,PROJECT,CACHE,STATES,RUN
probe=CACHE/'probe';probe.mkdir(exist_ok=True)
with (CACHE/'points.bin').open('rb') as f:(probe/'points.bin').write_bytes(f.read(20*20000))
source=next((PROJECT/f'data/interim/usa_state_sequence_parts_z14/{RUN}').glob('*.parquet'))
rows=pq.read_table(source).to_pandas();rows=rows.head(5)
with (probe/'sequences.bin').open('wb') as out:
 for row in rows.itertuples():
  z,x,y=map(int,row.tile_id.split('/'));sid=row.sequence_id.encode();wkb=row.geometry
  out.write(struct.pack('<IHBBBB',x*16384+y,row.captured_at//86400000,int(row.is_pano),STATES.index(row.STUSPS),int(row.long_segment_flag),len(sid)));out.write(sid);out.write(struct.pack('<I',len(wkb)));out.write(wkb)
bounds=gpd.read_parquet(PROJECT/'data/interim/usa_states.parquet').to_crs(4326).total_bounds.tolist()
subprocess.run([str(CACHE/'TileBuilder.exe'),str(probe/'points.bin'),str(probe/'sequences.bin'),str(probe/'assets'),str(probe/'overview'),*map(str,bounds)],check=True)
features=[]
for path in (probe/'assets/tiles/images/14').glob('*/*.gz'):
 features+=mapbox_vector_tile.decode(gzip.decompress(path.read_bytes()),default_options={'y_coord_down':True})['images']['features']
assert len(features)==20000 and len({f['properties']['image_id'] for f in features})==20000
original=(probe/'points.bin').read_bytes();expected={str(struct.unpack_from('<Q',original,o+4)[0]):struct.unpack_from('<HBB',original,o+16) for o in range(0,len(original),20)}
for f in features:
 p=f['properties'];d,pano,state=expected[p['image_id']];assert p['d']==d and p['p']==pano and p['s']==STATES[state]
positions={str(struct.unpack_from('<Q',original,o+4)[0]):struct.unpack_from('<HH',original,o+12) for o in range(0,len(original),20)}
assert all(tuple(f['geometry']['coordinates'])==positions[f['properties']['image_id']] for f in features)
linecount=0
for path in (probe/'assets/tiles/sequences/14').glob('*/*.gz'):
 fs=mapbox_vector_tile.decode(gzip.decompress(path.read_bytes()))['sequences']['features'];linecount+=len(fs)
 assert all(f['geometry']['type'] in ['LineString','MultiLineString'] for f in fs)
assert linecount==len(rows)
print(json.dumps({'image_roundtrip_verified':len(features),'sequence_features_verified':linecount}))
