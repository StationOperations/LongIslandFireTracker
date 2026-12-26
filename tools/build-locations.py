# Places each fire on its street and builds the files the pin maps use.
# The data has street names only, so a pin is the middle of that street inside the department's area.
# Needs Python with pyshp and shapely (pip install pyshp shapely).
# Download these from the U.S. Census Bureau (public domain) and unzip them into one folder:
#   https://www2.census.gov/geo/tiger/TIGER2024/ROADS/tl_2024_36059_roads.zip   (Nassau)
#   https://www2.census.gov/geo/tiger/TIGER2024/ROADS/tl_2024_36103_roads.zip   (Suffolk)
#   https://www2.census.gov/geo/tiger/TIGER2024/AREAWATER/tl_2024_36059_areawater.zip and tl_2024_36103_areawater.zip
#   https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_36_place_500k.zip
#   https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_36_cousub_500k.zip
# Run from the repo root:  CB_DIR=/path/to/folder python tools/build-locations.py
# Writes: fire-locations.json, map-geo.json, roads/*.json and tools/location-report.csv
# Hand fixes go in tools/location-fixes.json: {"county": {"department": {"street": [lat, lng], "Corrected name" or null}}}. null means never place it.
import json,re,math,os,csv,glob,difflib,collections,shapefile
from shapely.geometry import shape,LineString,Point,box
from shapely.ops import unary_union,linemerge
from shapely.prepared import prep
from shapely.strtree import STRtree
from shapely.affinity import affine_transform
CB=os.environ.get('CB_DIR','.')
def shp(n):
    for p in (f'{CB}/{n}.shp',f'{CB}/{n}/{n}.shp'):
        if os.path.exists(p): return shapefile.Reader(p,encoding='utf-8')
    raise SystemExit('Missing '+n)
# Work in meters around Long Island
KX=111320*math.cos(math.radians(40.8)); KY=111050; X0,Y0=-73.0,40.8
def m(g): return affine_transform(g,[KX,0,0,KY,-X0*KX,-Y0*KY])
def ll(x,y): return [round(y/KY+Y0,5),round(x/KX+X0,5)]
F=json.load(open('fires.json'))['counties']; G=json.load(open('fire-details.json'))['counties']
src=open('tools/build-map.py').read()
MAN=eval(re.search(r'^MAN=(\{.*?^\})',src,re.S|re.M)[1]); SKIP=eval(re.search(r'^SKIP=(\{.*?\})',src,re.M)[1])
CF={'059':'nassau','103':'suffolk'}
cous={'nassau':[],'suffolk':[]}
for s in shp('cb_2023_36_cousub_500k').iterShapeRecords():
    c=CF.get(s.record['COUNTYFP'])
    if c: cous[c].append(m(shape(s.shape.__geo_interface__)).buffer(0))
land={c:unary_union(v) for c,v in cous.items()}
# The town outlines include the bays. Take open water over about 5 acres out of the drawn background.
def dry(c,f):
    w=[]
    for s in shp(f'tl_2024_{f}_areawater').iterShapeRecords():
        if s.shape.shapeType:
            g=m(shape(s.shape.__geo_interface__)).buffer(0)
            if g.area>2e4: w.append(g)
    return land[c].difference(unary_union(w).buffer(1)).buffer(0)
places={'nassau':{},'suffolk':{}}
for s in shp('cb_2023_36_place_500k').iterShapeRecords():
    g=m(shape(s.shape.__geo_interface__)).buffer(0); pt=g.representative_point()
    for c in land:
        if land[c].contains(pt): places[c][s.record['NAME']]=g
def alpha(s): return re.sub(r'[^a-z]','',s.lower())
def spot(lat,lng,r): return Point((lng-X0)*KX,(lat-Y0)*KY).buffer(r)
# Where to look for departments the Fire map has no area for. Nothing is outlined for these.
LOOK={'330':lambda P:unary_union([P['Inwood'],P['Lawrence'],P['Woodmere']]).buffer(800),
 '130':lambda P:P['Floral Park'],
 '3-3-0':lambda P:unary_union([P['Brentwood'],P['North Bay Shore']]),
 '3-13-0':lambda P:unary_union([P['Ronkonkoma'],P['Lake Ronkonkoma'],P['Islandia'],P['Bohemia'],P['Holbrook']]),
 '3-16-0':lambda P:spot(40.6395,-73.185,900),'5-29-0':lambda P:spot(40.6500,-73.135,900),
 '5-28-0':lambda P:spot(40.6655,-73.068,1300),'5-27-0':lambda P:spot(40.6850,-73.004,1300)}
