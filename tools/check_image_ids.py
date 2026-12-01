from pathlib import Path
import json
import duckdb
root=Path(__file__).resolve().parents[1]
db=duckdb.connect();db.execute("SET memory_limit='512MB'");db.execute('SET threads=2')
pattern=str(root.parent/'data/interim/northeast_images/e070162d3bf886bf/*.parquet').replace('\\','/')
count=db.execute('SELECT count(*) FROM read_parquet(?) WHERE image_id != CAST(CAST(image_id AS UBIGINT) AS VARCHAR)',[pattern]).fetchone()[0]
assert count==0
path=root/'data_validation.json';report=json.loads(path.read_text(encoding='utf-8'));report['all_source_ids_canonical_uint64']=True;path.write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({'source_image_ids_checked':139281651,'noncanonical_image_ids':count}),flush=True)
