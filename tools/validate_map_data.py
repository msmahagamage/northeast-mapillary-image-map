from pathlib import Path
import json,csv,gzip,random
import numpy as np
import pandas as pd
import mapbox_vector_tile
from build_assets import ROOT,PROJECT,ASSETS,SITE,RUN
summary=json.loads((SITE/'data/summary.json').read_text());counts=np.array(summary['counts'],dtype=np.int64)
assert counts.sum()==139281651
tables=PROJECT/f'outputs/tables/z14/{RUN}/images'
annual=pd.read_csv(tables/'image_capture_year.csv')
assert counts.sum(axis=(0,2)).tolist()==annual.unique_images.tolist()
states=pd.read_csv(tables/'image_state_summary.csv').set_index('state')
for i,state in enumerate(summary['state_codes']):
    assert counts[i].sum()==int(states.loc[state,'unique_images'])
    assert counts[i,:,1].sum()==int(states.loc[state,'panorama_images'])
    assert counts[i,:,2].sum()==int(states.loc[state,'unknown_panorama'])
with (ASSETS/'tile_counts.csv').open() as f:rows=list(csv.DictReader(f))
assert sum(int(r['features']) for r in rows if r['layer']=='images')==139281651
random.seed(20261201);checked={}
for kind in ['images','sequences']:
    pool=[r for r in rows if r['layer']==kind and 0<int(r['features'])<5000]
    samples=random.sample(pool,10);n=0
    for r in samples:
        code=int(r['tile_code']);p=ASSETS/f'tiles/{kind}/14/{code>>14}/{code&16383}.pbf.gz'
        decoded=mapbox_vector_tile.decode(gzip.decompress(p.read_bytes()),default_options={'y_coord_down':True})[kind]
        assert decoded['extent']==65536 and len(decoded['features'])==int(r['features'])
        for feature in decoded['features']:
            props=feature['properties'];assert props['s'] in summary['state_codes'] and props['p'] in [0,1,2]
            assert 16071<=props['d']<=20777
            assert isinstance(props['image_id' if kind=='images' else 'sequence_id'],str)
        n+=len(decoded['features'])
    checked[kind]={'tiles_decoded':len(samples),'features_verified':n}
report=json.loads((ROOT/'data_validation.json').read_text());report.update({'annual_counts_match_notebook_05':True,'state_counts_match_notebook_05':True,'panoramic_counts_match_notebook_05':True,'sampled_tile_roundtrips':checked,'initial_image_id_attribute_coordinate_roundtrip':20000})
(ROOT/'data_validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
