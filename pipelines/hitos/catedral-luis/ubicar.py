import numpy as np,json,re
from PIL import Image,ImageDraw
d=json.load(open('obj.json'));O=[o for o in d['O'] if 'cam' not in o]
P=np.fromfile('pos.f32',np.float32).reshape(-1,3);I=np.fromfile('idx.u32',np.uint32)
S=2 # px/m
N=1024*S
# catastro
v=np.fromfile('/tmp/w/dir/plaza.bin',np.float32);m=json.load(open('/tmp/w/dir/marco.json'))
import sys;sys.path.insert(0,'/tmp/w/dir')
import math
def xy(lo,la):
    s=math.sin(math.radians(la)); return ((lo+180)/360-m['X0'])*m['C'], ((.5-math.log((1+s)/(1-s))/(4*math.pi))-m['Y0'])*m['C']
cx,cy=xy(-74.0750288,4.5977906); k=math.cos(math.radians(4.5977906))/math.cos(math.radians(4.62)) # metros reales
A=Image.new('L',(N,N));dr=ImageDraw.Draw(A);i=0
while i<len(v):
    n=int(v[i]);p=v[i+3:i+3+2*n].reshape(-1,2);i+=3+2*n
    q=((p-[cx,cy])*k*S+N/2)
    if q.max()<0 or q.min()>N or q[:,0].max()<0 or q[:,1].max()<0: continue
    dr.polygon([tuple(t) for t in q],fill=255)
A=np.asarray(A)/255.;A.astype(np.uint8).tofile('cat.u8')
T=[]
for o in O:
    if 'OSM' in o['n'] and 'roof' not in o['n']:
        t=P[o['v0']+I[o['i0']:o['i0']+o['ni']]].reshape(-1,3,3)[:,:,[0,2]]; T.append(t)
T=np.concatenate(T);print(len(T))
FA=np.fft.rfft2(A-A.mean())
def mask(phi):
    c,s=math.cos(phi),math.sin(phi);X=T[...,0];Z=T[...,1]
    e=-c*X+s*Z;y=-s*X-c*Z
    im=Image.new('L',(N,N));dr=ImageDraw.Draw(im)
    q=np.stack([e,y],-1)*S+N/2
    for t in q: dr.polygon([tuple(a) for a in t],fill=255)
    return np.asarray(im)/255.
best=[]
def prueba(deg):
    B=mask(math.radians(deg));c=np.fft.irfft2(FA*np.conj(np.fft.rfft2(B-B.mean())),s=(N,N))
    w=60*S;c2=np.roll(c,(w,w),(0,1))[:2*w,:2*w];j=np.unravel_index(c2.argmax(),c2.shape)
    return c2.max()/math.sqrt(A.var()*N*N*B.var()*N*N),deg,(j[1]-w)/S,(j[0]-w)/S
r=max(prueba(x) for x in range(270,316,2));print(r)
r=max(prueba(r[1]+x/4) for x in range(-8,9));print(r)
r=max(prueba(r[1]+x/20) for x in range(-5,6));print(r)
json.dump({'phi':r[1],'dx':r[2],'dy':r[3]},open('fit0.json','w'))
fi=r
ov=np.zeros((N,N,3),np.uint8);ov[...,0]=A*255;b=mask(math.radians(fi[1]));b=np.roll(b,(int(fi[3]*S),int(fi[2]*S)),(0,1));ov[...,1]=b*255;ov[...,2]=b*120
Image.fromarray(ov).crop((N//2-900,N//2-900,N//2+900,N//2+900)).resize((1200,1200)).save('ov.png')
