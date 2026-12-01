"""Prepare the saved Northeast snapshot for the static, public research map."""
from pathlib import Path
import json,time,struct,shutil
import numpy as np
import geopandas as gpd
import duckdb

ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parent
RUN='e070162d3bf886bf';CACHE=ROOT/'.cache';SITE=ROOT/'site';ASSETS=PROJECT/'web_map_data'
STATES=['CT','MA','ME','NH','NJ','NY','PA','RI','VT']
def save(path,value):
    path=Path(path);temp=path.with_suffix(path.suffix+'.part');temp.write_text(json.dumps(value,separators=(',',':')));temp.replace(path)
def progress(stage,**kw):
    save(CACHE/'build_progress.json',{'stage':stage,'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**kw});print(stage,json.dumps(kw),flush=True)
def connection():
    db=duckdb.connect();db.execute("SET memory_limit='768MB'");db.execute('SET threads=2')
    db.execute("SET temp_directory='"+str(CACHE/'sort').replace('\\','/')+"'")
    db.execute('SET preserve_insertion_order=false');return db
def main():
    CACHE.mkdir(exist_ok=True);(SITE/'data').mkdir(exist_ok=True)
    states=gpd.read_parquet(PROJECT/'data/interim/usa_states.parquet').to_crs(4326)
    states=states.sort_values('STUSPS');bounds=states.total_bounds.tolist()
    states[['STUSPS','NAME','geometry']].to_file(SITE/'data/states.geojson',driver='GeoJSON')
    source=PROJECT/f'outputs/tables/z14/{RUN}'
    link=json.loads((source/'sequence_source.json').read_text());manifest=json.loads((PROJECT/link['download_manifest']).read_text())
    unknown=PROJECT/manifest['unresolved_exclusions']
    footprint=unknown.parent/'unresolved_tiles_footprint.geojson'
    shutil.copy2(footprint,SITE/'data/unresolved.geojson')
    images=PROJECT/f'data/interim/northeast_images/{RUN}'
    if not (images/'image_preparation_complete.json').exists():raise RuntimeError('Complete notebook 04 first')
    audit=json.loads((images/'extraction_audit.json').read_text());expected=int(audit['unique_inserted'])
    state_case='CASE state '+ ' '.join(f"WHEN '{s}' THEN {i}" for i,s in enumerate(STATES))+' ELSE 255 END'
    dtype=np.dtype([('tile','<u4'),('id','<u8'),('x','<u2'),('y','<u2'),('d','<u2'),('p','u1'),('s','u1')])
    points=CACHE/'points.bin';meta=CACHE/'image_metadata.json'
    if not points.exists() or not meta.exists():
        db=connection();progress('Sorting all image locations into map tiles',expected_images=expected)
        pattern=str(images/'*.parquet').replace('\\','/')
        sql=f"""WITH xy AS (SELECT image_id,captured_at,is_pano,state,
          (lon+180)/360*16384 wx,(1-asinh(tan(radians(lat)))/pi())/2*16384 wy
          FROM read_parquet('{pattern}',hive_partitioning=false)),
          q AS (SELECT (floor(wx)::UINTEGER*16384+floor(wy)::UINTEGER)::UINTEGER t,
          image_id::UBIGINT id,least(65535,greatest(0,round((wx-floor(wx))*65536)))::USMALLINT x,
          least(65535,greatest(0,round((wy-floor(wy))*65536)))::USMALLINT y,
          floor(captured_at/86400000)::USMALLINT d,coalesce(is_pano,2)::UTINYINT p,({state_case})::UTINYINT s FROM xy)
          SELECT * FROM q ORDER BY t,id"""
        batches=db.execute(sql).fetch_record_batch(250000);count=0;matrix=np.zeros(9*13*3,dtype=np.int64)
        with points.with_suffix('.part').open('wb') as output:
            for batch in batches:
                a=np.empty(batch.num_rows,dtype=dtype)
                for name,column in zip(dtype.names,batch.columns):a[name]=column.to_numpy(zero_copy_only=False)
                years=a['d'].astype('datetime64[D]').astype('datetime64[Y]').astype(int)+1970
                assert ((a['s']<9)&(a['p']<3)&(years>=2014)&(years<=2026)).all()
                key=a['s'].astype(int)*39+(years-2014)*3+a['p']
                matrix+=np.bincount(key,minlength=len(matrix));output.write(a.tobytes());count+=len(a)
                if count%5000000==0:progress('Preparing image tiles',images_written=count,total_images=expected)
        assert count==expected;points.with_suffix('.part').replace(points)
        assert points.stat().st_size==count*20
        save(meta,{'image_count':count,'state_codes':STATES,'counts':matrix.reshape(9,13,3).tolist(),'bounds':bounds,
          'states':[{ 'code':r.STUSPS,'name':r.NAME,'bounds':list(r.geometry.bounds)} for r in states.itertuples()],
          'unresolved_tiles':int(audit.get('unresolved_tiles',0)),'start_date':'2014-01-01','end_date':'2026-11-20','run_key':RUN})
        db.close();progress('Image input prepared',images=count,bytes=points.stat().st_size)
    lines=CACHE/'sequences.bin';seqmeta=CACHE/'sequence_metadata.json'
    if not lines.exists() or not seqmeta.exists():
        db=connection();progress('Preparing retained sequence geometry')
        pattern=str(PROJECT/f'data/interim/usa_state_sequence_parts_z14/{RUN}/*.parquet').replace('\\','/')
        state_case='CASE STUSPS '+ ' '.join(f"WHEN '{s}' THEN {i}" for i,s in enumerate(STATES))+' ELSE 255 END'
        sql=f"""SELECT (split_part(tile_id,'/',2)::UINTEGER*16384+split_part(tile_id,'/',3)::UINTEGER)::UINTEGER t,
          floor(captured_at/86400000)::USMALLINT d,coalesce(is_pano::INTEGER,2)::UTINYINT p,
          ({state_case})::UTINYINT s,long_segment_flag,sequence_id,geometry FROM read_parquet('{pattern}',hive_partitioning=false) ORDER BY t"""
        count=0
        with lines.with_suffix('.part').open('wb') as output:
            for batch in db.execute(sql).fetch_record_batch(50000):
                for t,d,p,s,flag,sid,wkb in zip(*[c.to_pylist() for c in batch.columns]):
                    sid=sid.encode('utf-8');assert len(sid)<256 and s<9
                    output.write(struct.pack('<IHBBBB',t,d,p,s,int(flag),len(sid)));output.write(sid)
                    output.write(struct.pack('<I',len(wkb)));output.write(wkb);count+=1
                progress('Preparing sequence tiles',state_fragments_written=count)
        lines.with_suffix('.part').replace(lines);save(seqmeta,{'state_fragments':count});db.close()
    save(SITE/'data/summary.json',json.loads(meta.read_text()))
    save(CACHE/'bounds.json',bounds)
    progress('Prepared encoder inputs',image_binary=str(points),sequence_binary=str(lines),bounds=bounds)
if __name__=='__main__':main()