area={}; look={}
for c in ('nassau','suffolk'):
    P=places[c]; PN={alpha(k):k for k in P}; used=set(); asg={}
    for d in F[c]['departments']:
        name=d['name']; code=name.split(' ')[0]
        if code in MAN: lst=[p for p in MAN[code] if p in P]
        else:
            b=re.sub(r'^[\d/A-Z-]+\s+','',name); b=re.sub(r'\s+(Fire\b|F\.D\.|Co\.|Company).*','',b).strip(' ./')
            lst=[PN[alpha(b)]] if alpha(b) in PN else []
        lst=[p for p in lst if p not in used]; used|=set(lst); asg[name]=lst
    geo={n:unary_union([P[p] for p in l]) for n,l in asg.items() if l}
    for p,g in P.items():
        if p not in used and p not in SKIP: asg[min(geo,key=lambda n:geo[n].distance(g.centroid))].append(p)
    for n,l in asg.items():
        code=n.split(' ')[0]
        if l: area[c,n]=look[c,n]=unary_union([P[p] for p in l]).intersection(land[c])
        elif code in LOOK: look[c,n]=LOOK[code](P)

# ---- street names ----
TYPE={}
for ab,ws in {'ave':'avenue av aven avenu','st':'street str','rd':'road','dr':'drive driv drtive dive','ln':'lane','ct':'court courtt crt','pl':'place','blvd':'boulevard boul blv','ter':'terrace terr','cir':'circle cicle circ','path':'','hwy':'highway hiway hgwy','pkwy':'parkway pky','tpke':'turnpike tnpk tpk pike','expy':'expressway expwy','sq':'square','plz':'plaza','loop':'lp','cres':'crescent cresent','trl':'trail','way':'wy','walk':'','row':'','aly':'alley','byp':'bypass','ext':'extension','gate':'','hl':'hill','hls':'hills','hts':'heights','ldg':'landing lndg','mnr':'manor','pt':'point','xing':'crossing','cmns':'commons','gdns':'gardens','rdg':'ridge','holw':'hollow','vw':'view','cv':'cove','pond':'','run':'','grn':'green','grv':'grove','is':'island','bnd':'bend','oval':'','lk':'lake','est':'estates','ctr':'center centre','brg':'bridge','pass':'','mews':'','promenade':'prom','service rd':''}.items():
    for w in [ab]+ws.split(): TYPE[w]=ab
ORD=dict(zip('first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth'.split(),'1st 2nd 3rd 4th 5th 6th 7th 8th 9th 10th 11th 12th 13th 14th 15th 16th'.split()))
DIR={'north':'n','south':'s','east':'e','west':'w','n':'n','s':'s','e':'e','w':'w','no':'n','so':'s'}
def norm(s):
    """(direction, base words, street type)"""
    s=re.sub(r'\(.*?(\)|$)',' ',s).lower().replace('’',"'").replace("'",'')
    s=re.sub(r'\bl\.?\s?i\.?\s?e\.?\b','long island expy',s)
    s=re.sub(r'\b([nsew])\.(?=\S)',r'\1 ',s); s=re.sub(r'[^a-z0-9 ]',' ',s)
    w=s.split()
    r=re.match(r'^(?:ny |nys )?(?:state |county |co |cr |us )?(?:rte|route|rt|hwy|highway|rd|road)?\s*(\d+[a-z]?)(?: alt)?$',' '.join(w))
    if r and not re.fullmatch(r'\d+(st|nd|rd|th)',w[-1]): return ('','rte '+r[1],'')
    w=[ORD.get(x,x) for x in w]
    w=['mt' if x=='mount' else 'ft' if x=='fort' else 'mc' if x=='mac' and i==0 else x for i,x in enumerate(w)]
    if w and w[0]=='saint': w[0]='st'
    d=''; 
    if len(w)>1 and w[0] in DIR and not (len(w)==2 and w[1] in TYPE): d=DIR[w[0]]; w=w[1:]
    if len(w)>1 and w[-1] in DIR and (w[-2] in TYPE or len(w)>2): d=d or DIR[w[-1]]; w=w[:-1]
    if w and w[0]=='saint': w[0]='st'
    if len(w)>1 and w[0]=='ave': w[0]='avenue' # Ave A is Avenue A
    t=''
    if len(w)>1 and w[-1] in TYPE: t=TYPE[w[-1]]; w=w[:-1]
    # Shorten type words left inside the name the same way on both sides, except a leading St. (Saint)
    w=[x if i==0 else DIR.get(x,TYPE.get(x,x)) for i,x in enumerate(w)]
    return (d,''.join(w),t)
roads={}
for c,f in (('nassau','36059'),('suffolk','36103')):
    R=[]
    for s in shp(f'tl_2024_{f}_roads').iterShapeRecords():
        g=m(shape(s.shape.__geo_interface__)); n=(s.record['FULLNAME'] or '').strip()
        R.append((n,s.record['MTFCC'],g,norm(n) if n else ('','','')))
    roads[c]=R
