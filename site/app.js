(()=>{'use strict';

 const el=id=>document.getElementById(id),fmt=n=>Number(n).toLocaleString('en-US');

 const transparent='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGBgAAAABQABpfZFQAAAAABJRU5ErkJggg==';

 let map,summary,config,inventory,examples,imageOverview,mode='all',state='all',year='all',ready=false,selection=null,nearby=[],baseFallback=false,overviewImages=[],imageOverviewImages=[],baseLayerIds=[],baseSourceIds=[],mapErrors=[];

 const notice=message=>{el('map-notice').hidden=!message;el('map-notice').textContent=message||'';};

 const dateLabel=d=>new Date(Number(d)*86400000).toISOString().slice(0,10);

 const escapeHTML=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

 function filter(layer){const f=['all',['has',layer==='images'?'image_id':'sequence_id']];if(mode!=='all')f.push(['==',['get','p'],mode==='panoramic'?1:0]);if(state!=='all')f.push(['==',['get','s'],state]);if(year!=='all')f.push(['>=',['get','d'],Date.UTC(+year,0,1)/86400000],['<',['get','d'],Date.UTC(+year+1,0,1)/86400000]);return f;}

 function counts(){const c=[0,0,0];summary.state_codes.forEach((s,si)=>{if(state!=='all'&&state!==s)return;summary.counts[si].forEach((row,yi)=>{if(year!=='all'&&+year!==2014+yi)return;row.forEach((n,p)=>c[p]+=n);});});return c;}

 function caption(){const detailed=map.getZoom()>=14,points=el('toggle-points').checked,lines=el('toggle-sequences').checked;el('view-label').textContent=detailed?(points?(lines?'Individual images & sequence lines':'Individual image locations'):(lines?'Sequence lines':'Reference map')):(points?(lines?'Image locations & sequences':'Image locations'):(lines?'Sequence overview':'Northeast reference map'));el('view-hint').textContent=detailed?'Select a point or line to inspect its details':(points?'Image locations are visible; zoom in to select individual images.':'Zoom in to inspect detailed sequence lines');}

 function clearSelection(){selection=null;el('nearby-images').hidden=true;el('selected-details').hidden=true;el('selected-badge').hidden=true;el('empty-selection').hidden=false;map.getSource('selection').setData({type:'FeatureCollection',features:[]});}

 function updateOverviewPositions(){if(!map||!summary)return;const b=summary.bounds,tl=map.project([b[0],b[3]]),br=map.project([b[2],b[1]]);for(const img of [...overviewImages,...imageOverviewImages]){img.hidden=map.getZoom()>=14||img.dataset.active!=='true';Object.assign(img.style,{left:tl.x+'px',top:tl.y+'px',width:(br.x-tl.x)+'px',height:(br.y-tl.y)+'px'});}}
 function applyFilters(){const c=counts();el('selected-count').textContent=fmt(mode==='all'?c.reduce((a,b)=>a+b,0):c[mode==='panoramic'?1:0]);el('pano-count').textContent=fmt(c[1]);el('nonpano-count').textContent=fmt(c[0]);el('show-images').disabled=!ready||(mode==='all'?c.reduce((a,b)=>a+b,0):c[mode==='panoramic'?1:0])===0;document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===mode)));if(!ready)return;map.setFilter('image-points',filter('images'));map.setFilter('sequence-lines',filter('sequences'));for(let p=0;p<3;p++){const key=state+'/'+year+'/'+p,img=overviewImages[p],active=inventory.overviews.includes(key)&&el('toggle-sequences').checked&&(mode==='all'||p===(mode==='panoramic'?1:0));img.dataset.active=String(active);if(active&&img.dataset.key!==key){img.dataset.key=key;img.src='data/overview/'+key+'.png';}}for(let p=0;p<3;p++){const key=state+'/'+year+'/'+p,img=imageOverviewImages[p],active=imageOverview.keys.includes(key)&&el('toggle-points').checked&&(mode==='all'||p===(mode==='panoramic'?1:0));img.dataset.active=String(active);if(active&&img.dataset.key!==key){img.dataset.key=key;img.src='data/image-overview/'+key+'.png';}}updateOverviewPositions();clearSelection();}
 function overviewCorners(){const b=summary.bounds;return [[b[0],b[3]],[b[2],b[3]],[b[2],b[1]],[b[0],b[1]]];}

 function showImages(){
  if(!ready)return;
  const candidates=Object.entries(examples).filter(([key])=>{const [s,y,p]=key.split('/');return(state==='all'||s===state)&&(year==='all'||y===year)&&(mode==='all'||Number(p)===(mode==='panoramic'?1:0));});
  if(!candidates.length){notice('No image records match the selected filters. Choose another year or image type.');return;}
  candidates.sort((a,b)=>{const aa=a[0].split('/'),bb=b[0].split('/');return(Number(bb[0]==='CT')-Number(aa[0]==='CT'))||Number(bb[1])-Number(aa[1])||a[0].localeCompare(b[0]);});
  let destination=candidates[0][1];
  if((state==='all'||state==='CT')&&year==='all'&&mode==='all')destination={lon:-72.70188153,lat:41.76712267};
  el('toggle-points').checked=true;map.setLayoutProperty('image-points','visibility','visible');clearSelection();notice('');
  map.flyTo({center:[destination.lon,destination.lat],zoom:17,duration:700,essential:false});caption();
 }

 function fit(b){map.fitBounds([[b[0],b[1]],[b[2],b[3]]],{padding:45,duration:600});}

 function selectFeature(f,point){const p=f.properties,isImage=!!p.image_id;const loc=isImage?f.geometry.coordinates:map.unproject(point).toArray();selection={id:isImage?p.image_id:p.sequence_id};el('empty-selection').hidden=true;el('selected-details').hidden=false;el('selection-heading').textContent=isImage?'Selected image':'Selected sequence';el('id-label').textContent=isImage?'MAPILLARY IMAGE ID':'MAPILLARY SEQUENCE ID';el('selected-id').value=selection.id;el('selected-date').textContent=dateLabel(p.d);el('selected-state').textContent=p.s;el('selected-lat').textContent=loc[1].toFixed(6);el('selected-lon').textContent=loc[0].toFixed(6);el('selected-badge').hidden=false;el('selected-badge').textContent=p.p===1?'Panoramic':p.p===0?'Nonpanoramic':'Unknown type';el('selected-badge').classList.toggle('other',p.p===0);el('copy-message').textContent='';el('open-mapillary').hidden=!isImage;if(isImage)el('open-mapillary').href='https://www.mapillary.com/app/?pKey='+encodeURIComponent(p.image_id);map.getSource('selection').setData({type:'Feature',properties:{},geometry:{type:'Point',coordinates:loc}});}

 async function start(){

  [summary,config,inventory,examples,imageOverview]=await Promise.all(['data/summary.json','data/config.json','data/inventory.json','data/image-examples.json','data/image-overview/index.json'].map(async u=>{const r=await fetch(u);if(!r.ok)throw Error('A map data index could not load');return r.json();}));

  const sets={images:new Set(inventory.images),sequences:new Set(inventory.sequences)};

  maplibregl.addProtocol('snapshot',async(params,abort)=>{const u=new URL(params.url),parts=u.pathname.split('/').filter(Boolean),z=+parts[0],x=+parts[1],y=parseInt(parts[2]),kind=u.hostname;if(z!==14||!sets[kind]?.has(x*16384+y))return{data:new ArrayBuffer(0)};const url=config.dataRoot+'tiles/'+kind+'/'+z+'/'+x+'/'+y+'.pbf.gz';const r=await fetch(url,{signal:abort.signal});if(!r.ok)throw Error('An image/sequence tile could not load (HTTP '+r.status+').');let data=await r.arrayBuffer();const bytes=new Uint8Array(data);if(bytes[0]===31&&bytes[1]===139){data=await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();}return{data};});

  summary.states.forEach(s=>{const o=document.createElement('option');o.value=s.code;o.textContent=s.name;el('state-filter').appendChild(o);});for(let y=2014;y<=2026;y++){const o=document.createElement('option');o.value=y;o.textContent=y===2026?'2026 (through Nov 20)':y;el('year-filter').appendChild(o);}el('header-count').textContent=fmt(summary.image_count)+' image locations';applyFilters();

  let baseStyle=null;try{const r=await fetch('https://tiles.openfreemap.org/styles/positron');if(r.ok)baseStyle=await r.json();}catch(_){}baseFallback=!baseStyle;
  const sources={...(baseStyle?.sources||{}),base:{type:'raster',tiles:['https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}'],tileSize:256,maxzoom:18,attribution:'© Esri, HERE, Garmin and the GIS community'},states:{type:'geojson',data:'data/states.geojson'},unknown:{type:'geojson',data:'data/unresolved.geojson'},images:{type:'vector',tiles:['snapshot://images/{z}/{x}/{y}'],minzoom:14,maxzoom:14,bounds:summary.bounds,attribution:'Image and sequence metadata: <a href="https://www.mapillary.com/" target="_blank" rel="noopener">Mapillary</a> (CC BY-SA) · State boundaries: US Census Bureau'},sequences:{type:'vector',tiles:['snapshot://sequences/{z}/{x}/{y}'],minzoom:14,maxzoom:14,bounds:summary.bounds},selection:{type:'geojson',data:{type:'FeatureCollection',features:[]}}};
  baseLayerIds=(baseStyle?.layers||[]).map(l=>l.id);baseSourceIds=Object.keys(baseStyle?.sources||{});
  const layers=[...(baseStyle?.layers||[{id:'background',type:'background',paint:{'background-color':'#edf2f2'}}]),{id:'basemap-fallback',type:'raster',source:'base',layout:{visibility:baseFallback?'visible':'none'},paint:{'raster-opacity':1}}];
  layers.push({id:'state-boundaries',type:'line',source:'states',paint:{'line-color':'#315c85','line-width':1.7,'line-dasharray':[3,1.5]}},{id:'unknown-fill',type:'fill',source:'unknown',paint:{'fill-color':'#667681','fill-opacity':.45}},{id:'unknown-border',type:'line',source:'unknown',paint:{'line-color':'#414f5b','line-width':2,'line-dasharray':[2,1]}},{id:'sequence-lines',type:'line',source:'sequences','source-layer':'sequences',minzoom:14,layout:{'line-join':'round','line-cap':'round'},paint:{'line-color':'#742fc4','line-opacity':.85,'line-width':['interpolate',['linear'],['zoom'],14,1.5,17,2.5,20,4]}},{id:'image-points',type:'circle',source:'images','source-layer':'images',minzoom:14,paint:{'circle-color':['match',['get','p'],1,'#008c45',0,'#f03b12','#788993'],'circle-radius':['interpolate',['linear'],['zoom'],14,1.8,17,3.3,20,5],'circle-opacity':1,'circle-stroke-color':'#fff','circle-stroke-width':['interpolate',['linear'],['zoom'],14,0,18,.5]}},{id:'selection-ring',type:'circle',source:'selection',paint:{'circle-radius':9,'circle-color':'rgba(255,255,255,.1)','circle-stroke-color':'#1c4d88','circle-stroke-width':3}});

  map=new maplibregl.Map({container:'map',bounds:[[summary.bounds[0],summary.bounds[1]],[summary.bounds[2],summary.bounds[3]]],fitBoundsOptions:{padding:45},minZoom:5,maxZoom:21,maxTileCacheSize:24,dragRotate:false,pitchWithRotate:false,touchPitch:false,attributionControl:false,style:{version:8,...(baseStyle?.glyphs?{glyphs:baseStyle.glyphs}:{}),...(baseStyle?.sprite?{sprite:baseStyle.sprite}:{}),sources,layers}});

  map.touchZoomRotate.disableRotation();
  for(let p=0;p<3;p++){const img=document.createElement('img');img.className='sequence-overview-image';img.alt='';img.setAttribute('aria-hidden','true');img.hidden=true;img.onerror=()=>{mapErrors.push('Sequence overview image could not load');notice('The sequence overview could not load. Refresh to retry.');};map.getCanvasContainer().appendChild(img);overviewImages.push(img);}
  for(let p=0;p<3;p++){const img=document.createElement('img');img.className='sequence-overview-image image-overview-image';img.alt='';img.setAttribute('aria-hidden','true');img.hidden=true;img.onerror=()=>{mapErrors.push('Image overview could not load');notice('Image locations could not load. Refresh to retry.');};map.getCanvasContainer().appendChild(img);imageOverviewImages.push(img);}
  map.on('move',updateOverviewPositions);
  map.addControl(new maplibregl.NavigationControl({showCompass:false}),'top-right');map.addControl(new maplibregl.ScaleControl({unit:'metric'}),'bottom-right');map.addControl(new maplibregl.AttributionControl({compact:true}),'bottom-right');

  map.on('error',e=>{if(baseSourceIds.includes(e.sourceId)&&!baseFallback){baseFallback=true;for(const id of baseLayerIds)map.setLayoutProperty(id,'visibility','none');map.setLayoutProperty('basemap-fallback','visibility',el('toggle-roads').checked?'visible':'none');return;}mapErrors.push(String(e.error));console.error(e.error);notice('A map layer could not load. Refresh the page to retry.');});
  map.on('load',()=>{ready=true;applyFilters();caption();notice('');});map.on('zoomend',caption);map.on('dataloading',e=>{if(e.sourceId==='images'||e.sourceId==='sequences')el('load-state').hidden=false;});map.on('idle',()=>el('load-state').hidden=true);

  map.on('click',e=>{if(!ready||map.getZoom()<14)return;const box=[[e.point.x-5,e.point.y-5],[e.point.x+5,e.point.y+5]];const allowed=f=>(mode==='all'||f.properties.p===(mode==='panoramic'?1:0))&&(state==='all'||f.properties.s===state)&&(year==='all'||dateLabel(f.properties.d).startsWith(year));const points=el('toggle-points').checked?map.queryRenderedFeatures(box,{layers:['image-points']}).filter(allowed):[];if(points.length){const unique=[...new Map(points.map(f=>[f.properties.image_id,f])).values()];unique.sort((a,b)=>{const ap=map.project(a.geometry.coordinates),bp=map.project(b.geometry.coordinates);return Math.hypot(ap.x-e.point.x,ap.y-e.point.y)-Math.hypot(bp.x-e.point.x,bp.y-e.point.y)||b.properties.d-a.properties.d;});nearby=unique.slice(0,100);const dropdown=el('nearby-select');dropdown.replaceChildren();for(const f of nearby){const o=document.createElement('option');o.value=f.properties.image_id;o.textContent=dateLabel(f.properties.d)+' · '+f.properties.image_id;dropdown.appendChild(o);}el('nearby-images').hidden=unique.length<2;el('overlap-note').textContent=unique.length>100?'Showing the nearest 100 images. Zoom in to separate nearby locations.':fmt(unique.length)+' images near your click.';selectFeature(nearby[0],e.point);return;}const lines=el('toggle-sequences').checked?map.queryRenderedFeatures(box,{layers:['sequence-lines']}).filter(allowed):[];if(lines.length){el('nearby-images').hidden=true;selectFeature(lines[0],e.point);}});

  el('show-images').addEventListener('click',showImages);
  el('state-filter').addEventListener('change',()=>{state=el('state-filter').value;applyFilters();fit(state==='all'?summary.bounds:summary.states.find(s=>s.code===state).bounds);});el('year-filter').addEventListener('change',()=>{year=el('year-filter').value;applyFilters();});document.querySelectorAll('[data-mode]').forEach(b=>b.addEventListener('click',()=>{mode=b.dataset.mode;applyFilters();}));

  el('toggle-points').addEventListener('change',()=>{map.setLayoutProperty('image-points','visibility',el('toggle-points').checked?'visible':'none');applyFilters();caption();});el('toggle-sequences').addEventListener('change',()=>{map.setLayoutProperty('sequence-lines','visibility',el('toggle-sequences').checked?'visible':'none');applyFilters();caption();});el('toggle-roads').addEventListener('change',()=>{for(const id of baseLayerIds)map.setLayoutProperty(id,'visibility',el('toggle-roads').checked&&!baseFallback?'visible':'none');map.setLayoutProperty('basemap-fallback','visibility',el('toggle-roads').checked&&baseFallback?'visible':'none');});el('toggle-boundary').addEventListener('change',()=>map.setLayoutProperty('state-boundaries','visibility',el('toggle-boundary').checked?'visible':'none'));el('toggle-unknown').addEventListener('change',()=>['unknown-fill','unknown-border'].forEach(id=>map.setLayoutProperty(id,'visibility',el('toggle-unknown').checked?'visible':'none')));el('fit-region').addEventListener('click',()=>{state='all';el('state-filter').value='all';applyFilters();fit(summary.bounds);});el('copy-id').addEventListener('click',async()=>{if(selection){try{await navigator.clipboard.writeText(selection.id);el('copy-message').textContent='ID copied.';}catch(_){el('selected-id').select();el('copy-message').textContent='Select and copy the ID.';}}});

  el('nearby-select').addEventListener('change',()=>{const f=nearby.find(f=>f.properties.image_id===el('nearby-select').value);if(f)selectFeature(f,map.project(f.geometry.coordinates));});

  window.northeastAtlas={map,summary,inventory,filter,counts,errors:mapErrors,getSelected:()=>selection,showImages};

 }

 start().catch(e=>{console.error(e);notice('The map could not start: '+e.message);});

})();

