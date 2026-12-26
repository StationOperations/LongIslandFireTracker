// Pin maps: every fire in the selected county, and one department's fires. Loaded by withPins() in index.html when a pin map opens.
// Background: map-geo.json (outlines and main roads) and roads/ (local roads per department). Pins: fire-locations.json.
// All three are built by tools/build-locations.py. A pin marks the middle of a block or street, never an address.
var PG=null,PL=null,PB={},PMAPS={},PROADS={};
var LEAFLET=[['https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.js','sha512-BwHfrr4c9kmRkLw6iXFdzcdWV/PGkVgiIyIWLLlTSXzWQzxuSg4DiQUCpauz/EWjgk5TYQqX/kvn9pG1NpYfqg=='],['https://cdnjs.cloudflare.com/ajax/libs/leaflet.markercluster/1.5.3/leaflet.markercluster.js','sha512-OFs3W4DIZ5ZkrDhBFtsCP6JXtMEDGmhl0QPlmWYBJay40TT1n3gt2Xuw8Pf/iezgW9CdabjkNChRqozl/YADmg==']];

function pinScript(x){return new Promise(function(ok,no){var s=document.createElement('script');s.src=x[0];s.integrity=x[1];s.crossOrigin='anonymous';s.onload=ok;s.onerror=function(){no(new Error(x[0]+' did not load'))};document.head.appendChild(s)})}
function pinJson(f){return fetch(f+logoV()).then(function(r){if(!r.ok)throw new Error(f+' returned '+r.status);return r.json()}).then(safeData)}
function pinLoad(){
  var css=document.createElement('link');css.rel='stylesheet';css.href='leaflet.css'+logoV();document.head.insertBefore(css,document.head.firstChild);
  var stamp=String((D.metadata||{}).last_updated||'');
  return Promise.all([pinScript(LEAFLET[0]).then(function(){return pinScript(LEAFLET[1])}),pinJson('map-geo.json'),fetch('fire-locations.json?'+stamp).then(function(r){if(!r.ok)throw new Error('fire-locations.json returned '+r.status);return r.json()}).then(safeData),loadDetails(),new Promise(function(ok){css.onload=css.onerror=ok})])
    .then(function(a){PG=a[1];PL=a[2].counties;PB=a[2].blocks||{}});
}
// Lines are stored as whole numbers, each the change from the last
function unflat(a){var o=[],y=0,x=0;for(var i=0;i<a.length;i+=2){y+=a[i];x+=a[i+1];o.push([y/1e5,x/1e5])}return o}
function lines(l){return l.map(unflat)}

