# Northeast Image Atlas

**Live web map:** [Open the Northeast Image Atlas](https://msmahagamage.github.io/northeast-mapillary-image-map/)



An interactive public map of 139,281,651 retained Mapillary image IDs in Connecticut, Maine, Massachusetts, New Hampshire, New Jersey, New York, Pennsylvania, Rhode Island and Vermont. The capture window is January 1, 2014, through November 20, 2026, inclusive UTC.



## Use the map



Image locations are visible from the initial regional view. Choose a state, capture year and image type to filter them. Green and orange image-presence pixels are drawn from all 139,281,651 image locations; overlapping locations share display pixels at overview scales. No lines or filled areas are interpolated between image locations. A separate purple overview represents sequence geometry. Zoom to level 14 or closer to select individual image points and detailed sequence lines, or use **Zoom to individual images**. Points are neither sampled nor clustered. Layer switches let users inspect image points and lines separately. Click an individual point for its image ID, capture date and Mapillary link, or a line for its sequence ID and feature capture date. Two unresolved download-tile areas are marked as unknown.



Counts refer to retained image IDs in the saved snapshot, not image files, unique road coverage, or present-day platform availability. Year and type filters apply to both image metadata and sequence-feature metadata; sequence timestamps do not establish that every image in a sequence shares that date.



## Hosting



The website is published from `site/` through GitHub Pages. Compressed geographic tiles are kept separately in the public `msmahagamage/northeast-mapillary-map-data` repository. The site pins a specific data commit and fetches only tiles intersecting the current detailed view. Browser-native gzip decompression reads complete tile files without byte-range requests. No Mapillary tokens, credentials, private files, image downloads or full research databases are published.



## Sources and interpretation



Image locations come from the original-geometry Mapillary mly1_public version 2 zoom-14 image layer in the completed Northeast collection. Detailed sequence lines come from retained state-clipped sequence outputs. Rendering quantizes coordinates to an MVT extent of 65,536 at zoom 14, without joining disconnected parts. Original long-step geometry remains present. Sequence lines do not establish that imagery exists continuously along each segment or that the line follows a road.



State boundaries use US Census Bureau TIGER/Line 2026. The street basemap uses OpenFreeMap/OSM vector tiles. Esri World Street Map is available as an automatic alternative, capped at zoom 18 and enlarged for closer views. These online basemaps require internet access. The sequence overview is a 2,048-pixel transparent depiction placed over the flat Mercator map, intended for regional navigation; detailed geometry becomes visible at street scale.



Mapillary metadata are attributed to Mapillary under its applicable CC BY-SA terms. This project is not affiliated with Mapillary. Reference boundaries: US Census Bureau. Bundled MapLibre GL JS 5.7.1 retains its license in `site/vendor/`.



## Rebuild and preview



The source databases and Parquet partitions are not included. On the research workstation, install `tools/requirements.txt`, run `tools/build_assets.py`, compile `tools/TileBuilder.cs` with the Windows .NET Framework C# compiler, and run `tools/encode_parallel.py`. The encoder checks that every source image record is written to a detailed tile. Tile counts and the data snapshot are recorded in `data_validation.json`.



Run `python tools/serve_preview.py --port 8899` for a local preview. The website configuration controls the tile repository and immutable data commit. Image and sequence summaries retain the prepared snapshot’s existing inclusion and attribution rules. Research source files are opened read-only.



Display precision: 80,092 extremely short state-clipped sequence components collapse to a single display coordinate at the chosen tile precision and are not drawn as lines. This is a rendering limitation; the research sequence files remain unchanged. All 139,281,651 image records remain in the detailed tiles.


The navigation button uses one verified destination for each of the 210 nonempty state/year/type groups. These destinations only control the map camera; all individual image records remain in the detailed tiles.

Rebuild the 4,096-pixel image-presence overviews with `python tools/build_image_overviews.py`. The builder verifies that it processes every retained image record and creates state/year/type layers. These are display overviews, not density maps or estimates of continuous street coverage.