ALIAS={'motor':('','vanderbiltmotor','pkwy'),'lie':('','longisland','expy')}
def cluster(gs,gap=400):
    gs=list(gs); out=[]
    while gs:
        cur=[gs.pop()]; k=True
        while k:
            k=False; u=unary_union(cur)
            for g in gs[:]:
                if u.distance(g)<=gap: cur.append(g); gs.remove(g); k=True
        out.append(unary_union(cur))
    return sorted(out,key=lambda g:-g.length)
def middle(g):
    """The point on the road closest to its center"""
    p=g.interpolate(g.project(g.centroid)) if g.geom_type=='LineString' else min((l.interpolate(l.project(g.centroid)) for l in getattr(g,'geoms',[g])),key=lambda q:q.distance(g.centroid))
    return p
NEAR={}; REACH=2000 # meters past the area to look, since fire districts don't follow village lines
def find(c,A,key,tree):
    """Best matching road near area A. Returns (geometry, how, name) or (None, why, '')"""
    d,b,t=key; R=roads[c]
    if id(A) not in NEAR:
        B=A.buffer(250); P=prep(B); Q=prep(A.simplify(50).buffer(REACH))
        NEAR[id(A)]=(B,[i for i in tree.query(B) if R[i][3][1] and P.intersects(R[i][2])],[i for i in tree.query(A.buffer(REACH)) if R[i][3][1] and Q.intersects(R[i][2])])
    B,inn,near=NEAR[id(A)]
    def pick(idx,how,clip):
        if not idx: return None
        cl=cluster([R[i][2].intersection(B) if clip else R[i][2] for i in idx])
        cl=[g for g in cl if g.length>0]
        if not cl: return None
        if len(cl)>1:
            if clip:
                if cl[0].length<2*cl[1].length: return (None,'two streets with this name','')
            else:
                cl.sort(key=A.distance)
                if A.distance(cl[1])<A.distance(cl[0])+800: return (None,'two streets with this name nearby','')
        if not clip: cl[0]=cl[0].intersection(A.buffer(A.distance(cl[0])+400)) # only the stretch closest to the area
        return (cl[0],how,R[idx[0]][0])
    same=lambda idx,f:[i for i in idx if f(R[i][3])]
    exact=lambda k:k==(d,b,t)
    names=lambda idx:{R[i][3] for i in idx}
    # 1 exact name  2 exact name just outside the area  3 direction missing on one side  4 street type differs  5 spelling
    r=pick(same(inn,exact),'exact',True)
    if r: return r
    far=pick(same(near,exact),'exact, nearby',False)
    if far and (far[0] is None or far[0].distance(A)<=600): return far
    r=weak(A,d,b,t,inn,R,same,names,pick)
    if r[0] is not None: return r
    if far and any(R[i][3][1]==b for i in inn): return (None,'could be more than one street','')
    return far or r
def weak(A,d,b,t,inn,R,same,names,pick):
    nodir=same(inn,lambda k:k[1:]==(b,t) and (not k[0] or not d))
    if nodir and len(names(nodir))==1: return pick(nodir,'direction left off',True)
    if nodir and not d and {k[0] for k in names(nodir)} in ({'n','s'},{'e','w'}): return pick(nodir,'direction left off',True)
    typ=same(inn,lambda k:k[1]==b and (k[0]==d or not k[0] or not d) and len(b)>2 and b not in DIR)
    if typ and len({k[1:] for k in names(typ)})==1: return pick(typ,'street type differs',True)
    if len(b)>=5 and not re.search(r'\d',b) and not b.startswith('avenue'):
        cand={}
        for i in inn:
            k=R[i][3]
            if k[2]==t and (k[0]==d or not k[0] or not d) and k[1][0]==b[0]:
                q=difflib.SequenceMatcher(None,b,k[1]).ratio()
                if q>=.86: cand.setdefault(k[1],[q,[]])[1].append(i)
        best=sorted(cand.values(),key=lambda x:-x[0])
        if best and (len(best)==1 or best[0][0]-best[1][0]>.05): return pick(best[0][1],'spelling',True)
        if len(best)>1: return (None,'could be more than one street','')
    return (None,'no street with this name','')
