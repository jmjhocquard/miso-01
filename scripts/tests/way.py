# where bowl and ladle are on the page while he makes room, from the exported model and shots.json
import json,struct,numpy as np,math
b=open('scripts/exports/source/miso_raw.glb','rb').read(); n=struct.unpack('<I',b[12:16])[0]; g=json.loads(b[20:20+n]); B=b[28+n:]
def acc(i):
    a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]; k={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); return np.frombuffer(B,'<f4',a['count']*k,o).reshape(-1,k)
N=g['nodes']; par={c:i for i,x in enumerate(N) for c in x.get('children',[])}; name={x.get('name'):i for i,x in enumerate(N)}
an=next(a for a in g['animations'] if a['name']=='MakeRoom'); tr={}
for c in an['channels']: s=an['samplers'][c['sampler']]; tr[(c['target']['node'],c['target']['path'])]=(acc(s['input'])[:,0],acc(s['output']))
def loc(i,t):
    x=N[i]; T=np.array(x.get('translation',[0,0,0.])); R=np.array(x.get('rotation',[0,0,0,1.])); S=np.array(x.get('scale',[1,1,1.]))
    def at(p,d):
        if (i,p) not in tr: return d
        k,v=tr[(i,p)]; j=min(np.searchsorted(k,t+1e-6),len(k)-1); return v[j]
    T,R,S=at('translation',T),at('rotation',R),at('scale',S); x,y,z,w=R/np.linalg.norm(R); M=np.eye(4)
    M[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])*S; M[:3,3]=T; return M
def world(i,t):
    M=loc(i,t)
    while i in par: i=par[i]; M=loc(i,t)@M
    return M
bowl=next(i for k,i in name.items() if k and 'bowl' in k.lower() and i in {c['target']['node'] for c in an['channels']}); cup=name.get('DEF_ladle') or name['DEF_bean']
print('joints',N[bowl]['name'],N[cup]['name']); S=json.load(open('web/src/data/shots.json')); R0=world(bowl,0)
import sys
if len(sys.argv)>1: S['room']['tall'].update(size=float(sys.argv[1]),x=float(sys.argv[2]))
for shot,W,H,kind in (('room',1440,900,'wide'),('room',390,844,'tall'),('room',360,640,'tall'),('room',820,1180,'tall')):
    s=S[shot]; f=s[kind]; px=f['size']*H; r=math.radians(s['turn']); lo,hi,top=9e9,-9e9,9e9
    for q in range(0,168,2):
        for i,rad in ((bowl,.36),(cup,.12),(name['DEF_pod_2'],.07)):
            p=world(i,q/24)[:3,3]; a=np.array(s['at'])
            X=(p[0]-a[0])*math.cos(r)-(p[2]-a[2])*math.sin(r); x=W*(.5+f['x'])+X*px; lo=min(lo,x-rad*px); hi=max(hi,x+rad*px); top=min(top,H*(.5-f['y'])-(p[1]-a[1])*px)
    print(shot,W,H,'left edge',round(lo),'right edge',round(hi),'of',W,'ladle at',round(top))
p=[world(bowl,q/24)[:3,3] for q in range(0,168,6)]; print('way of the bowl x',round(min(x[0] for x in p),3),round(max(x[0] for x in p),3),'z',round(min(x[2] for x in p),3),round(max(x[2] for x in p),3))
