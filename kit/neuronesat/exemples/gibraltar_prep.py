import cv2, numpy as np
img=cv2.imread('/home/claude/dl/9e8029.jpg'); PPD=60
L0,L1,B0,B1=-20,50,-5,80
x0=(L0+180)*PPD; x1=(L1+180)*PPD; y0=(90-B1)*PPD; y1=(90-B0)*PPD
base=cv2.convertScaleAbs(img[y0:y1,x0:x1],alpha=1.08,beta=-8); del img
H,W=base.shape[:2]
P=lambda lon,lat:(int(round((lon-L0)*60)),int(round((B1-lat)*60)))
b,g,r=[c.astype(np.int16) for c in cv2.split(base)]
water=(((b-r)>15)).astype(np.uint8)*255
# --- strait fill
strait=np.zeros((H,W),np.uint8)
poly=np.array([P(-6.05,36.25),P(-5.25,36.25),P(-5.1,35.95),P(-5.25,35.72),P(-6.05,35.72)],np.int32)
cv2.fillPoly(strait,[poly],255)
fillm=cv2.bitwise_and(strait,water)
x,y,w,h=cv2.boundingRect(strait); pad=80
X0,Y0,X1,Y1=x-pad,y-pad,x+w+pad,y+h+pad
sub=base[Y0:Y1,X0:X1].copy()
known_land=cv2.bitwise_not(water[Y0:Y1,X0:X1])
inmask=cv2.bitwise_not(cv2.erode(known_land,np.ones((5,5),np.uint8)))
inp=cv2.inpaint(sub,inmask,9,cv2.INPAINT_TELEA)
# add land texture
land=base[P(-5.0,35.5)[1]:P(-5.0,35.0)[1],P(-5.6,35.5)[0]:P(-4.6,35.5)[0]].astype(np.float32)
hp=land-cv2.GaussianBlur(land,(0,0),4)
hp=cv2.resize(hp,(X1-X0,Y1-Y0))
fm=cv2.GaussianBlur(fillm[Y0:Y1,X0:X1].astype(np.float32)/255,(0,0),1.2)[...,None]
closed=base.copy()
closed[Y0:Y1,X0:X1]=np.clip(sub*(1-fm)+(inp+hp*1.6)*fm,0,255).astype(np.uint8)
smask=np.zeros((H,W),np.uint8); smask[Y0:Y1,X0:X1]=(fm[...,0]*255).astype(np.uint8)
# --- Mediterranean mask by flood fill on water (strait closed, Dardanelles cut)
wm=water.copy(); wm[fillm>0]=0
cv2.line(wm,P(26.1,40.0),P(26.9,40.6),0,12)   # Dardanelles
cv2.line(wm,P(32.2,31.4),P(32.7,29.8),0,12)   # Suez
ff=wm.copy(); m2=np.zeros((H+2,W+2),np.uint8)
cv2.floodFill(ff,m2,P(18,35),128)
med=(ff==128).astype(np.uint8)*255
med=cv2.morphologyEx(med,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
print('med px',(med>0).sum())
# --- depth proxy: darker = deeper
lum=cv2.cvtColor(base,cv2.COLOR_BGR2GRAY).astype(np.float32)
lum=cv2.GaussianBlur(lum,(0,0),4)
rng=np.random.default_rng(1)
noise=cv2.resize(rng.random((H//40,W//40)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
dep=-lum+noise*6
# distance from coast also adds depth (shelves)
dist=cv2.distanceTransform(med,cv2.DIST_L2,5)
dep=dep+np.clip(dist,0,60)*0.25
vals=dep[med>0]
order=np.argsort(vals); rank=np.empty_like(vals); rank[order]=np.linspace(0,1,len(vals))
R=np.full((H,W),2.0,np.float32); R[med>0]=rank   # 0 shallow -> 1 deep ; outside med = 2 (never dries)
R[med>0]=cv2.GaussianBlur(R,(0,0),1.5)[med>0]
np.save('rank.npy',R.astype(np.float16))
# --- dry seabed image
D=cv2.GaussianBlur(-lum,(0,0),6)
gx=cv2.Sobel(D,cv2.CV_32F,1,0,ksize=5); gy=cv2.Sobel(D,cv2.CV_32F,0,1,ksize=5)
shade=np.clip(0.85+(-gx+gy)*0.0026,0.65,1.18)[...,None]
rr=np.clip(R,0,1)[...,None]
sand=np.array([105,150,185],np.float32); mid=np.array([140,165,180],np.float32); salt=np.array([225,232,236],np.float32)
col=np.where(rr<0.5, sand*(1-rr*2)+mid*(rr*2), mid*(1-(rr-0.5)*2)+salt*((rr-0.5)*2))
tex=(lum-cv2.GaussianBlur(lum,(0,0),2))[...,None]*0.0
grain=(cv2.resize(rng.random((H//3,W//3)).astype(np.float32),(W,H))-0.5)[...,None]*18
dry=np.clip(col*shade+grain,0,255).astype(np.uint8)
mm=(med>0)[...,None]
dry=np.where(mm,dry,closed)
cv2.imwrite('base_open.png',base); cv2.imwrite('base_closed.png',closed); cv2.imwrite('dry.png',dry); cv2.imwrite('smask.png',smask)
for n,im in (('base_open',base),('base_closed',closed),('dry',dry)):
    for s,f in (('h',0.5),('q',0.25)): cv2.imwrite(f'{n}_{s}.png',cv2.resize(im,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
# previews
xa,ya=P(-7,37); xb,yb=P(-4,34.8)
cv2.imwrite('prev_strait.jpg',cv2.resize(np.hstack([base[ya:yb,xa:xb],closed[ya:yb,xa:xb]]),None,fx=2,fy=2))
xa,ya=P(-6,46.5); xb,yb=P(37,30)
for k,L in enumerate([0.3,0.7,0.95]):
    a=np.clip((L-R)/0.01,0,1)[...,None]
    im=(closed*(1-a)+dry*a).astype(np.uint8)
    cv2.imwrite(f'prev_dry{k}.jpg',cv2.resize(im[ya:yb,xa:xb],None,fx=0.3,fy=0.3))
