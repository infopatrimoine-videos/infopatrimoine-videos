import cv2, numpy as np, json
img=cv2.imread('/home/claude/dl/9e8029.jpg'); PPD=60
L0,L1,B0,B1=-130,30,-45,82
x0=(L0+180)*PPD; x1=(L1+180)*PPD; y0=(90-B1)*PPD; y1=(90-B0)*PPD
crop=cv2.convertScaleAbs(img[y0:y1,x0:x1],alpha=1.08,beta=-8); del img
H,W=crop.shape[:2]; print(W,H)
P=lambda lon,lat:((lon-L0)*60,(B1-lat)*60)
c=json.load(open('/home/claude/assets/countries.geojson'))
pan=None
for f in c['features']:
    if f['properties']['NAME']=='Panama':
        g=f['geometry']; polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
        pan=[p[0] for p in polys]
json.dump(pan,open('panama.json','w'))
mask=np.zeros((H,W),np.uint8)
for p in pan: cv2.fillPoly(mask,[np.round(np.array([P(*q) for q in p])).astype(np.int32)],255)
mask=cv2.dilate(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))
# water = existing sea pixels OR mask; depth from distance to land
b,g_,r=[ch.astype(np.int16) for ch in cv2.split(crop)]
water=((b-r)>15).astype(np.uint8)*255
sea=cv2.bitwise_or(water,mask)
sea=cv2.morphologyEx(sea,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
dist=cv2.distanceTransform(sea,cv2.DIST_L2,5)
depth=np.clip(dist/150,0,1)
# texture from deep Caribbean (lon -78..-72, lat 13..17)
xa,ya=map(int,P(-78,17)); xb,yb=map(int,P(-72,13))
patch=crop[ya:yb,xa:xb].astype(np.float32); hp=patch-cv2.GaussianBlur(patch,(0,0),10)
ph,pw=hp.shape[:2]
x0m,y0m,wm,hm=cv2.boundingRect(mask); pad=200
X0,Y0,X1,Y1=max(0,x0m-pad),max(0,y0m-pad),min(W,x0m+wm+pad),min(H,y0m+hm+pad)
sub=crop[Y0:Y1,X0:X1].astype(np.float32)
hh,ww=sub.shape[:2]
tile=np.concatenate([np.concatenate([hp if (i+j)%2==0 else hp[::-1,::-1] for j in range(ww//pw+2)],1) for i in range(hh//ph+2)],0)[:hh,:ww]
d=depth[Y0:Y1,X0:X1][...,None]**0.6
deep=np.array([95,40,8],np.float32); shelf=np.array([170,125,45],np.float32)
mk=mask[Y0:Y1,X0:X1]
small=cv2.resize(sub.astype(np.uint8),(ww//4,hh//4),interpolation=cv2.INTER_AREA)
known=cv2.bitwise_and(water[Y0:Y1,X0:X1],cv2.bitwise_not(cv2.dilate(mk,np.ones((25,25),np.uint8))))
known=cv2.erode(known,np.ones((9,9),np.uint8))
msmall=cv2.resize(cv2.bitwise_not(known),(ww//4,hh//4),interpolation=cv2.INTER_NEAREST)
inp=cv2.inpaint(small,msmall,15,cv2.INPAINT_TELEA)
inp=cv2.GaussianBlur(inp,(0,0),3)
low=cv2.resize(inp,(ww,hh),interpolation=cv2.INTER_CUBIC).astype(np.float32)
dd=cv2.distanceTransform(mk,cv2.DIST_L2,5)[...,None]
darken=1-0.25*np.clip(dd/120,0,1)
col=low*darken+tile*0.7
m=cv2.GaussianBlur(mask[Y0:Y1,X0:X1].astype(np.float32)/255,(0,0),1.5)[...,None]
flat=crop.copy()
flat[Y0:Y1,X0:X1]=np.clip(sub*(1-m)+col*m,0,255).astype(np.uint8)
cv2.imwrite('base.png',crop); cv2.imwrite('flat.png',flat); cv2.imwrite('mask.png',cv2.GaussianBlur(mask,(0,0),2))
for n,im in (('base',crop),('flat',flat)):
    for s,f in (('h',0.5),('q',0.25),('e',0.125)): cv2.imwrite(f'{n}_{s}.png',cv2.resize(im,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
xa,ya=map(int,P(-87,12)); xb,yb=map(int,P(-74,5))
cv2.imwrite('prev.jpg',np.vstack([crop[ya:yb,xa:xb],flat[ya:yb,xa:xb]]))
