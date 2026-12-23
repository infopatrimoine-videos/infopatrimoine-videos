"""Réserve de pays et tirage des épisodes « Devine le pays ». 12 épisodes sans aucun pays en double, puis nouveau tirage.
Pays au territoire fortement disputé laissés de côté (Maroc, Inde, Chine, Russie, Ukraine, Israël, Serbie, Géorgie, Guyana…)."""
import random
# nom affiché | code Natural Earth (ADM0_A3) | code drapeau | capitale
FACILE = """Italie|ITA|it|Rome
France|FRA|fr|Paris
Espagne|ESP|es|Madrid
Royaume-Uni|GBR|gb|Londres
Japon|JPN|jp|Tokyo
Australie|AUS|au|Canberra
Brésil|BRA|br|Brasilia
États-Unis|USA|us|Washington
Mexique|MEX|mx|Mexico
Canada|CAN|ca|Ottawa
Grèce|GRC|gr|Athènes
Égypte|EGY|eg|Le Caire
Portugal|PRT|pt|Lisbonne
Norvège|NOR|no|Oslo
Suède|SWE|se|Stockholm
Islande|ISL|is|Reykjavik
Nouvelle-Zélande|NZL|nz|Wellington
Madagascar|MDG|mg|Antananarivo
Cuba|CUB|cu|La Havane
Irlande|IRL|ie|Dublin
Turquie|TUR|tr|Ankara
Argentine|ARG|ar|Buenos Aires
Allemagne|DEU|de|Berlin
Chili|CHL|cl|Santiago"""
MOYEN = """Pologne|POL|pl|Varsovie
Finlande|FIN|fi|Helsinki
Danemark|DNK|dk|Copenhague
Suisse|CHE|ch|Berne
Autriche|AUT|at|Vienne
Belgique|BEL|be|Bruxelles
Pays-Bas|NLD|nl|Amsterdam
Croatie|HRV|hr|Zagreb
Roumanie|ROU|ro|Bucarest
Algérie|DZA|dz|Alger
Tunisie|TUN|tn|Tunis
Libye|LBY|ly|Tripoli
Nigeria|NGA|ng|Abuja
Afrique du Sud|ZAF|za|Pretoria
Kenya|KEN|ke|Nairobi
Colombie|COL|co|Bogota
Pérou|PER|pe|Lima
Kazakhstan|KAZ|kz|Astana
Philippines|PHL|ph|Manille
Vietnam|VNM|vn|Hanoï
Thaïlande|THA|th|Bangkok
Arabie saoudite|SAU|sa|Riyad
Iran|IRN|ir|Téhéran
Sri Lanka|LKA|lk|Sri Jayawardenapura"""
DIFFICILE = """Hongrie|HUN|hu|Budapest
Bulgarie|BGR|bg|Sofia
Tchéquie|CZE|cz|Prague
Mongolie|MNG|mn|Oulan-Bator
Népal|NPL|np|Katmandou
Bolivie|BOL|bo|Sucre
Paraguay|PRY|py|Asuncion
Équateur|ECU|ec|Quito
Sénégal|SEN|sn|Dakar
Angola|AGO|ao|Luanda
Namibie|NAM|na|Windhoek
Mozambique|MOZ|mz|Maputo"""
EXPERT = """Laos|LAO|la|Vientiane
Gabon|GAB|ga|Libreville
Bénin|BEN|bj|Porto-Novo
Burkina Faso|BFA|bf|Ouagadougou
Zambie|ZMB|zm|Lusaka
Botswana|BWA|bw|Gaborone
Uruguay|URY|uy|Montevideo
Slovénie|SVN|si|Ljubljana
Lettonie|LVA|lv|Riga
Honduras|HND|hn|Tegucigalpa
Turkménistan|TKM|tm|Achgabat
Malawi|MWI|mw|Lilongwe"""
NIV = [('FACILE', FACILE, 2), ('MOYEN', MOYEN, 2), ('DIFFICILE', DIFFICILE, 1), ('EXPERT', EXPERT, 1)]
def episode(n):
    """liste de 6 (niveau, nom, code, drapeau, capitale), du plus facile au plus dur"""
    tour, i = divmod(n - 1, 12); out = []
    for lab, txt, k in NIV:
        L = [x.split('|') for x in txt.split('\n')]; random.Random(f'{lab}-{tour}').shuffle(L)
        out += [(lab, *x) for x in L[i * k:i * k + k]]
    return out
if __name__ == '__main__':
    for n in range(1, 13): print(n, ' / '.join(x[1] for x in episode(n)))
    S = [x[1] for n in range(1, 13) for x in episode(n)]; assert len(set(S)) == 72
