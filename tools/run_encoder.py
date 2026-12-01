from pathlib import Path
import json,subprocess
from build_assets import ROOT,PROJECT,CACHE,ASSETS
data=json.loads((CACHE/'image_metadata.json').read_text())
args=[str(CACHE/'TileBuilder.exe'),str(CACHE/'points.bin'),str(CACHE/'sequences.bin'),str(ASSETS),str(ROOT/'site/data/overview'),*map(str,data['bounds'])]
subprocess.run(args,check=True)
