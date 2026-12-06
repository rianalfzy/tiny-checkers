# Tiny Checkers: alpha-beta+TT+capture quiescence, fixed nodes.
import json,os,sys,urllib.request
E=os.environ.get("MAKEFUN_ENV_URL") or sys.exit("MAKEFUN_ENV_URL unset")
def sq(r,f):
 return r*4+f//2 if 0<=r<8 and 0<=f<8 and (r+f)%2==0 else -1
NB=[];JP=[]
for i in range(32):
 r,f=i//4,(i%4)*2+(i//4)%2;nb=[];jp=[]
 for dr,df in((1,1),(1,-1),(-1,1),(-1,-1)):
  nb.append(sq(r+dr,f+df));jp.append(sq(r+2*dr,f+2*df))
 NB.append(nb);JP.append(jp)
PS=[0]*32
for i in range(32):
 r,f=i//4,(i%4)*2+(i//4)%2
 PS[i]=r*4+(6 if 2<=f<=5 else 0)+(4 if r==0 else 0)+(10 if r==6 else 0)
VAL={1:100,2:175,-1:-100,-2:-175}
def moves(b,s):
 caps=[];quiet=[]
 for i,p in enumerate(b):
  if p*s<=0:continue
  dirs=range(4) if abs(p)==2 else (0,1) if s>0 else (2,3)
  for d in dirs:
   n=NB[i][d]
   if n<0:continue
   if b[n]==0:quiet.append((i,n))
   elif b[n]*s<0 and JP[i][d]>=0 and b[JP[i][d]]==0:
    caps.append((i,d))
 if not caps:
  out=[]
  for i,n in quiet:
   c=list(b);p=c[i];c[i]=0
   c[n]=2*s if abs(p)==1 and n//4==(7 if s>0 else 0) else p
   out.append((tuple(c),0))
  return out
 out=[]
 def jump(bd,i,p,cap):
  extended=False
  dirs=range(4) if abs(p)==2 else (0,1) if s>0 else (2,3)
  for d in dirs:
   n=NB[i][d];j=JP[i][d]
   if n>=0 and j>=0 and bd[n]*s<0 and bd[j]==0:
    extended=True;c=list(bd);c[i]=0;c[n]=0
    if abs(p)==1 and j//4==(7 if s>0 else 0):
     c[j]=2*s;out.append((tuple(c),cap+1))
    else:
     c[j]=p;jump(tuple(c),j,p,cap+1)
  if not extended and cap:out.append((bd,cap))
 for i,d in caps:jump(b,i,b[i],0)
 return out
def ev(b):
 v=0
 for i,p in enumerate(b):
  if p==1:v+=100+PS[i]
  elif p==-1:v-=100+PS[31-i]
  elif p:v+=VAL[p]+(4 if 2<=i%8<=5 else 0)*(1 if p>0 else -1)
 return v
TT={};nodes=0
def search(b,s,depth,alpha,beta,nocap):
 global nodes;nodes+=1
 if nodes>14000:raise StopIteration
 if nocap>=40:return 0
 ms=moves(b,s)
 if not ms:return -100000-depth
 if depth<=0:
  if ms[0][1]==0:return s*ev(b)
  best=-10**9
  for nb,cap in ms:
   v=-search(nb,-s,0,-beta,-alpha,0)
   if v>best:best=v
   if best>alpha:alpha=best
   if alpha>=beta:break
  return best
 key=(b,s)
 t=TT.get(key)
 if t and t[0]>=depth:
  if t[2]==0:return t[1]
  if t[2]==1:alpha=max(alpha,t[1])
  else:beta=min(beta,t[1])
  if alpha>=beta:return t[1]
 ms.sort(key=lambda m:-m[1])
 best=-10**9;a0=alpha
 for nb,cap in ms:
  v=-search(nb,-s,depth-1,-beta,-alpha,0 if cap else nocap+1)
  if v>best:best=v
  if best>alpha:alpha=best
  if alpha>=beta:break
 TT[key]=(depth,best,0 if a0<best<beta else 1 if best>=beta else 2)
 return best
def choose(pos,legal):
 f,side,nocap=pos.split()
 mp={".":0,"b":1,"B":2,"w":-1,"W":-2}
 b=tuple(mp[c] for c in f);s=1 if side=="b" else -1
 want={}
 for mv in legal:
  c=list(b);path=[sq(int(mv[k+1])-1,ord(mv[k])-97) for k in range(0,len(mv),2)]
  p=c[path[0]];c[path[0]]=0
  for a,z in zip(path,path[1:]):
   if abs(z//4-a//4)==2:
    mid=sq((a//4+z//4)//2,((a%4)*2+(a//4)%2+(z%4)*2+(z//4)%2)//2);c[mid]=0
  c[path[-1]]=2*s if abs(p)==1 and path[-1]//4==(7 if s>0 else 0) else p
  want[tuple(c)]=mv
 global nodes
 best_mv=legal[0];depth=1
 while depth<=24:
  nodes=0;best=-10**9;bm=None;alpha=-10**9
  try:
   for nb,cap in sorted(moves(b,s),key=lambda m:-m[1]):
    v=-search(nb,-s,depth-1,-10**9,-alpha,0 if cap else int(nocap)+1)
    if v>best:best,bm=v,nb
    if best>alpha:alpha=best
  except StopIteration:break
  if bm in want:best_mv=want[bm]
  if nodes>7000:break
  depth+=1
 return best_mv
def post(path,body):
 req=urllib.request.Request(E+path,data=json.dumps(body).encode(),
  headers={"content-type":"application/json"})
 with urllib.request.urlopen(req) as r:return json.load(r)
while True:
 g=post("/game",{})
 if g["status"]=="done":break
 while g["status"]=="your_move":
  g=post("/move",{"game":g["game"],"move":choose(g["position"],g["legal_moves"])})
 print(g["game"],g.get("outcome"),g.get("reason"),file=sys.stderr)
