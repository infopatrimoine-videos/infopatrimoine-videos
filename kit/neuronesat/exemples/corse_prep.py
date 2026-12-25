# Corse : fenêtre Blue Marble corrigée en latitude (étirement vertical 1/cos 42°)
import cv2, numpy as np, json, math
img=cv2.imread('/home/claude/dl/9e8029.jpg'); PPD=60
K=math.cos(math.radians(42)); PY=PPD/K
L0,L1,B0,B1=-12,28,18,66
x0=(L0+180)*PPD; x1=(L1+180)*PPD; y0=(90-B1)*PPD; y1=(90-B0)*PPD
crop=cv2.convertScaleAbs(img[y0:y1,x0:x1],alpha=1.08,beta=-8); del img
base=cv2.resize(crop,(crop.shape[1],int(round((B1-B0)*PY))),interpolation=cv2.INTER_CUBIC); del crop
H,W=base.shape[:2]; print(W,H,PY)
P=lambda lon,lat:((lon-L0)*PPD,(B1-lat)*PY)
c=json.load(open('/home/claude/assets/countries.geojson'))
polys=[]
for f in c['features']:
    if f['properties']['NAME']=='France':
        g=f['geometry']
        for p in (g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]):
            a=np.array(p[0]); 
            if 8<a[:,0].mean()<10 and 41<a[:,1].mean()<43.2: polys.append(p[0])
json.dump(polys,open('corse.json','w')); print(len(polys),[len(p) for p in polys])
mask=np.zeros((H,W),np.uint8)
for p in polys: cv2.fillPoly(mask,[np.round(np.array([P(*q) for q in p])).astype(np.int32)],255)
mask=cv2.dilate(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
b,g_,r=[ch.astype(np.int16) for ch in cv2.split(base)]
water=((b-r)>15).astype(np.uint8)*255
x,y,w,h=cv2.boundingRect(mask); pad=160
X0,Y0,X1,Y1=max(0,x-pad),max(0,y-pad),min(W,x+w+pad),min(H,y+h+pad)
sub=base[Y0:Y1,X0:X1]; hh,ww=sub.shape[:2]; mk=mask[Y0:Y1,X0:X1]
ring=cv2.bitwise_and(cv2.dilate(mk,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(71,71))),cv2.bitwise_not(cv2.dilate(mk,np.ones((15,15),np.uint8))))
known=cv2.bitwise_and(water[Y0:Y1,X0:X1],ring)
known=cv2.erode(known,np.ones((5,5),np.uint8))
s=4
small=cv2.resize(sub,(ww//s,hh//s),interpolation=cv2.INTER_AREA)
ms=cv2.resize(cv2.bitwise_not(known),(ww//s,hh//s),interpolation=cv2.INTER_NEAREST)
inp=cv2.inpaint(small,ms,12,cv2.INPAINT_TELEA)
inp=cv2.GaussianBlur(inp,(0,0),2.5)
low=cv2.resize(inp,(ww,hh),interpolation=cv2.INTER_CUBIC).astype(np.float32)
xa,ya=map(int,P(5.5,41.5)); xb,yb=map(int,P(7.5,40))
patch=base[ya:yb,xa:xb].astype(np.float32); hp=patch-cv2.GaussianBlur(patch,(0,0),10)
ph,pw=hp.shape[:2]
tile=np.concatenate([np.concatenate([hp if (i+j)%2==0 else hp[::-1,::-1] for j in range(ww//pw+2)],1) for i in range(hh//ph+2)],0)[:hh,:ww]
dd=cv2.distanceTransform(mk,cv2.DIST_L2,5)[...,None]
kr=known>0
shelf=np.median(sub[kr],axis=0).astype(np.float32)
deep=np.median(base[ya:yb,xa:xb].reshape(-1,3),axis=0).astype(np.float32)
u=np.clip(dd/40,0,1)**0.9
grad=shelf[None,None,:]*(1-u)+deep[None,None,:]*u
grad=cv2.GaussianBlur(grad,(0,0),6)
col=grad*0.7+low*0.3+tile*0.7
print('shelf',shelf,'deep',deep)
m=cv2.GaussianBlur(mk.astype(np.float32)/255,(0,0),1.5)[...,None]
sea=base.copy(); sea[Y0:Y1,X0:X1]=np.clip(sub*(1-m)+col*m,0,255).astype(np.uint8)
cv2.imwrite('base.png',base); cv2.imwrite('sea.png',sea); cv2.imwrite('mask.png',cv2.GaussianBlur(mask,(0,0),2))
for n,im in (('base',base),('sea',sea)):
    for sfx,f in (('h',0.5),('q',0.25),('e',0.125)): cv2.imwrite(f'{n}_{sfx}.png',cv2.resize(im,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
xa,ya=map(int,P(7,44)); xb,yb=map(int,P(11,40.5))
cv2.imwrite('prev.jpg',np.hstack([base[ya:yb,xa:xb],sea[ya:yb,xa:xb]]))
