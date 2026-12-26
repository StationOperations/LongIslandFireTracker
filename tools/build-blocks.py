# Moves pins from the middle of the street to the middle of the right block.
# House numbers are private. They are read from a file kept outside this repo and are never written here.
# Only the middle of a block is saved. Short or nearly empty blocks are joined to the next ones on the same street first,
# so a pin can't be traced to one house.
# Needs what tools/build-locations.py needs, plus these in the same folder:
#   https://www2.census.gov/geo/tiger/TIGER2024/ADDRFEAT/tl_2024_36059_addrfeat.zip and tl_2024_36103_addrfeat.zip
# Run after build-locations.py, from the repo root:
#   CB_DIR=/path/to/folder NUMBERS=/private/path/numbers.json python tools/build-blocks.py
# numbers.json: {"county|department|YYYY-MM-DD|street as written in fire-details.json": "house number"}
import os,re,json,sys,math,runpy,collections,difflib,csv
B=runpy.run_path('tools/build-locations.py',run_name='lib')
norm,look,ll,m,shape,shp,ALIAS,fixes,G=(B[k] for k in ('norm','look','ll','m','shape','shp','ALIAS','fixes','G'))
from shapely.geometry import Point
from shapely.ops import unary_union,linemerge
from shapely.strtree import STRtree
MIN_LEN,MIN_HOMES,REACH=150,12,2000   # meters, possible addresses, meters past the department's area to look
src=os.path.abspath(os.environ['NUMBERS']); repo=os.path.abspath('.')
if src.startswith(repo+os.sep): raise SystemExit('Keep the house numbers outside the repo.')
NUM=json.load(open(src))
def hn(s):
    """House number as (prefix, number). 92-26 is ('92', 26)"""
    s=re.sub(r'\s','',s or '').split('&')[0]; r=re.match(r'^(?:(\d+)-)?(\d+)[A-Za-z]?$',s)
    return (r[1] or '',int(r[2])) if r else None
class Edge: pass
E={}; T={}
for c,f in (('nassau','36059'),('suffolk','36103')):
    L=[]
    for s in shp(f'tl_2024_{f}_addrfeat').iterShapeRecords():
        r=s.record; e=Edge(); e.id=r['TLID']; e.name=r['FULLNAME']; e.k=norm(r['FULLNAME'] or ''); e.g=m(shape(s.shape.__geo_interface__)); e.r=[]
        for a,b,p in ((r['LFROMHN'],r['LTOHN'],r['PARITYL']),(r['RFROMHN'],r['RTOHN'],r['PARITYR'])):
            a,b=hn(a),hn(b)
            if a and b and a[0]==b[0]: e.r.append((a[0],min(a[1],b[1]),max(a[1],b[1]),p))
        if e.k[1] and e.r: L.append(e)
    E[c]=L; T[c]=STRtree([e.g for e in L])
def gap(e,n):
    """0 if the number is on this block, otherwise how far off it is"""
    best=None
    for p,a,b,par in e.r:
        if p!=n[0]: continue
        g=0 if a<=n[1]<=b else min(abs(n[1]-a),abs(n[1]-b))
        if g==0 and par in 'EO' and par and (n[1]%2==0)!=(par=='E'): g=1
        best=g if best is None else min(best,g)
    return best
NEAR={}
def block(c,A,key,n):
    if id(A) not in NEAR: NEAR[id(A)]=[(e,e.g.distance(A)) for e in (E[c][i] for i in T[c].query(A.buffer(REACH))) if e.g.distance(A)<=REACH]
    d,b,t=key; pool=NEAR[id(A)]; dirok=lambda k:k[0]==d or not k[0] or not d
    tiers=(('exact',lambda k:k==key),('direction left off',lambda k:k[1:]==(b,t) and dirok(k)),('street type differs',lambda k:k[1]==b and dirok(k) and len(b)>2 and b not in B['DIR']),
           ('spelling',lambda k:len(b)>=5 and not re.search(r'\d',b) and not b.startswith('avenue') and k[2]==t and dirok(k) and k[1][0]==b[0] and difflib.SequenceMatcher(None,b,k[1]).ratio()>=.86))
    for slack in (1,40):       # the number is on the block, or in a small hole between blocks
        for how,ok in tiers:
            if slack>1 and how!='exact': continue
            # if the street exists here as written, don't swap it for one with a different ending
            if how=='street type differs' and any(D<=300 and e.k==key for e,D in pool): continue
            hit=[(gap(e,n),D,e) for e,D in pool if ok(e.k)]; hit=[h for h in hit if h[0] is not None and h[0]<=slack]
            # the weaker the match, the closer it has to be to the department's area
            far=250 if slack>1 else {'exact':REACH,'direction left off':1000,'street type differs':300,'spelling':REACH if len(b)>=8 else 700}[how]
            hit=[h for h in hit if h[1]<=far]
            if not hit: continue
            inside=[h for h in hit if h[1]<=250] or hit
            if inside[0][1]>250:
                q=min(h[1] for h in inside); inside=[h for h in inside if h[1]<=q+300]
            q=min(h[0] for h in inside); inside=[h for h in inside if h[0]==q]
            u=unary_union([h[2].g for h in inside])
            if len(inside)>1 and max(h[2].g.distance(inside[0][2].g) for h in inside)>350: return None,'number is on two streets with this name',''
            if how!='exact' and len({h[2].k for h in inside})>1: return None,'could be more than one street',''
            return inside,how if slack==1 else 'nearest block',inside[0][2].name
    return None,'number not found on this street',''