// ---- Shared map
function pinMap(id,opts){
  var el=document.getElementById(id);if(el._map)return el._map;
  el.innerHTML='';
  var small=window.matchMedia('(max-width:899px)').matches,lock=small&&opts.lock;
  var map=L.map(el,{preferCanvas:true,minZoom:8,maxZoom:17,zoomSnap:opts.dept?1:.25,zoomControl:false,scrollWheelZoom:!opts.lock,dragging:!lock,touchZoom:!lock,doubleClickZoom:!lock,zoomAnimation:!window.matchMedia('(prefers-reduced-motion:reduce)').matches});
  if(!lock)L.control.zoom({position:'topleft'}).addTo(map);
  map.attributionControl.setPrefix('<a href="https://leafletjs.com" target="_blank" rel="noopener">Leaflet</a>');map.attributionControl.addAttribution('Roads and outlines: U.S. Census Bureau');
  ['base','roads','labels'].forEach(function(p,i){map.createPane(p).style.zIndex=[210,220,450][i]});map.getPane('labels').style.pointerEvents='none';
  var M=el._map={id:id,map:map,el:el,opts:opts,styled:[],locals:{},small:small};PMAPS[id]=M;
  var rb=L.canvas({pane:'base',padding:.4}),rr=L.canvas({pane:'roads',padding:.4});M.rr=rr;
  function add(shape,fn){shape._fn=fn;shape.setStyle(fn());shape.addTo(map);M.styled.push(shape);return shape}M.add=add;
  M.cs=opts.dept?['nassau','suffolk']:[curCounty]; // the Every fire map draws only the selected county
  el.classList.toggle('solo',!opts.dept);
  M.cs.forEach(function(c){
    // Bays are colored inside the county only, so the county line doesn't look like a shoreline
    if(!opts.dept)add(L.polygon(lines(PG[c].all),{renderer:rb,interactive:false}),function(){return{color:cssVar('--edge'),weight:1.2,fillColor:cssVar('--water'),fillOpacity:1}});
    add(L.polygon(lines(PG[c].land),{renderer:rb,interactive:false}),function(){return{stroke:false,fillColor:cssVar('--land'),fillOpacity:1}});
    if(!opts.dept)Object.keys(PG[c].deps).forEach(function(n){add(L.polygon(lines(PG[c].deps[n]),{renderer:rb,interactive:false}),function(){return{color:cssVar('--edge'),weight:.7,opacity:.55,fill:false}})});
    [0,1].forEach(function(k){add(L.polyline([].concat.apply([],PG[c].roads.filter(function(r){return r[1]===k}).map(function(r){return lines(r[2])})),{renderer:rr,interactive:false}),function(){return{color:cssVar('--road2'),weight:k?2.4:1.5,opacity:k?.9:.65}})});
  });
  map.on('moveend zoomend',function(){pinRoads(M);pinLabels(M)});
  if(opts.lock&&!small)map.on('click',function(){map.scrollWheelZoom.enable()});
  if(lock)pinLock(M);
  if(window.ResizeObserver){M.ro=new ResizeObserver(function(){if(el.offsetWidth)map.invalidateSize({pan:false})});M.ro.observe(el)}
  return M;
}
function pinTheme(){Object.keys(PMAPS).forEach(function(k){var M=PMAPS[k];if(!document.body.contains(M.el))return;M.styled.forEach(function(s){s.setStyle(s._fn())})})}
// On phones the department map starts locked so it doesn't trap scrolling. Tapping it opens it full screen.
function pinLock(M){
  var b=document.createElement('button');b.type='button';b.className='pin-lock';b.innerHTML='<span>Tap to explore the map</span>';M.el.appendChild(b);
  var x=document.createElement('button');x.type='button';x.className='pin-x';x.textContent='Close map';M.el.appendChild(x);
  var pop=document.createElement('div');pop.className='pin-pop';pop.setAttribute('aria-live','polite');M.el.appendChild(pop);M.pop=pop;
  var zoom=L.control.zoom({position:'topleft'});
  function set(on){M.el.classList.toggle('full',on);b.hidden=on;document.body.style.overflow=on?'hidden':'';['dragging','touchZoom','doubleClickZoom'].forEach(function(h){M.map[h][on?'enable':'disable']()});if(on)zoom.addTo(M.map);else{zoom.remove();pop.classList.remove('on')}M.map.invalidateSize({pan:false});if(M.fit)M.fit();(on?x:b).focus({preventScroll:true})}
  M.close=function(){if(M.el.classList.contains('full'))set(false)};
  b.onclick=function(){set(true)};x.onclick=M.close;
}
document.addEventListener('keydown',function(e){if(e.key==='Escape')Object.keys(PMAPS).forEach(function(k){if(PMAPS[k].close)PMAPS[k].close()})});
window.addEventListener('hashchange',function(){document.body.style.overflow=''});

