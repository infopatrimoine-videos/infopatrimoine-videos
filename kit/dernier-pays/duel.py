"""Rendu d'un épisode : python3 duel.py N still t1 t2… | N vid t0 t1 out.mp4 | N son video.mp4 out.mp4 | N infos"""
import cv2,numpy as np,cairocffi as cairo,json,math,sys,subprocess,os,random
import tournoi as TR
cv2.setNumThreads(2); W,H,FPS=1080,1920,30
D=TR.D; os.chdir(D)
src=open('helpers.py').read(); i=src.index('# ---------------- drawing helpers'); exec(src[:src.index('# camera keys')]+src[i:src.index('def draw_caption')])
N=int(sys.argv[1]); ALL=TR.etat(); E=ALL[N-1]; NEXT=ALL[N] if N<31 else None
DEAD=[d['perdant'] for d in ALL[:N-1]]; A,B=E['a'],E['b']; LOSE,WIN=E['perdant'],E['gagnant']; WL='a' if WIN==A else 'b'
nom=lambda c:TR.PAYS[c][1]
# ---------- temps : intro courte (1,5 s), scènes allongées si la voix le demande ----------
VX=f'voix/duel-{N:02d}'; VO=json.load(open(VX+'.json')) if os.path.exists(VX+'.json') else {}
vd=lambda k:VO[k][1]-VO[k][0] if k in VO else 0
R0=1.5; SP=[max(.7,.05+vd('intro')+.1-R0),.7,.7]     # SP = durée du tirage du critère (le 1er tourne pendant la fin de l'intro)
RS=[]; RR=[]; _t=R0      # RS = début des manches, RR = instant du résultat
for i in range(3):
    RS.append(_t); RR.append(_t+max(SP[i]+2.2,SP[i]+vd(f'{i}q')+.15)); _t=RR[-1]+max(1.4,vd(f'{i}r')+.2)
TE=_t; TD=TE+max(1.7,vd('adieu')-.3); TW=TD+max(5.2,2.6+vd('pop')+.3); TN=TW+max(2.6,vd('bilan')+1); T=round((TN+max(4.2,vd('fin')+.5))*FPS/2)*2/FPS
VT={'intro':.05,**{f'{i}q':RS[i]+SP[i] for i in range(3)},**{f'{i}r':RR[i] for i in range(3)},'adieu':TE-.1,'pop':TD+2.6,'bilan':TW+.1,'fin':TN+.1}
def fr(v,d=0):
    s=f'{v:,.{d}f}'.replace(',','\u00a0').replace('.',','); return s
# ---------- géographie ----------
G={f['properties']['ADM0_A3']:f for f in json.load(open('/home/claude/assets/countries.geojson'))['features']}
def polys(c):
    g=G[TR.PAYS[c][0]]['geometry']; P=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
    return [[np.array(r,float) for r in p] for p in P]
def ar(r): return abs(np.dot(r[:-1,0],r[1:,1])-np.dot(r[1:,0],r[:-1,1]))/2
LIM={'id':30,'ja':12,'no':10,'po':5,'sp':7}
def cadre(c):
    P=polys(c); a=[ar(p[0]) for p in P]; m=P[int(np.argmax(a))][0]; c0=(m.min(0)+m.max(0))/2
    k=[p[0] for p,x in zip(P,a) if x>.01*max(a) and np.hypot(*((p[0].min(0)+p[0].max(0))/2-c0))<LIM.get(c,8) or p[0] is m]
    q=np.vstack(k); return (*((q.min(0)+q.max(0))/2),*(q.max(0)-q.min(0)))
SRC=None
def src_img():
    global SRC
    if SRC is None: SRC=cv2.imread('/home/claude/dl/9e8029.jpg')
    return SRC
