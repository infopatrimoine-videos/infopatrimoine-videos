import json,re,glob
T={'fr':'France','it':'Italie','sp':'Espagne','po':'Portugal','gm':'Allemagne','uk':'Royaume-Uni','be':'Belgique','sz':'Suisse','gr':'Grèce','no':'Norvège','ic':'Islande','ag':'Algérie','ts':'Tunisie','eg':'Égypte','sg':'Sénégal','iv':"Côte d'Ivoire",'cm':'Cameroun','ma':'Madagascar','sf':'Afrique du Sud','ke':'Kenya','us':'États-Unis','ca':'Canada','mx':'Mexique','br':'Brésil','ar':'Argentine','co':'Colombie','pe':'Pérou','ja':'Japon','vm':'Vietnam','th':'Thaïlande','id':'Indonésie','as':'Australie'}
def g(d,*k):
    for x in k:
        d=d.get(x,{}) if isinstance(d,dict) else {}
    return d if isinstance(d,str) else ''
raw={}
for c in T:
    d=json.load(open(glob.glob(f'fb/*/{c}.json')[0]))
    G=d['Geography'];P=d['People and Society']
    raw[c]=dict(nom=T[c],
     sup=g(G,'Area','total ','text') or g(G,'Area','total','text'),
     lit=g(G,'Coastline','text'), hau=g(G,'Elevation','highest point','text'),
     moy=g(G,'Elevation','mean elevation','text'),
     foret=g(G,'Land use','forest','text'), voisins=g(G,'Land boundaries','border countries','text'),
     pop=g(P,'Population','total','text'), vie=g(P,'Life expectancy at birth','total population','text'),
     age=g(P,'Median age','total','text'), urb=g(P,'Urbanization','urban population','text'),
     rail=g(d.get('Transportation',{}),'Railways','total','text'), aero=g(d.get('Transportation',{}),'Airports','text'),
     eau=g(G,'Total renewable water resources','text'))
json.dump(raw,open('raw.json','w'),ensure_ascii=False,indent=0)
for c,r in raw.items(): print(c,'|'.join(str(v)[:75] for v in r.values()))
