"""Voix off d'un duel (voix Yann, une seule génération par épisode).
  python3 voixduel.py N texte -> texte exact à envoyer à ElevenLabs
  python3 voixduel.py N caler -> lit voix/duel-NN.mp3 et voix/duel-NN.mots.json, écrit voix/duel-NN.json
duel.py utilise ensuite voix/duel-NN.json tout seul : la durée des scènes suit la voix."""
import json,sys,re,os,unicodedata,difflib
import tournoi as TR
os.chdir(TR.D)
SPE={'iv':"Côte d'Ivoire",'sf':'Afrique du Sud'}
def art(c):
    n=TR.PAYS[c][1]
    for a in('LA ','LE ','LES ',"L'"):
        if n.startswith(a): return a.lower(),SPE.get(c) or n[len(a):].title()
    return '',n.title()
def avec(c): return ''.join(art(c))
def a_(c): a,n=art(c); return {'le ':'au ','les ':'aux ','la ':'à la ',"l'":"à l'",'':'à '}[a]+n
Q=dict(sup='Qui a la plus grande superficie ?',lit='Qui a le plus long littoral ?',hau='Qui a le plus haut sommet ?',moy='Qui a la plus haute altitude moyenne ?',
foret='Qui a la plus grande part de forêt ?',pop="Qui a le plus d'habitants ?",vie='Où vit-on le plus longtemps ?',age='Qui a la population la plus jeune ?',aero="Qui a le plus d'aéroports ?")
U='zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize dix-sept dix-huit dix-neuf'.split()
def mots(n):
    if n<20: return U[n]
    if n<100:
        d,u=divmod(n,10)
        if d in(7,9): d-=1; u+=10
        b={2:'vingt',3:'trente',4:'quarante',5:'cinquante',6:'soixante',8:'quatre-vingt'}[d]
        if u==0: return b+('s' if d==8 else '')
        return b+(' et ' if u in(1,11) and d!=8 else '-')+U[u]
    c,r=divmod(n,100)
    return ('' if c==1 else U[c]+' ')+'cent'+('s' if c>1 and r==0 else '')+(' '+mots(r) if r else '')
def habitants(c):   # même arrondi que popt() dans duel.py
    p=TR.V[c]['pop']
    if p<2e6: return mots(round(p/1000))+' mille habitants'
    s=f'{p/1e6:.{1 if p<1e8 else 0}f}'; e,_,d=s.partition('.')
    return mots(int(e))+(' virgule '+U[int(d)] if d and d!='0' else '')+" millions d'habitants"
def segments(N):
    A=TR.etat(); E=A[N-1]; a,b=E['a'],E['b']; S=[]
    S.append(['intro',f"{art(a)[1]} ou {art(b)[1]} : "+('qui disparaît ce soir ?' if N<31 else 'le dernier pays sur Terre ?')])
    for i,m in enumerate(E['manches']):
        g=a if m[3]=='a' else b
        S.append([f'{i}q',Q[m[0]]]); fini=[x[3] for x in E['manches'][:i+1]].count(m[3])
        S.append([f'{i}r',('Point décisif pour ' if fini==2 else 'Un point pour ')+avec(g)+' !'])
    if 3 in E['score']:   # 3 à 0 : la 3e manche n'est pas décisive
        g=avec(E['gagnant']); S[4][1]=f'Deuxième point pour {g} !'; S[6][1]=f'Trois à zéro pour {g} !'
    S.append(['adieu',f"Il faut dire adieu… {a_(E['perdant'])} !"])
    S.append(['pop',f"{habitants(E['perdant']).capitalize()} à reloger."])
    if N<31:
        n=A[N]; S.append(['bilan',f'Plus que {mots(32-N)} pays.'])
        S.append(['fin',f"Demain : {art(n['a'])[1]} ou {art(n['b'])[1]}. Qui doit disparaître ? Vote en commentaire !"])
    else: S+= [['bilan',"Il n'en reste qu'un."],['fin',f"{avec(E['gagnant'])[0].upper()+avec(E['gagnant'])[1:]} : le dernier pays sur Terre !"]]
    return S
def norm(s): return re.sub(r'[^a-z0-9]','',''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn'))
def caler(N):
    import subprocess,numpy as np
    B=f'voix/duel-{N:02d}'; S=segments(N)
    J=json.load(open(B+'.mots.json')); M=[m for m in(J if isinstance(J,list) else J['words']) if norm(m['text'])]; a,D='',[]
    for _,x in S: D.append(len(a)); a+=norm(x)
    D.append(len(a)); b,own='',[]
    for k,m in enumerate(M): q=norm(m['text']); b+=q; own+=[k]*len(q)
    P=[(g.a+k,own[g.b+k]) for g in difflib.SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks() if g.size>=3 for k in range(g.size)]
    print('texte reconnu : %d %%'%(100*len(P)/len(a))); deb=[]
    for i in range(len(S)): w=[m for p,m in P if D[i]<=p<D[i+1]]; assert w,S[i]; deb.append(min(w))
    x=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',B+'.mp3','-ac','1','-ar','16000','-f','s16le','-']),np.int16).astype(float); h=160
    E=np.sqrt(np.convolve(x**2,np.ones(480)/480,'same'))[::h]; seuil=max(60,.03*np.percentile(E,95)); fin=len(E)*h/16000
    def coupe(a,b):   # milieu du plus long silence entre a et b
        i,j=max(0,int(a*100)),min(len(E),int(b*100)+1); best,c=(0,(i+j)//2),0
        for k in range(i,j+1):
            if k<j and E[k]<seuil: c+=1
            else: best=max(best,(c,k-c//2-1)); c=0
        return best[1]/100,best[0]/100
    C=[(0,1)]+[coupe(M[deb[i]-1]['end']-.25,M[deb[i]]['start']+.25) for i in range(1,len(S))]+[(fin,1)]; R={}
    for i,(c,t) in enumerate(S):
        u,v=int(C[i][0]*100),min(len(E),int(C[i+1][0]*100)); on=np.where(E[u:v]>=seuil)[0]
        t0,t1=max(C[i][0],(u+on[0])/100-.04),min(C[i+1][0],(u+on[-1])/100+.10); R[c]=[round(t0,3),round(t1,3)]
        print(f'{c:6} {t0:6.2f} {t1:6.2f}  {t1-t0:4.1f} s  silence avant {C[i][1]:.2f} s  {t}'+('   <-- coupe à vérifier' if C[i][1]<.08 else ''))
    json.dump(R,open(B+'.json','w'))
if __name__=='__main__':
    N=int(sys.argv[1])
    if sys.argv[2]=='texte': t='\n\n'.join(x for _,x in segments(N)); print(t); print(len(t),'caractères',file=sys.stderr)
    else: caler(N)