// Local roads appear once the map is close enough to use them
function pinBox(c,n){PG.box=PG.box||{};var k=c+n;if(PG.box[k]===undefined){var d=PG[c].deps[n];PG.box[k]=d?L.latLngBounds([].concat.apply([],lines(d))):null}return PG.box[k]}
function pinRoads(M){
  var z=M.map.getZoom(),v=M.map.getBounds(),want=[];
  if(M.opts.dept)want.push([curCounty,M.opts.dept]);
  else if(z>=13)M.cs.forEach(function(c){Object.keys(PG[c].deps).forEach(function(n){var b=pinBox(c,n);if(b&&b.intersects(v))want.push([c,n])})});
  Object.keys(M.locals).forEach(function(k){var on=z>=(M.opts.dept?11:13),l=M.locals[k];if(l&&l.addTo){if(on&&!M.map.hasLayer(l))l.addTo(M.map);else if(!on)M.map.removeLayer(l)}});
  want.forEach(function(w){var k=w[0]+'-'+dCode(w[1]);if(M.locals[k])return;M.locals[k]=true;
    (PROADS[k]=PROADS[k]||pinJson('roads/'+k+'.json')).then(function(R){M.locals[k]=M.add(L.polyline([].concat.apply([],R.filter(function(r){return !r[1]}).map(function(r){return lines(r[2])})),{renderer:M.rr,interactive:false}),function(){return{color:cssVar('--road'),weight:1.2,opacity:1}});
      PROADS[k].names=R.filter(function(r){return r[0]}).map(function(r){return{n:r[0],m:r[1],l:lines(r[2])}});pinLabels(M)}).catch(function(){delete PROADS[k];delete M.locals[k]})});
}
// Department names when zoomed out, road names when zoomed in. A label is skipped if it would touch another.
function pinLabels(M){
  var map=M.map,pane=map.getPane('labels'),z=map.getZoom(),size=map.getSize(),used=[],html='';
  function put(cls,t,p,ang,w){var a=Math.abs(Math.cos(ang)),b=Math.abs(Math.sin(ang)),hw=(w*a+14*b)/2+3,hh=(w*b+14*a)/2+2;if(p.x-hw<0||p.y-hh<0||p.x+hw>size.x||p.y+hh>size.y)return false;
    for(var i=0;i<used.length;i++){var u=used[i];if(Math.abs(u[0]-p.x)<u[2]+hw&&Math.abs(u[1]-p.y)<u[3]+hh)return false}
    used.push([p.x,p.y,hw,hh]);var q=map.containerPointToLayerPoint(p);html+='<span class="'+cls+'" style="left:'+(q.x-w/2).toFixed(0)+'px;top:'+(q.y-8).toFixed(0)+'px;width:'+w.toFixed(0)+'px;text-align:center;transform:rotate('+ang.toFixed(3)+'rad)">'+esc(t)+'</span>';return true}
  if(M.group)M.group._featureGroup.eachLayer(function(k){var c=map.latLngToContainerPoint(k.getLatLng()),r=k.options.icon.options.iconSize||[28,28];if(k._iconObj&&k._iconObj.options.iconSize)r=k._iconObj.options.iconSize;r=r[0]||r;used.push([c.x,c.y,r/2,r/2])});var base=used.length;
  if(!M.opts.dept&&z>=11&&z<15)M.cs.forEach(function(c){Object.keys(PG[c].deps).forEach(function(n){var b=pinBox(c,n);if(b){var t=mapName(n).replace(/\/.*| (Fire|Hose|H\.).*$/,'');put('dlab',t,map.latLngToContainerPoint(b.getCenter()),0,t.length*6.4+6)}})});
  if(z>=14){var seen={},R=[];Object.keys(M.locals).forEach(function(k){var p=PROADS[k];if(p&&p.names)R=R.concat(p.names)});var v=map.getBounds();
    R.sort(function(a,b){return b.m-a.m});
    R.forEach(function(r){if(used.length-base>90||seen[r.n]||(z<15&&!r.m))return;var w=r.n.length*5.9+6,best=null;
      r.l.forEach(function(l){for(var i=1;i<l.length;i++){if(!v.contains(l[i])&&!v.contains(l[i-1]))continue;var a=map.latLngToContainerPoint(l[i-1]),b=map.latLngToContainerPoint(l[i]),d=a.distanceTo(b);if(!best||d>best.d)best={a:a,b:b,d:d}}});
      if(!best||best.d<w*.55)return;var ang=Math.atan2(best.b.y-best.a.y,best.b.x-best.a.x);if(ang>Math.PI/2)ang-=Math.PI;if(ang<-Math.PI/2)ang+=Math.PI;
      if(put('rlab',r.n,best.a.add(best.b).divideBy(2),ang,w))seen[r.n]=1})}
  pane.innerHTML=html;
}