def widen(c,inside):
    """Join neighboring blocks of the same street until the stretch is long enough to be anonymous"""
    k=inside[0][2].k; got={h[2].id:h[2] for h in inside}
    while True:
        g=unary_union([e.g for e in got.values()]); homes=sum((b-a)//2+1 for e in got.values() for _,a,b,_ in e.r)
        if g.length>=MIN_LEN and homes>=MIN_HOMES: break
        add=[E[c][i] for i in T[c].query(g.buffer(15)) if E[c][i].k==k and E[c][i].id not in got and E[c][i].g.distance(g)<15]
        if not add: break
        for e in add: got[e.id]=e
    g=linemerge(g) if g.geom_type!='LineString' else g
    if g.geom_type=='LineString': p=g.interpolate(.5,normalized=True)
    else: p=B['middle'](g)
    return p,g.length,homes
out=json.load(open('fire-locations.json')); old=out['counties']; BL=out.get('blocks',{})
stat=collections.Counter(); moved=[]; rep=[]; have=set()
for c in G:
    for y in G[c]:
        for n,l in G[c][y].items():
            for md,s in l: have.add(f'{c}|{n}|{y}-{md}|{s}')
for key,num in NUM.items():
    if key not in have: stat['not in fire-details.json']+=1; continue
    c,n,day,s=key.split('|',3); A=look.get((c,n)); fx=fixes.get(c,{}).get(n,{}).get(s,s); was=old.get(c,{}).get(n,{}).get(s)
    st=fx if isinstance(fx,str) and fx else s; k=norm(st); k=ALIAS.get(k[1],k) if k[2] in ('','pkwy') else k; v=hn(num)
    if A is None or v is None or fx is None: hit,how,nm=None,'number could not be read' if fx is not None else 'hand fix says no pin',''
    else:
        hit,how,nm=block(c,A,k,v)
        if not hit and v[0]: hit,how,nm=block(c,A,k,('',int(v[0]+f'{v[1]:02d}')))   # 92-26 is sometimes stored as 9226
    if hit:
        p,ln,homes=widen(c,hit)
        if was and (ln<MIN_LEN or homes<MIN_HOMES):   # the whole street is this short, so its street pin already says as much as we should
            BL.get(c,{}).get(n,{}).pop(day+'|'+s,None); stat['short street, keeps its street pin']+=1; continue
        q=[round(x,4) for x in ll(p.x,p.y)]; BL.setdefault(c,{}).setdefault(n,{})[day+'|'+s]=q
        d=None
        if was: d=math.hypot((was[0]-q[0])*B['KY'],(was[1]-q[1])*B['KX']); moved.append(d)
        rep.append((c,n,day,s,how,nm,round(ln),homes,'' if d is None else round(d),round(p.distance(A))))
    else: BL.get(c,{}).get(n,{}).pop(day+'|'+s,None); rep.append((c,n,day,s,'NO BLOCK: '+how,'','','','' if was else 'no pin',''))
    stat[('block: ' if hit else 'no block: ')+how+('' if was else ' (had no pin)')]+=1
for c in list(BL):   # drop fires that are no longer listed
    for n in list(BL[c]):
        for k in list(BL[c][n]):
            if f'{c}|{n}|{k}' not in have: del BL[c][n][k]
out['blocks']=BL; out['note']='Approximate. Each point is the middle of a block or of the street inside the department area, not an address.'
json.dump(out,open('fire-locations.json','w'),separators=(',',':'),ensure_ascii=False)
for k,v in stat.most_common(): print(v,k)
moved.sort(); print('median move',round(moved[len(moved)//2]),'m, over 400 m:',sum(x>400 for x in moved),', over 1600 m:',sum(x>1600 for x in moved),'largest',round(moved[-1]))
if os.environ.get('REPORT'):
    w=csv.writer(open(os.environ['REPORT'],'w',newline='')); w.writerow('county department day street how matched stretch_m homes moved_m outside_m'.split()); w.writerows(rep)
