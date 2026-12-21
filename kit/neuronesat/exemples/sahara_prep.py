import cv2, numpy as np, json
img=cv2.imread('/home/claude/dl/9e8029.jpg'); PPD=60
L0,L1,B0,B1=-90,50,-62,75
x0=(L0+180)*PPD; x1=(L1+180)*PPD; y0=(90-B1)*PPD; y1=(90-B0)*PPD
base=cv2.convertScaleAbs(img[y0:y1,x0:x1],alpha=1.08,beta=-8); del img
H,W=base.shape[:2]; print(W,H)
P=lambda lon,lat:((lon-L0)*60,(B1-lat)*60)
g=json.load(open('regions.geojson')); out={}
for f in g['features']:
    n=f['properties'].get('NAME')
    if n in ('SAHARA','AMAZON BASIN'):
        geo=f['geometry']; polys=geo['coordinates'] if geo['type']=='MultiPolygon' else [geo['coordinates']]
        out[n]=max((p[0] for p in polys),key=len)
json.dump(out,open('regions_sel.json','w'))
sah=out['SAHARA']
mask=np.zeros((H,W),np.uint8)
cv2.fillPoly(mask,[np.round(np.array([P(*q) for q in sah])).astype(np.int32)],255)
b,gg,r=[c.astype(np.int16) for c in cv2.split(base)]
water=((b-r)>15).astype(np.uint8)*255
mask=cv2.bitwise_and(mask,cv2.bitwise_not(water))
# wobble coast
rng=np.random.default_rng(5)
n1=cv2.resize(rng.random((H//120,W//120)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
din=cv2.distanceTransform(mask,cv2.DIST_L2,5); dout=cv2.distanceTransform(255-mask,cv2.DIST_L2,5)
sd=din-dout+(n1-0.5)*60
sea=(sd>0).astype(np.uint8)*255
sea=cv2.bitwise_or(cv2.bitwise_and(sea,cv2.bitwise_not(water)),np.zeros_like(sea))
x,y,w,h=cv2.boundingRect(sea); pad=100
X0,Y0,X1,Y1=x-pad,y-pad,x+w+pad,y+h+pad
sub=base[Y0:Y1,X0:X1].astype(np.float32); hh,ww=sub.shape[:2]
seam=sea[Y0:Y1,X0:X1]
# depth: distance from coast (sea + existing ocean counts as water)
allw=cv2.bitwise_or(seam,water[Y0:Y1,X0:X1])
dist=cv2.distanceTransform(seam,cv2.DIST_L2,5)
d=np.clip(dist/420,0,1)[...,None]**0.6
# ocean texture from deep Atlantic
xa,ya=map(int,P(-35,25)); xb,yb=map(int,P(-27,18))
patch=base[ya:yb,xa:xb].astype(np.float32); hp=patch-cv2.GaussianBlur(patch,(0,0),10)
ph,pw=hp.shape[:2]
tile=np.concatenate([np.concatenate([hp if (i+j)%2==0 else hp[::-1,::-1] for j in range(ww//pw+2)],1) for i in range(hh//ph+2)],0)[:hh,:ww]
deep=np.array([125,58,14],np.float32)
shelf=np.array([175,125,50],np.float32)
col=shelf*(1-d)+deep*d+tile*0.8
coast=np.exp(-(dist/5)**2)[...,None]*(seam[...,None]>0)
col=col*(1-0.3*coast)+np.array([200,195,170])*0.3*coast
m=cv2.GaussianBlur(seam.astype(np.float32)/255,(0,0),1.5)[...,None]
seaimg=base.copy(); seaimg[Y0:Y1,X0:X1]=np.clip(sub*(1-m)+col*m,0,255).astype(np.uint8)
# green sahara
mk=cv2.GaussianBlur(mask.astype(np.float32)/255,(0,0),40)[Y0:Y1,X0:X1][...,None]
lum=cv2.cvtColor(sub.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)[...,None]
n2=cv2.resize(rng.random((hh//400+2,ww//400+2)).astype(np.float32),(ww,hh),interpolation=cv2.INTER_CUBIC)
n3=cv2.resize(rng.random((hh//90+2,ww//90+2)).astype(np.float32),(ww,hh),interpolation=cv2.INTER_CUBIC)
latg=np.linspace(0,1,hh,dtype=np.float32)[:,None]
n2=np.clip(0.55*n2+0.25*n3+0.45*latg-0.1,0,1)[...,None]
green=np.array([45,110,70],np.float32)*(0.6+0.5*lum/255)*(0.8+0.4*n2)
dry_sav=np.array([60,130,135],np.float32)*(0.6+0.5*lum/255)
tex=(lum-cv2.GaussianBlur(lum[...,0],(0,0),6)[...,None])*1.2
k=np.clip((n2-0.25)*2.2,0,1)
gcol=green*k+dry_sav*(1-k)+tex
gimg_sub=sub*(1-mk*0.9)+gcol*mk*0.9
# lakes: Mega-Chad + a few
lakes=np.zeros((hh,ww),np.uint8)
def ell(lon,lat,rx,ry,ang=0):
    cx,cy=P(lon,lat); cv2.ellipse(lakes,(int(cx-X0),int(cy-Y0)),(int(rx*60),int(ry*60)),ang,0,360,255,-1)
ell(17.0,15.5,4.2,3.0,20); ell(15.5,17.8,2.0,1.2,-30); ell(25.5,20.0,1.0,0.6); ell(0.5,22.5,1.2,0.6,15); ell(-4,19,0.9,0.5)
ld=cv2.distanceTransform(lakes,cv2.DIST_L2,5)-cv2.distanceTransform(255-lakes,cv2.DIST_L2,5)
n4=cv2.resize(rng.random((hh//25+2,ww//25+2)).astype(np.float32),(ww,hh),interpolation=cv2.INTER_CUBIC)
lakes=((ld+(n4-0.5)*60)>0).astype(np.uint8)*255
lk=cv2.GaussianBlur(lakes.astype(np.float32)/255,(0,0),3)[...,None]
gimg_sub=gimg_sub*(1-lk)+np.array([130,80,25],np.float32)*lk
gimg=base.copy(); gimg[Y0:Y1,X0:X1]=np.clip(gimg_sub,0,255).astype(np.uint8)
cv2.imwrite('base.png',base); cv2.imwrite('sea.png',seaimg); cv2.imwrite('green.png',gimg)
fm=np.zeros((H,W),np.uint8); fm[Y0:Y1,X0:X1]=(m[...,0]*255).astype(np.uint8); cv2.imwrite('mask.png',fm)
for n,im in (('base',base),('sea',seaimg),('green',gimg)):
    for s,f in (('h',0.5),('q',0.25),('e',0.125)): cv2.imwrite(f'{n}_{s}.png',cv2.resize(im,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
xa,ya=map(int,P(-20,38)); xb,yb=map(int,P(40,8))
cv2.imwrite('prev.jpg',cv2.resize(np.vstack([base[ya:yb,xa:xb],seaimg[ya:yb,xa:xb],gimg[ya:yb,xa:xb]]),None,fx=0.18,fy=0.18))