def grade(im):
    b,g,r=[c.astype(np.int16) for c in cv2.split(im)]
    w=np.clip((b-r-15)*6,0,255).astype(np.uint8); w=cv2.GaussianBlur(w,(0,0),2)[...,None].astype(np.uint16)
    d=im.astype(np.uint16); d=np.dstack([d[...,0]*62//100,d[...,1]*66//100,d[...,2]*45//100])
    return ((im.astype(np.uint16)*(255-w)+d*w)//255).astype(np.uint8)
class Shot:
    """carte centrée, rendue une fois, puis lent zoom avant (1 → ZM)"""
    ZM=1.12
    def __init__(s,lon,lat,z,w,h,cy,dead,target):
        s.w,s.h,s.cy=w,h,cy; k=math.cos(math.radians(lat)) if z>5 else 1
        p=z*s.ZM; cw,ch=int(w*s.ZM)+4,int(h*s.ZM)+4; ccy=cy*s.ZM+2; s.ccy=ccy; s.cw=cw
        s.px=lambda a:np.column_stack([cw/2+(((a[:,0]-lon+180)%360)-180)*p*k,ccy-(a[:,1]-lat)*p]) if False else np.column_stack([cw/2+(a[:,0]-lon-360*np.round((a[:,0].mean()-lon)/360))*p*k,ccy-(a[:,1]-lat)*p])
        I=src_img()
        x0,x1=lon-cw/2/(p*k),lon+cw/2/(p*k); y0,y1=lat+ccy/p,lat-(ch-ccy)/p
        st=max(1,int(60/p/1.5)); c0,c1=math.floor((x0+180)*60),math.ceil((x1+180)*60); r0,r1=math.floor((90-y0)*60),math.ceil((90-y1)*60)
        sub=I[np.clip(np.arange(r0,r1,st),0,10799)][:,np.arange(c0,c1,st)%21600] if st>1 else np.take(I[max(0,r0):min(10800,r1)],np.arange(c0,c1)%21600,axis=1)
        if st==1 and (r0<0 or r1>10800): sub=cv2.copyMakeBorder(sub,max(0,-r0),max(0,r1-10800),0,0,cv2.BORDER_REPLICATE)
        base=grade(cv2.resize(sub,(cw,ch),interpolation=cv2.INTER_AREA if 60*k and 60>p*k else cv2.INTER_CUBIC))
        def mask(cs):
            m=np.zeros((ch,cw),np.uint8)
            for c in cs:
                for P in polys(c): cv2.fillPoly(m,[np.round(s.px(r)*16).astype(np.int32) for r in P],255,cv2.LINE_AA,4)
            return m
        def mer(img,m):
            if not m.any(): return img
            m2=cv2.dilate(m,np.ones((3,3),np.uint8),iterations=max(1,int(p/14)))
            d=cv2.distanceTransform((m2>127).astype(np.uint8),cv2.DIST_L2,5)
            r=np.random.default_rng(3); no=sum(cv2.resize(r.random((max(2,ch//q),max(2,cw//q)),np.float32),(cw,ch),interpolation=cv2.INTER_CUBIC)*g for q,g in((160,.5),(50,.3),(14,.2)))
            u=np.clip(1-np.exp(-d/(p*.9+12)),0,1); u=np.clip(u+(no-.5)*.35*u,0,1)[...,None]
            sea=np.array([74,46,14],np.float32)*(1-u)+np.array([34,17,5],np.float32)*u
            al=cv2.GaussianBlur(m2,(0,0),1.2)[...,None].astype(np.float32)/255
            return (img*(1-al)+sea*al).astype(np.uint8)
        s.base=mer(base,mask(dead)); s.m=mask([target]) if target else None
        s.sans=mer(s.base,cv2.max(mask(dead),s.m)) if target else None
        s.c=target
    def M(s,u):
        q=(1+(s.ZM-1)*u)/s.ZM; return np.float32([[q,0,s.w/2-s.cw/2*q],[0,q,s.cy-s.ccy*q]])
    def frame(s,u,sweep=0):
        M=s.M(u); f=lambda im:cv2.warpAffine(im,M,(s.w,s.h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        if sweep<=0 or s.sans is None: return f(s.base)
        if sweep>=1: return f(s.sans)
        xs=np.where(s.m.any(0))[0]; a,b=[M[0,0]*x+M[0,2] for x in(xs[0],xs[-1])]; x=a-140+(b-a+280)*sweep
        r=np.clip((x-np.arange(s.w,dtype=np.float32))/120+.5,0,1)[None,:,None]
        return (f(s.base)*(1-r)+f(s.sans)*r).astype(np.uint8)
    def outline(s,cr,u,a,col=(1,1,1),fill=None,lw=5,dash=0,oy=0):
        if a<=0: return
        M=s.M(u); cr.save(); cr.new_path()
        for P in polys(s.c):
            q=s.px(P[0])
            if len(q)<8 and s.m.shape[1]>0 and ar(P[0])<.02: continue
            for i,(x,y) in enumerate(q): (cr.move_to if i==0 else cr.line_to)(M[0,0]*x+M[0,2],M[1,1]*y+M[1,2]+oy)
            cr.close_path()
        if fill: cr.set_source_rgba(*fill[:3],fill[3]*a); cr.fill_preserve()
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.set_source_rgba(0,0,0,.45*a); cr.set_line_width(lw+5); cr.stroke_preserve()
        if dash: cr.set_dash([16,11],-dash*40)
        cr.set_source_rgba(*col,a); cr.set_line_width(lw); cr.stroke(); cr.restore()
def zfit(c,w,h):
    lo,la,dx,dy=cadre(c); k=math.cos(math.radians(la)); return lo,la,min(w/(dx*k),h/dy,130)
SY=880; PH2=H-SY; CA,CB=520,390
SH={}
def shot(k):
    if k not in SH:
        if k=='A': SH[k]=Shot(*zfit(A,700,430),W,SY,CA,DEAD,A)
        elif k=='B': SH[k]=Shot(*zfit(B,700,430),W,PH2,CB,DEAD,B)
        elif k=='L': lo,la,z=zfit(LOSE,560,620); SH[k]=Shot(lo,la,min(z,60),W,H,800,DEAD,LOSE)
        elif k=='W': SH[k]=Shot(5,20,3.05,W,430,196,DEAD+[LOSE],None)
        elif k=='NA': SH[k]=Shot(*zfit(NEXT['a'],700,430),W,SY,CA,DEAD+[LOSE],NEXT['a'])
        elif k=='NB': SH[k]=Shot(*zfit(NEXT['b'],700,430),W,PH2,CB,DEAD+[LOSE],NEXT['b'])
        elif k=='F': lo,la,z=zfit(WIN,560,620); SH[k]=Shot(lo,la,min(z,60),W,H,900,DEAD+[LOSE],WIN)
    return SH[k]
yy,xx=np.mgrid[0:H,0:W]; _r=np.sqrt(((xx-W/2)/(W*.75))**2+((yy-H/2)/(H*.62))**2)
VIG=(np.dstack([np.clip(1-.5*_r**2.2,.35,1)]*3)*255*.97).astype(np.uint8); del yy,xx,_r
# ---------- dessin ----------
B0='https://raw.githubusercontent.com/jdecked/twemoji/main/assets/svg/'
def drapeau(c):
    f=f'flags/{c}.png'
    if not os.path.exists(f):
        import cairosvg; code='-'.join('%x'%(0x1f1e6+ord(x)-97) for x in TR.ISO2[c])
        svg=subprocess.check_output(['curl','-sfL',B0+code+'.svg']); cairosvg.svg2png(bytestring=svg,write_to=f,output_width=256,output_height=256)
    return f
FL={c:cairo.ImageSurface.create_from_png(drapeau(c)) for c in TR.PAYS}
def flag(cr,c,x,y,s,a=1):
    if a<=0: return
    cr.save(); cr.translate(x-s/2,y-s/2); cr.scale(s/256,s/256); cr.set_source_surface(FL[c]); cr.paint_with_alpha(a); cr.restore()
def nomtag(cr,c,y,a,pts=None,gone=0):
    if a<=0: return
    t=nom(c); font(cr,50); w=cr.text_extents(t)[4]; tot=w+96; x=540-tot/2
    flag(cr,c,x+38,y,86,a); big_text(cr,x+96+w/2,y+18,[(t,False)],50,a)
    if pts is not None:
        for i in range(2):
            cx=540-28+i*56; cr.arc(cx,y+72,17,0,2*math.pi); cr.set_source_rgba(0,0,0,.6*a); cr.fill()
            cr.arc(cx,y+72,15,0,2*math.pi); cr.set_source_rgba(1,1,1,.9*a); cr.set_line_width(4); cr.stroke()
            q=ease(min(1,max(0,pts-i)))
            if q>0: cr.arc(cx,y+72,13*q+5*math.sin(q*math.pi),0,2*math.pi); cr.set_source_rgba(*GREEN,a); cr.fill()
def entete(cr,a=1):
    tag(cr,540,150,f'LE DERNIER PAYS  ·  DUEL {N}/31',a,size=30)
def titre(cr,y,s,size,t,t0,a=1):
    if t>=t0: big_text(cr,540,y,parse(s),size,a,1+.2*(1-ease((t-t0)/.15)))
def separateur(cr):
    for lw,c in((16,(0,0,0,.5)),(6,(1,1,1,1))): cr.set_source_rgba(*c); cr.set_line_width(lw); cr.move_to(0,SY); cr.line_to(W,SY); cr.stroke()
def vs(cr,a,s=1):
    if a<=0: return
    cr.save(); cr.translate(540,SY); cr.scale(s,s); cr.arc(0,0,82,0,2*math.pi); g=cairo.LinearGradient(0,-80,0,80); g.add_color_stop_rgb(0,1,.36,.30); g.add_color_stop_rgb(1,.70,.08,.12); cr.set_source(g); cr.fill_preserve(); cr.set_source_rgb(1,1,1); cr.set_line_width(7); cr.stroke(); cr.restore()
    big_text(cr,540,SY+24,[('VS',False)],66,a,s)
PH=None; PINFO=None
if os.path.exists(f'photos/ep{N:02d}.json'):
    PINFO=json.load(open(f'photos/ep{N:02d}.json')); im=cv2.imread(PINFO['fichier']); w,h=PINFO.get('taille',[620,420]); k=max(w/im.shape[1],h/im.shape[0]); im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); oy,ox=(im.shape[0]-h)//2,(im.shape[1]-w)//2
    cv2.imwrite(f'photos/_{N}.png',im[oy:oy+h,ox:ox+w]); PH=(cairo.ImageSurface.create_from_png(f'photos/_{N}.png'),w,h)
def photo(cr,cx,cy,a,rot):
    if a<=0 or not PH: return
    s,w,h=PH; k=ease(min(1,a*1.25)); b=14; bb=44
    cr.save(); cr.translate(cx,cy+(1-k)*60); cr.rotate(math.radians(rot)*(.4+.6*k)); z=.6+.4*k+.06*math.sin(k*math.pi); cr.scale(z,z); cr.push_group()
    for i in range(7,0,-1): rrect(cr,-w/2-b-i*2+4,-h/2-b-i*2+12,w+2*b+i*4,h+b+bb+i*4,16+i*2); cr.set_source_rgba(0,0,.05,.06); cr.fill()
    rrect(cr,-w/2-b,-h/2-b,w+2*b,h+b+bb,16); cr.set_source_rgb(.98,.98,.97); cr.fill()
    cr.save(); rrect(cr,-w/2,-h/2,w,h,8); cr.clip(); cr.set_source_surface(s,-w/2,-h/2); cr.paint(); cr.restore()
    font(cr,20,cairo.FONT_WEIGHT_NORMAL); cr.set_source_rgb(.25,.27,.35); tx=f"Photo : {PINFO['credit']} / Unsplash"; e=cr.text_extents(tx); cr.move_to(w/2-e[4],h/2+30); cr.show_text(tx)
    cr.pop_group_to_source(); cr.paint_with_alpha(min(1,a*1.6)); cr.restore()
PL=lambda c:nom(c).startswith('LES ')
def popt(c):
    p=TR.V[c]['pop']; return f'{fr(p/1e6,1 if p<1e8 else 0)} MILLIONS'.replace(',0 ',' ') if p>=2e6 else fr(round(p,-3))
def split(ka,kb,u): return np.vstack([shot(ka).frame(u),shot(kb).frame(u)])
def points(t,c):
    s='a' if c==A else 'b'; return sum(ramp(t,RR[i],.35) for i,m in enumerate(E['manches']) if m[3]==s)
def frame(t):
    sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); cr=cairo.Context(sf); cr.set_antialias(cairo.ANTIALIAS_BEST)
    if t<TD:                                   # duel en écran partagé
        u=t/TD; img=split('A','B',u); dim=[0,0]; hi=[0,0]
        for i,m in enumerate(E['manches']):
            q=life(t,RR[i],(RS+[TE])[i+1],.25); j=0 if m[3]=='a' else 1; hi[j]=max(hi[j],q); dim[1-j]=max(dim[1-j],q)
        img[:SY]=cv2.convertScaleAbs(img[:SY],alpha=1-.5*dim[0]); img[SY:]=cv2.convertScaleAbs(img[SY:],alpha=1-.5*dim[1])
        img=cv2.multiply(img,VIG,scale=1/255)
        for j,(k,oy,h) in enumerate((('A',0,SY),('B',SY,PH2))):
            cr.save(); cr.rectangle(0,oy,W,h); cr.clip(); col=tuple(1+(g-1)*hi[j] for g in GREEN)
            shot(k).outline(cr,u,1,col,(*GREEN,.30*hi[j]) if hi[j]>0 else (1,1,1,.07),5+3*hi[j],0,oy); cr.restore()
        separateur(cr); entete(cr)
        p=t>=R0-.2
        nomtag(cr,A,250,1,points(t,A) if p else None); nomtag(cr,B,SY+(150 if not p else 125),1,points(t,B) if p else None)
        if t<R0-.2: vs(cr,1,1+.12*math.exp(-t*5)*math.cos(t*18))
        if t<R0+SP[0]: titre(cr,1500,'L\'UN DES DEUX',72,t,-1); titre(cr,1586,'*DISPARAÎT* CE SOIR',72,t,-1)
        elif t<RR[0]: titre(cr,1586,'*2 POINTS* POUR SURVIVRE',62,t,R0+SP[0])
        for i,m in enumerate(E['manches']):
            t0=RS[i]; rr=RR[i]-t0; sp=SP[i]
            if t0-.2<=t<(RS+[TE])[i+1]-.2:
                x=t-t0; key_=m[0]; L=TR.CRIT
                if x<sp:
                    q=int((max(x,0)**.75)*13); lab=L[random.Random(N*100+i*20+q).choice(list(L))][0]; al=.75
                else: lab=L[key_][0]; al=1
                font(cr,40); sz=min(40,40*860/cr.text_extents(lab)[4])
                tag(cr,540,SY,lab,al if x>=sp else .7,size=sz)
                tag(cr,540,SY-66,f'CRITÈRE {i+1}' if i<2 else 'CRITÈRE DÉCISIF' if abs(sum(1 if q[3]=='a' else -1 for q in E['manches'][:2]))==0 else 'CRITÈRE 3',1,size=22)
                if x>sp+.15:
                    g=1-(1-min(1,(x-sp-.15)/(rr-sp-.35)))**3
                    for j,(v,y) in enumerate(((m[1],CA+70),(m[2],SY+CB+70))):
                        d=L[key_][2]; w_=(m[3]=='a')==(j==0); on=w_ and x>rr
                        s=1+.22*math.sin(min(1,max(0,(x-rr)/.35))*math.pi)*(1 if w_ else 0)
                        a=1 if (w_ or x<rr) else .75
                        big_text(cr,540,y,[(fr(v*g,d),on)],124,a,s); big_text(cr,540,y+68,[(L[key_][1],False)],40,a)
        if t>=TE-.2:
            cr.rectangle(0,SY-75,W,150); cr.set_source_rgba(.70,.08,.12,.95*ramp(t,TE-.2,.15)); cr.fill()
            titre(cr,SY+22,'IL FAUT DIRE *ADIEU* À…',66,t,TE-.2)
    elif t<TW:                                 # disparition
        x=t-TD; u=x/(TW-TD); sw=(x-1.5)/1.0; img=cv2.multiply(shot('L').frame(u,sw),VIG,scale=1/255); entete(cr)
        shot('L').outline(cr,u,1-ramp(x,1.4,.3),(1,.55,.25),(1,.35,.1,.28),6,t)
        nomtag(cr,LOSE,270,1-.45*ramp(x,1.6,.6))
        key(cr,540,1230,'SUPPR',life(x,.2,2.4,.2),pressed=life(x,1.25,1.65,.1),size=54)
        if .4<x<2.4: q=ease((x-.4)/.7); cursor(cr,900-310*q,1560-310*q,life(x,.4,2.4,.2),1.9)
        photo(cr,540,790,ramp(x,2.7,.3),-3)
        if 2.6<x: titre(cr,1360,f'*{popt(LOSE)}*',76,x,2.6); titre(cr,1446,"D'HABITANTS À RELOGER" if 'MILL' in popt(LOSE) else 'HABITANTS À RELOGER',62,x,2.6)
    elif t<TN or not NEXT:                    # bilan / victoire
        if not NEXT and t>=TN:
            u=(t-TN)/(T-TN); img=cv2.multiply(shot('F').frame(u),VIG,scale=1/255); shot('F').outline(cr,u,1,GREEN,(*GREEN,.3),8); entete(cr); nomtag(cr,WIN,290,1); titre(cr,1420,'LE *DERNIER PAYS*',80,t,TN); titre(cr,1510,'SUR TERRE',80,t,TN)
        else:
            x=t-TW; img=np.full((H,W,3),(30,14,6),np.uint8); img[400:830]=shot('W').frame(x/(TN-TW)); 
            for k in range(60): f=k/60; img[400+k]=(img[400+k]*f+np.array((30,14,6))*(1-f)); img[829-k]=(img[829-k]*f+np.array((30,14,6))*(1-f))
            entete(cr); n=32-N
            titre(cr,300,f"{'PLUS QUE' if n>1 else 'IL EN RESTE'} *{n}* {'PAYS' if n>1 else ''}",84,x,0)
            ordre=[c for i in json.load(open('config.json'))['ordre'] for c in TR.tirage()[i]]
            for i,c in enumerate(ordre):
                cx,cy=540-3.5*112+(i%8)*112,960+(i//8)*122; out=c in DEAD or c==LOSE
                flag(cr,c,cx,cy,92,.28 if c in DEAD else 1-.72*ramp(x,.5,.3) if c==LOSE else 1)
                if out: cross(cr,cx,cy,1 if c in DEAD else ramp(x,.5,.5),30)
    else:                                      # duel suivant
        x=t-TN; u=x/(T-TN); img=cv2.multiply(split('NA','NB',u),VIG,scale=1/255)
        for k,oy,h in(('NA',0,SY),('NB',SY,PH2)): cr.save(); cr.rectangle(0,oy,W,h); cr.clip(); shot(k).outline(cr,u,1,(1,1,1),(1,1,1,.07),5,0,oy); cr.restore()
        separateur(cr); vs(cr,1,1+.12*math.exp(-x*5)*math.cos(x*18)); titre(cr,185,'*DEMAIN*',84,x,0)
        nomtag(cr,NEXT['a'],270,1); nomtag(cr,NEXT['b'],SY+150,1)
        titre(cr,1500,'QUI DOIT *DISPARAÎTRE* ?',68,x,.7); titre(cr,1586,'VOTE EN COMMENTAIRE',62,x,1.3)
    ov=np.ndarray((H,W,4),np.uint8,sf.get_data()); a=ov[...,3:].astype(np.uint16)
    return ((img.astype(np.uint16)*(255-a))//255+ov[...,:3]).astype(np.uint8)
def coupure(t): return 0
if __name__=='__main__':
    c=sys.argv[2]
    if c=='infos': print(json.dumps(dict(**E,duree=T,suivant=NEXT and [nom(NEXT['a']),nom(NEXT['b'])]),ensure_ascii=False,indent=1))
    elif c=='still':
        for s in sys.argv[3:]: cv2.imwrite(f'still_{float(s):05.1f}.jpg',frame(float(s)),[1,88])
    elif c=='planche':
        ts=[0,1,R0+.3,RR[0]-.4,RR[0]+.8,RR[1]+.8,RR[2]+.8,TE+.8,TD+1.1,TD+2,TD+4.5,TW+2,TN+2.5]
        im=[cv2.resize(frame(x),(360,640),interpolation=cv2.INTER_AREA) for x in ts]; im+=[im[0]*0]*(14-len(im)); cv2.imwrite('planche.jpg',np.vstack([np.hstack(im[:7]),np.hstack(im[7:14])]),[1,88])
    elif c=='vid':
        t0=0 if sys.argv[3]=='0' else T/2; t1=T/2 if t0==0 else T; o=sys.argv[4]
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p',o],stdin=subprocess.PIPE)
        for n in range(round(t0*FPS),round(t1*FPS)): p.stdin.write(frame(n/FPS).tobytes())
        p.stdin.close(); sys.exit(p.wait())
    elif c=='son':
        dep=float(sys.argv[5]) if len(sys.argv)>5 else 0
        imp=[0]+RR+[TD+1.5,TN]; cl=[x+y for x,y in zip(RS,SP)]+[TD+1.27]; vo=[(VO[k],VT[k]) for k in VT if k in VO]
        g=(.38,.45,1.1) if vo else (.8,.75,1.8)        # musique, impacts, clics : plus bas sous la voix
        f=f'[1:a]atrim={dep}:{dep+T},asetpts=PTS-STARTPTS,afade=t=in:d=0.2,afade=t=out:st={T-1.5}:d=1.5,volume={g[0]}[m];'
        f+=f'[2:a]asplit={len(imp)}'+''.join(f'[i{k}]' for k in range(len(imp)))+f';[3:a]asplit={len(cl)}'+''.join(f'[c{k}]' for k in range(len(cl)))+';'
        for k,x in enumerate(imp): f+=f'[i{k}]adelay={int(x*1000)}:all=1,volume={g[1]}[I{k}];'
        for k,x in enumerate(cl): f+=f'[c{k}]adelay={int(x*1000)}:all=1,volume={g[2]}[C{k}];'
        if vo:
            f+=f'[4:a]loudnorm=I=-14:TP=-2,aresample=44100,aformat=channel_layouts=stereo,asplit={len(vo)}'+''.join(f'[v{k}]' for k in range(len(vo)))+';'
            for k,((a,b),x) in enumerate(vo): f+=f'[v{k}]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={b-a-.04}:d=0.04,adelay={int(x*1000)}:all=1[V{k}];'
        f+='[m]'+''.join(f'[I{k}]' for k in range(len(imp)))+''.join(f'[C{k}]' for k in range(len(cl)))+''.join(f'[V{k}]' for k in range(len(vo)))+f'amix=inputs={1+len(imp)+len(cl)+len(vo)}:normalize=0,alimiter=limit=0.84:level=disabled[a]'
        subprocess.check_call(['ffmpeg','-v','error','-y','-i',sys.argv[3],'-i','son/musique.wav','-i','son/impact.wav','-i','son/clic.wav']+(['-i',VX+'.mp3'] if vo else [])+['-filter_complex',f,'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(T),'-movflags','+faststart',sys.argv[4]])