fixes=json.load(open('tools/location-fixes.json')) if os.path.exists('tools/location-fixes.json') else {}
out={}; TREE={}; rep=[]; stat=collections.Counter()
for c in G:
    tree=TREE[c]=STRtree([r[2] for r in roads[c]]); out[c]={}; need=collections.Counter()
    for y in G[c]:
        for n,l in G[c][y].items():
            for _,s in l: need[n,s]+=1
    for (n,s),k in sorted(need.items()):
        res=None; how='no street listed'; nm=''; away=0
        fx=fixes.get(c,{}).get(n,{})
        fix=fx.get(s,''); st=fix if isinstance(fix,str) and fix else s
        if s in fx and not isinstance(fix,str): res=fix; how='hand fix'
        elif st.strip():
            A=look.get((c,n))
            if A is None: how='no area'
            else:
                parts=[p for p in re.split(r'\s*(?:&|/|\band\b|\bbetween\b|\bcorner of\b|\bnear\b)\s*',re.sub(r'\(.*?(\)|$)','',st)) if p.strip()]
                if 'heese hollow' in st.lower(): parts=['Bread and Cheese Hollow Rd']
                hits=[find(c,A,ALIAS.get(norm(p)[1],norm(p)) if norm(p)[2] in('','pkwy') else norm(p),tree) for p in parts] or [(None,'no street listed','')]
                g,how,nm=hits[0]
                if len(hits)>1 and g is not None and hits[1][0] is not None and g.distance(hits[1][0])<60:
                    p=min(getattr(g,'geoms',[g]),key=lambda q:q.distance(hits[1][0])); q=p.interpolate(p.project(hits[1][0].centroid)) if not p.intersects(hits[1][0]) else p.intersection(hits[1][0]).representative_point()
                    res=ll(q.x,q.y); how='intersection'; away=0
                elif g is not None: q=middle(g); res=ll(q.x,q.y); away=round(q.distance(A))
        stat[c,how if res else 'UNPLACED: '+how]+=k
        if res: out[c].setdefault(n,{})[s]=res
        rep.append([c,n,s,k,'yes' if res else 'no',how,nm]+(res or ['',''])+[away if res else ''])
def flat(g,tol):
    # lat,lng pairs as whole numbers (1/100000 degree), each stored as the change from the last
    o=[]
    parts=getattr(g.simplify(tol),'geoms',[g.simplify(tol)])
    for l in [q for p in parts for q in ([p] if p.geom_type=='LineString' else [p.exterior]+list(p.interiors))]:
        a=[];px=py=0
        for x,y in l.coords:
            q=ll(x,y); y1,x1=round(q[0]*1e5),round(q[1]*1e5); a+=[y1-py,x1-px]; py,px=y1,x1
        if len(a)>=4: o.append(a)
    return o
def polys(g,small): return unary_union([p for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' and p.area>small])
if __name__=='__main__':
    MAIN=('S1100','S1200'); KEEP=MAIN+('S1400','S1740','S1500','S1640','S1710','S1730')
    try: DRY={c:dry(c,f) for c,f in (('nassau','36059'),('suffolk','36103'))}
    except SystemExit as e: DRY=land; print(e,'- the bays will be drawn as land')
    geo={}
    for c in G:
        by=collections.defaultdict(list)
        for n,t,g,k in roads[c]:
            if t in MAIN: by[n,t].append(g)
        geo[c]={'all':flat(polys(land[c],2e4),12),'land':flat(polys(DRY[c],2e4),12),'deps':{n:flat(polys(a,1e4),15) for (cc,n),a in area.items() if cc==c},
         'roads':[[n,1 if t=='S1100' else 0,flat(linemerge(unary_union(v)) if len(v)>1 else v[0],12)] for (n,t),v in sorted(by.items())]}
    json.dump(geo,open('map-geo.json','w'),separators=(',',':'))
    os.makedirs('roads',exist_ok=True)
    for f in glob.glob('roads/*.json'): os.remove(f)
    for (c,n),A in look.items():
        B=A.simplify(30).buffer(400); Q=prep(B); by=collections.defaultdict(list)
        for i in TREE[c].query(B):
            nm,t,g,k=roads[c][i]
            if t in KEEP and Q.intersects(g): by[nm,1 if t in MAIN else 0].append(g)
        json.dump([[nm,t,flat(linemerge(unary_union(v)) if len(v)>1 else v[0],4)] for (nm,t),v in sorted(by.items())],open(f"roads/{c}-{n.split(' ')[0]}.json",'w'),separators=(',',':'))
    # Block pins come from tools/build-blocks.py and are kept as they are
    new={'note':'Approximate. Each point is the middle of a block or of the street inside the department area, not an address.','counties':out}
    if os.path.exists('fire-locations.json'):
        b=json.load(open('fire-locations.json')).get('blocks')
        if b: new['blocks']=b
    json.dump(new,open('fire-locations.json','w'),separators=(',',':'),ensure_ascii=False)
    w=csv.writer(open('tools/location-report.csv','w',newline='')); w.writerow(['county','department','street','fires','placed','how','matched to','lat','lng','meters outside area']); w.writerows(rep)
    for k,v in sorted(stat.items()): print(k,v)
    T=sum(stat.values()); U=sum(v for k,v in stat.items() if k[1].startswith('UNPL')); print('placed',T-U,'of',T,round(100*(T-U)/T,1),'%')
