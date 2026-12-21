import cv2, numpy as np
cv2.setNumThreads(2)
img=cv2.imread('/home/claude/dl/9e8029.jpg')   # 21600x10800, 60 px/deg
PPD=60
L0,L1,B0,B1=45,135,-22,80   # lon/lat window
x0=(L0+180)*PPD; x1=(L1+180)*PPD; y0=(90-B1)*PPD; y1=(90-B0)*PPD
crop=img[y0:y1,x0:x1].copy(); del img
# style: slight contrast, darker teal ocean
hsv=cv2.cvtColor(crop,cv2.COLOR_BGR2HSV)
crop=cv2.convertScaleAbs(crop,alpha=1.08,beta=-8)
cv2.imwrite('base.png',crop)
print(crop.shape)
