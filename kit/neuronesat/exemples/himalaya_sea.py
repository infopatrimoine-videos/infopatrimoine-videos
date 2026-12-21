import cv2, numpy as np, json
base=cv2.imread('base.png'); H,W=base.shape[:2]
P=lambda lon,lat:((lon-45)*60,(80-lat)*60)
poly=json.load(open('himalaya_poly.json'))
pts=np.round(np.array([P(*p) for p in poly])).astype(np.int32)
mask=np.zeros((H,W),np.uint8); cv2.fillPoly(mask,[pts],255)
# wobbly coastline: distort mask edge with noise
rng=np.random.default_rng(3)
noise=cv2.resize(rng.random((H//150,W//150)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
noise2=cv2.resize(rng.random((H//30,W//30)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
dist_in=cv2.distanceTransform(mask,cv2.DIST_L2,5)
dist_out=cv2.distanceTransform(255-mask,cv2.DIST_L2,5)
sd=dist_in-dist_out+(noise-0.5)*70+(noise2-0.5)*22   # signed, >0 = sea
sea=(sd>0).astype(np.float32)
sea=cv2.GaussianBlur(sea,(0,0),1.5)
depth=np.clip(sd/180,0,1)   # 0 at coast -> 1 deep
# real ocean texture from Bay of Bengal deep water
x0,y0=map(int,P(84,16)); x1,y1=map(int,P(91,9))
patch=base[y0:y1,x0:x1].astype(np.float32)
hp=patch-cv2.GaussianBlur(patch,(0,0),10)
ph,pw=hp.shape[:2]
tile=np.concatenate([np.concatenate([hp if (i+j)%2==0 else hp[::-1,::-1] for j in range(W//pw+2)],1) for i in range(H//ph+2)],0)[:H,:W]
deep=np.array([95,40,8],np.float32)      # BGR deep blue (pre-grade)
shelf=np.array([170,120,40],np.float32)  # shallow
d=depth[...,None]**0.6
col=shelf*(1-d)+deep*d+tile*0.8
# thin bright surf line at coast
coast=np.exp(-(sd/6)**2)[...,None]*np.clip(sd+20,0,1)[...,None]
col=col*(1-0.35*coast)+np.array([210,200,170])*0.35*coast
a=sea[...,None]
out=np.clip(base*(1-a)+col*a,0,255).astype(np.uint8)
cv2.imwrite('flat.png',out)
m=(sea*255).astype(np.uint8); cv2.imwrite('mask.png',cv2.GaussianBlur(m,(0,0),3))
for n,f in (('flat_h',0.5),('flat_q',0.25)):
    cv2.imwrite(n+'.png',cv2.resize(out,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
x0,y0=map(int,P(66,42)); x1,y1=map(int,P(102,20))
cv2.imwrite('prev.jpg',cv2.resize(out[y0:y1,x0:x1],None,fx=0.35,fy=0.35))
