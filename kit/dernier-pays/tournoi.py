"""Le Dernier Pays : données, tirage et résultats. python3 tournoi.py init | calendrier | duel N"""
import json,re,random,sys,os
D=os.path.dirname(os.path.abspath(__file__))
SEED='NeuroneSat-2026-12-22'
# code: (ISO A3, drapeau, nom avec article, "du/de la", pluriel)
PAYS={
'fr':('FRA','LA FRANCE'),'it':('ITA',"L'ITALIE"),'sp':('ESP',"L'ESPAGNE"),'po':('PRT','LE PORTUGAL'),'gm':('DEU',"L'ALLEMAGNE"),
'uk':('GBR','LE ROYAUME-UNI'),'be':('BEL','LA BELGIQUE'),'sz':('CHE','LA SUISSE'),'gr':('GRC','LA GRÈCE'),'no':('NOR','LA NORVÈGE'),'ic':('ISL',"L'ISLANDE"),
'ag':('DZA',"L'ALGÉRIE"),'ts':('TUN','LA TUNISIE'),'eg':('EGY',"L'ÉGYPTE"),'sg':('SEN','LE SÉNÉGAL'),'iv':('CIV',"LA CÔTE D'IVOIRE"),'cm':('CMR','LE CAMEROUN'),
'ma':('MDG','MADAGASCAR'),'sf':('ZAF',"L'AFRIQUE DU SUD"),'ke':('KEN','LE KENYA'),'us':('USA','LES ÉTATS-UNIS'),'ca':('CAN','LE CANADA'),'mx':('MEX','LE MEXIQUE'),
'br':('BRA','LE BRÉSIL'),'ar':('ARG',"L'ARGENTINE"),'co':('COL','LA COLOMBIE'),'pe':('PER','LE PÉROU'),'ja':('JPN','LE JAPON'),'vm':('VNM','LE VIETNAM'),
'th':('THA','LA THAÏLANDE'),'id':('IDN',"L'INDONÉSIE"),'as':('AUS',"L'AUSTRALIE")}
ISO2=dict(fr='fr',it='it',sp='es',po='pt',gm='de',uk='gb',be='be',sz='ch',gr='gr',no='no',ic='is',ag='dz',ts='tn',eg='eg',sg='sn',iv='ci',cm='cm',ma='mg',sf='za',ke='ke',us='us',ca='ca',mx='mx',br='br',ar='ar',co='co',pe='pe',ja='jp',vm='vn',th='th',id='id',**{'as':'au'})
# clé: (libellé écran, unité, décimales, le plus petit gagne)
CRIT={'sup':('LA PLUS GRANDE SUPERFICIE','km²',0,False),'lit':('LE PLUS LONG LITTORAL','km',0,False),
'hau':('LE PLUS HAUT SOMMET','m',0,False),'moy':("LA PLUS HAUTE ALTITUDE MOYENNE",'m',0,False),
'foret':('LA PLUS GRANDE PART DE FORÊT','%',1,False),'pop':("LE PLUS D'HABITANTS",'habitants',0,False),
'vie':('LA PLUS LONGUE ESPÉRANCE DE VIE','ans',1,False),'age':("LA POPULATION LA PLUS JEUNE",'ans (âge médian)',1,True),
'aero':("LE PLUS D'AÉROPORTS",'aéroports',0,False)}
def valeurs():
    raw=json.load(open(D+'/raw.json')); out={}
    for c,r in raw.items():
        v={}
        for k in CRIT:
            s=r[k]
            if k=='hau': n=re.findall(r'(\d[\d,]*) ?m?\b(?![\d.]* ?km)',s); n=[x for x in n if float(x.replace(',',''))>100]; v[k]=float(n[-1 if c!='us' else 0].replace(',',''))
            else: v[k]=float(re.search(r'\d[\d,]*\.?\d*',s).group().replace(',',''))
        out[c]=v
    return out
V=valeurs()
def tirage():
    l=list(PAYS); random.Random(SEED).shuffle(l); return [(l[i],l[i+1]) for i in range(0,32,2)]
def duel(n,a,b,force=None):
    r=random.Random(f'{SEED}-duel-{n}')
    ks=force or r.sample([k for k in CRIT if V[a][k]!=V[b][k]],3)
    man=[(k,V[a][k],V[b][k],'a' if (V[a][k]<V[b][k])==CRIT[k][3] else 'b') for k in ks]
    na=sum(m[3]=='a' for m in man); g='a' if na>=2 else 'b'
    if na in(1,2):   # suspense : 1 partout avant la dernière manche
        w=[m for m in man if m[3]==g]; l=[m for m in man if m[3]!=g]; man=[l[0],w[0],w[1]] if r.random()<.5 else [w[0],l[0],w[1]]
    return dict(num=n,a=a,b=b,manches=man,score=[na,3-na],gagnant=a if g=='a' else b,perdant=b if g=='a' else a)
def tout(ordre=None,force=None):
    force=force or {}; p=tirage(); p=[p[i] for i in ordre] if ordre else p
    res=[];n=1;tour=p
    while tour:
        gg=[]
        for a,b in tour: d=duel(n,a,b,force.get(str(n)));res.append(d);gg.append(d['gagnant']);n+=1
        tour=[(gg[i],gg[i+1]) for i in range(0,len(gg)-1,2)]
    return res
def etat():
    c=json.load(open(D+'/config.json')); return tout(c['ordre'],c.get('criteres_forces'))
TOURS=lambda n:'16es de finale' if n<=16 else '8es de finale' if n<=24 else 'Quarts de finale' if n<=28 else 'Demi-finales' if n<=30 else 'Finale'
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='duel': print(json.dumps(etat()[int(sys.argv[2])-1],ensure_ascii=False))
    else:
        for i,(a,b) in enumerate(tirage()): print(i,PAYS[a][1],'/',PAYS[b][1], [m[0]+m[3] for m in duel(i+1,a,b)['manches']])
        for c in V: print(c,V[c]['hau'],V[c]['lit'],V[c]['sup'],end='; ')
