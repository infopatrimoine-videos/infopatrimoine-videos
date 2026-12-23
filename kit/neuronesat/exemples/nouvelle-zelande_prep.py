# Nouvelle-Zélande : fenêtre Blue Marble 150°E -> 195°E (antiméridien recollé), corrigée en latitude (cos 41°)
import cv2, numpy as np, json, math
img=cv2.imread('/home/claude/dl/9e8029.jpg'); PPD=60
K=math.cos(math.radians(41)); PY=PPD/K
L0,L1,B0,B1=150,195,-60,-14
y0=(90-B1)*PPD; y1=(90-B0)*PPD
a=img[y0:y1,(L0+180)*PPD:360*PPD]; b=img[y0:y1,0:(L1-180)*PPD]
crop=cv2.convertScaleAbs(np.hstack([a,b]),alpha=1.08,beta=-8); del img,a,b
base=cv2.resize(crop,(crop.shape[1],int(round((B1-B0)*PY))),interpolation=cv2.INTER_CUBIC); del crop
H,W=base.shape[:2]; print(W,H,PY)
P=lambda lon,lat:((lon-L0)*PPD,(B1-lat)*PY)
c=json.load(open('/home/claude/assets/countries.geojson'))
polys=[]
for f in c['features']:
    if f['properties']['NAME']=='New Zealand':
        for p in f['geometry']['coordinates']:
            p=[[q[0]+360 if q[0]<0 else q[0],q[1]] for q in p[0]]
            if max(q[1] for q in p)<-30: polys.append(p)
json.dump(polys,open('nz.json','w')); print(len(polys),[len(p) for p in polys])
mask=np.zeros((H,W),np.uint8)
for p in polys: cv2.fillPoly(mask,[np.round(np.array([P(*q) for q in p])).astype(np.int32)],255)
mask=cv2.dilate(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))
b,g_,r=[ch.astype(np.int16) for ch in cv2.split(base)]
water=((b-r)>15).astype(np.uint8)*255
x,y,w,h=cv2.boundingRect(mask); pad=220
X0,Y0,X1,Y1=max(0,x-pad),max(0,y-pad),min(W,x+w+pad),min(H,y+h+pad)
sub=base[Y0:Y1,X0:X1]; hh,ww=sub.shape[:2]; mk=mask[Y0:Y1,X0:X1]
known=cv2.bitwise_and(water[Y0:Y1,X0:X1],cv2.bitwise_not(cv2.dilate(mk,np.ones((31,31),np.uint8))))
known=cv2.erode(known,np.ones((7,7),np.uint8))
s=4
small=cv2.resize(sub,(ww//s,hh//s),interpolation=cv2.INTER_AREA)
ms=cv2.resize(cv2.bitwise_not(known),(ww//s,hh//s),interpolation=cv2.INTER_NEAREST)
inp=cv2.inpaint(small,ms,14,cv2.INPAINT_TELEA)
inp=cv2.GaussianBlur(inp,(0,0),3)
low=cv2.resize(inp,(ww,hh),interpolation=cv2.INTER_CUBIC).astype(np.float32)
xa,ya=map(int,P(158,-44)); xb,yb=map(int,P(163,-48))
patch=base[ya:yb,xa:xb].astype(np.float32); hp=patch-cv2.GaussianBlur(patch,(0,0),10)
ph,pw=hp.shape[:2]
tile=np.concatenate([np.concatenate([hp if (i+j)%2==0 else hp[::-1,::-1] for j in range(ww//pw+2)],1) for i in range(hh//ph+2)],0)[:hh,:ww]
dd=cv2.distanceTransform(mk,cv2.DIST_L2,5)[...,None]
col=low*(1+0.05*np.clip(dd/120,0,1))+tile*0.6
m=cv2.GaussianBlur(mk.astype(np.float32)/255,(0,0),2)[...,None]
sea=base.copy(); sea[Y0:Y1,X0:X1]=np.clip(sub*(1-m)+col*m,0,255).astype(np.uint8)
cv2.imwrite('base.png',base); cv2.imwrite('sea.png',sea); cv2.imwrite('mask.png',cv2.GaussianBlur(mask,(0,0),2))
for n,im in (('base',base),('sea',sea)):
    for sfx,f in (('h',0.5),('q',0.25)): cv2.imwrite(f'{n}_{sfx}.png',cv2.resize(im,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
xa,ya=map(int,P(164,-33)); xb,yb=map(int,P(180,-48))
cv2.imwrite('prev.jpg',cv2.resize(np.hstack([base[ya:yb,xa:xb],sea[ya:yb,xa:xb]]),None,fx=0.4,fy=0.4))