// ---- Pins. A fire sits on its block when that is known, or else in the middle of its street.
// Fires in the same department that land on the same spot share one pin.
function pinAt(c,d,y,md,s){return((PB[c]||{})[d]||{})[y+'-'+md+'|'+s]||((PL[c]||{})[d]||{})[s]||null}
function pinList(c,yr,dept){
  var out={},src=(FD.counties[c]||{}),ys=yr==='all'?Object.keys(src):[String(yr)],n=0;
  ys.forEach(function(y){Object.keys(src[y]||{}).forEach(function(d){if(dept&&d!==dept)return;(src[y][d]||[]).forEach(function(e){var p=pinAt(c,d,y,e[0],e[1]);if(!p)return;n++;var k=d+p;(out[k]=out[k]||{c:c,d:d,at:p,s:[],k:[],f:[]}).f.push({y:+y,mo:+e[0].slice(0,2)-1,day:+e[0].slice(3)});out[k].k.push(y+'-'+e[0]+'|'+e[1]);if(out[k].s.indexOf(e[1])<0)out[k].s.push(e[1])})})});
  return{pins:Object.keys(out).map(function(k){var o=out[k];o.f.sort(function(a,b){return b.y-a.y||b.mo-a.mo||b.day-a.day});return o}),n:n}
}
function pinStreet(o){return o.s.map(function(s){return s.replace(/\s*\(.*$/,'')}).sort(function(a,b){return b.length-a.length})[0]}
function pinDates(o){return o.f.slice(0,8).map(function(f){return MO[f.mo]+(f.day?' '+f.day:'')+', '+f.y}).join(' &middot; ')+(o.f.length>8?' and '+(o.f.length-8)+' more':'')}
function pinIcon(n,cls,z){z=z||(n>1?(n>99?40:n>9?32:26):16);return L.divIcon({html:n>1?String(n):'',className:'pin '+(cls||''),iconSize:[z,z]})}
function pinLayer(M,pins,radius,onpick){
  if(M.group)M.map.removeLayer(M.group);M.sel=null;M.marks=[];
  M.group=L.markerClusterGroup({maxClusterRadius:radius,disableClusteringAtZoom:16,showCoverageOnHover:false,spiderfyOnMaxZoom:false,animate:M.map.options.zoomAnimation,
    iconCreateFunction:function(g){var n=0;g.getAllChildMarkers().forEach(function(k){n+=k.o.f.length});return pinIcon(n,'grp',n>999?50:n>99?42:n>9?34:28)}});
  M.marks=pins.map(function(o){var k=L.marker(o.at,{icon:pinIcon(o.f.length),title:pinStreet(o)+', '+o.f.length+' fire'+(o.f.length===1?'':'s'),alt:pinStreet(o)+', '+mapName(o.d)+', '+o.f.length+' fire'+(o.f.length===1?'':'s')});k.o=o;k.on('click',function(){pinSelect(M,k);onpick(o,k)});return k});
  M.group.on('animationend',function(){pinLabels(M)});M.group.addLayers(M.marks);M.map.addLayer(M.group);pinLabels(M);
}
function pinSelect(M,k){if(M.sel)M.sel.setIcon(pinIcon(M.sel.o.f.length));M.sel=k||null;if(k)k.setIcon(pinIcon(k.o.f.length,'on',k.o.f.length>1?0:22))}

// ---- Every fire
function pinAll(){
  var yv=document.getElementById('map-yr').value||'all',c=curCounty,M=PMAPS['pins-all'];
  if(M&&M.county!==c){if(M.ro)M.ro.disconnect();M.map.remove();delete M.el._map;delete PMAPS['pins-all'];M=null}
  var first=!M;if(first){M=pinMap('pins-all',{});M.county=c;M.map.setView([40.8,-73.1],9)}
  M.map.invalidateSize({pan:false});
  if(M.yr!==yv){M.yr=yv;var r=pinList(c,yv);pinLayer(M,r.pins,46,pinInfo);pinInfo(null);
    var tot=(yv==='all'?getIPYrs().concat(getHYrs()):[+yv]).reduce(function(a,y){return a+getTotal(y)},0),left=tot-r.n;
    document.getElementById('pins-note').textContent=r.n.toLocaleString()+' of '+tot.toLocaleString()+' '+county().name+' fires shown. '+(left?left.toLocaleString()+' couldn\u2019t be placed. ':'')+'Pins mark the block or street, not the exact address.'}
  if(first){if(mapSel)pinFind(mapSel);else M.map.fitBounds(L.latLngBounds([].concat.apply([],lines(PG[c].land))),{padding:[14,14],animate:false})}
}
function pinInfo(o){document.getElementById('pins-info').innerHTML=o?dLogo(o.d)+'<div><b>'+esc(pinStreet(o))+'</b>, '+o.f.length+' fire'+(o.f.length===1?'':'s')+'<br>'+esc(mapName(o.d))+'<br><span class="p-d">'+pinDates(o)+'</span></div><div class="map-btns"><a class="map-see map-dp" href="'+esc(dHref(o.d,o.c))+'">Department page</a></div>':'Tap a pin to see its street, department and dates.'}
function pinFind(n){var M=PMAPS['pins-all'];if(!M)return;if(M.hl){M.map.removeLayer(M.hl);M.styled=M.styled.filter(function(s){return s!==M.hl});M.hl=null}if(!n)return;var d=PG[curCounty].deps[n];if(!d)return;
  M.hl=M.add(L.polygon(lines(d),{interactive:false}),function(){return{color:cssVar('--accent'),weight:2.5,fill:false}});M.map.fitBounds(pinBox(curCounty,n),{padding:[16,16]})}

// ---- One department
function pinDept(n,yr){
  var el=document.getElementById('pins-dept');if(!el)return;var M=el._map,c=curCounty,first=!M;if(first)M=pinMap('pins-dept',{lock:true,dept:n});
  var out=PG[c].deps[n],r=pinList(c,yr,n);
  if(first&&out)M.add(L.polygon(lines(out),{interactive:false}),function(){return{color:cssVar('--accent'),weight:1.6,opacity:.8,dashArray:'5 5',fill:false}});
  M.fit=function(){var b=r.pins.length?L.latLngBounds(r.pins.map(function(o){return o.at})):out?pinBox(c,n):null;if(b)M.map.fitBounds(b,{padding:[26,26],maxZoom:15,animate:false})};
  if(first)M.map.setView([40.8,-73.1],10);
  pinLayer(M,r.pins,24,function(o){var hit=deptMark(o.k);var box=document.getElementById('d-list');if(hit&&box&&box.scrollHeight>box.clientHeight+4)box.scrollTop=hit.offsetTop-box.offsetTop-40;if(M.pop){M.pop.innerHTML='<b>'+esc(pinStreet(o))+'</b><br>'+pinDates(o);M.pop.classList.add('on')}});
  M.map.invalidateSize({pan:false});M.fit();pinMarkList();
  var ex=fExpected({y:yr,m:null,dept:n,bat:''}),left=ex-r.n;document.getElementById('d-note').textContent=r.n+' of '+ex+' fires shown. '+(left?left+' couldn\u2019t be placed. ':'')+'Pins mark the block or street, not the exact address.'+(out?' The dashed line is the community outline, which is close to the fire district but not exact.':'');
}
// Note which fires in the list have no pin
function pinMarkList(){if(!PL)return;document.querySelectorAll('#d-list .fr').forEach(function(b){var k=b.getAttribute('data-k');if(!pinAt(curCounty,curDept,k.slice(0,4),k.slice(5,10),k.slice(11))&&!b.querySelector('small'))b.lastChild.insertAdjacentHTML('beforeend','<small>Not on the map</small>')})}
// A tap on the list opens its pin
function pinShow(key){var el=document.getElementById('pins-dept'),M=el&&el._map;if(!M||!M.marks)return;var k=M.marks.filter(function(x){return x.o.k.indexOf(key)>=0})[0];pinSelect(M,k);if(!k)return;M.group.zoomToShowLayer(k,function(){M.map.panTo(k.getLatLng())});if(M.small)el.scrollIntoView({block:'center',behavior:'smooth'})}
