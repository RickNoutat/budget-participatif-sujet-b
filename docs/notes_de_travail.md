> **Ce fichier n'est pas le rapport rendu.**
>
> Le rapport d'analyse demandé par le sujet est [`RAPPORT.pdf`](RAPPORT.pdf),
> en 6 parties et 6 pages. Le fichier que vous lisez est notre journal de
> travail : la version longue, écrite au fil du projet, dans laquelle nous
> avons gardé les raisonnements, les essais abandonnés et les détails
> d'implémentation qui ne tenaient pas dans six pages. Il est ici parce qu'il
> nous sert de référence quand on nous demande un détail à l'oral, pas parce
> qu'il fait partie du rendu.

---

# Rapport — Sujet B, allocation de budget participatif

Le sujet demande **deux implémentations**. Elles existent : une en C
(`c/`, binaire `c/budget`) et une en Python (`python/`,
`python3 python/budget.py`). Elles mettent en œuvre les mêmes algorithmes,
avec la même règle de départage, et rendent la même réponse — c'est vérifié
automatiquement (§ 0). Toutes les conclusions de ce rapport s'appuient donc
sur les deux, et la comparaison des deux langages fait l'objet de la § 7.

Toutes les mesures ont été faites sur la même machine, dans la même session :
Apple M5, macOS 26.5, 16 Go de RAM, **clang 21 avec `-O2`** et **CPython
3.15.2**. Les jeux de données viennent de `make donnees` — graines fixes,
donc résultats reproductibles. Les chiffres bruts sont dans :

| Fichier | Contenu |
|---|---|
| `results/mesures.csv` | mesures des deux langages, produites par `scripts/mesurer.py` |
| `results/ecart_glouton.csv` | écart du glouton à l'optimum, 130 instances |
| `results/arrondi.csv` | effet de l'arrondi des coûts |
| `results/fig*.png` | les graphiques du rapport |

Regénérables par `make mesures` (≈ 20 min), `make graphiques`, `make ecart`
et `make arrondi`.

Rappel des trois communes :

| Jeu | Projets | Enveloppe | Coût total | Part finançable |
|---|---|---|---|---|
| petite commune | 50 | 500 000 € | 11 668 705 € | 4,3 % |
| ville moyenne | 500 | 2 000 000 € | 125,5 M€ | 1,6 % |
| métropole | 5 000 | 20 000 000 € | 1 242 M€ | 1,6 % |

> **Note sur les unités.** 1 Ko = 1 024 octets, 1 Mo = 1 024 Ko, 1 Go =
> 1 024 Mo, comme dans les messages du programme.

---

## 0. Les deux implémentations : pourquoi on peut les comparer

Comparer deux langages n'a de sens que si les deux programmes font
**réellement la même chose**. Sinon on ne mesure pas le langage, on mesure
une différence de programme. C'est le point de méthode de ce projet.

### Ce qui est vérifié

`make comparer` compare les sorties **complètes** des deux programmes :
les quatre lignes (`VOTES`, `COUT`, `PROJETS`, `OPERATIONS`), les messages
d'erreur et le code de retour, caractère pour caractère.

| Ce qui est comparé | Volume |
|---|---|
| fichiers produits par les deux générateurs | 8 jeux, comparés à l'octet près |
| exemples du sujet et de la fiche B1, 5 algorithmes | 2 |
| cas limites | 17 |
| instances aléatoires × 5 algorithmes | 500 |
| instances × 3 modes d'arrondi × 5 algorithmes | 375 |
| instances sous contrainte de quartiers × 3 algorithmes | 120 |
| instances en élagage rapide | 40 |
| `pd-vectorise` contre `pd-eco` (§ 7) | 60 |
| jeux de données réels, backtracking sur la métropole compris | 17 |

**Résultat : 1 144 sorties comparées, 0 écart.** La ligne
`OPERATIONS` est l'invariant le plus exigeant du lot : elle compte le travail
réellement effectué (combinaisons testées, cases calculées, nœuds explorés),
donc le moindre écart d'ordre de parcours ou de condition d'arrêt la fait
diverger. Elle est identique partout.

Les deux générateurs produisent des fichiers **identiques à l'octet près**,
parce que `xorshift64*` est réécrit à l'identique — en Python le masquage sur
64 bits est explicite, puisque ses entiers ne débordent jamais tout seuls.
Les deux implémentations travaillent donc sur exactement les mêmes données.

### La conséquence, qui porte tout le rapport

Puisque les deux implémentations rendent la même réponse, **toutes les
conclusions algorithmiques des § 1 à § 6 sont indépendantes du langage** :
l'écart du glouton, la qualité de l'arrondi, le fait que la PD soit
pseudo-polynomiale, les refus par manque de mémoire. Ce que le langage
change, c'est **à partir de quelle taille chaque approche cesse d'être
utilisable**. C'est précisément ce que chaque section chiffre, langage par
langage.

### Ce que le portage a révélé dans le C

Écrire la seconde version a mis au jour un défaut de la première, qu'aucun
test n'avait attrapé. Le tri du glouton comparait les rentabilités par
produit en croix, `a.votes × b.cout > b.votes × a.cout`. Pour deux projets de
**coût nul**, ce produit vaut 0 des deux côtés : la comparaison déclarait les
deux projets équivalents, y compris vis-à-vis de projets que, pris deux à
deux, elle sait ordonner. La relation n'était pas transitive, donc l'ordre
obtenu dépendait de l'algorithme de tri — donc du langage. `qsort` et le tri
de Python pouvaient légitimement rendre deux réponses différentes.

Les deux versions classent maintenant les projets en trois catégories
explicites (coût nul avec des votes → rapport infini, en premier ; coût non
nul → produit en croix ; coût nul sans vote → en dernier). La comparaison est
redevenue un **ordre total**, ce qui rend le résultat du tri indépendant de
l'algorithme de tri, donc du langage. Le cas est devenu
`tests/16_cout_nul.txt`.

C'est l'intérêt concret de faire le travail deux fois : **la seconde
implémentation est le meilleur test de la première.**

---

## 1. Le glouton trouve-t-il toujours la meilleure combinaison ?

**Non**, et la réponse est la même dans les deux langages — les deux
implémentations rendent la même sélection sur chacune des 130 instances.

Dès l'exemple du sujet il se trompe : il prend les projets 1 et 2
(75 votes pour 90 €) alors que l'optimum est 1 et 4 (80 votes pour 100 €). Il
a pris le meilleur rapport (projet 2 : 0,90 vote/€) et s'est interdit le
projet 4, plus gros mais plus rentable globalement. Il ne revient jamais sur
ses choix : c'est sa définition, et c'est sa faiblesse.

Sur les trois communes :

| Jeu | Glouton | Optimum | Écart |
|---|---|---|---|
| petite commune | 35 899 | 37 750 | **4,90 %** |
| ville moyenne | 162 348 | 162 596 | **0,15 %** |
| métropole | 1 715 533 | 1 715 726 | **0,011 %** |

Pour mesurer un écart *moyen* et pas un cas isolé, 130 instances tirées au
sort (50 projets, 4 tailles d'enveloppe ; puis 500 projets) comparées à
l'optimum exact :

| Enveloppe (part du coût total) | Écart moyen | Médian | Maximum | Glouton optimal |
|---|---|---|---|---|
| 1 % | **1,66 %** | 0,00 % | 13,83 % | 21/30 |
| 5 % | **1,10 %** | 0,19 % | 4,64 % | 13/30 |
| 25 % | **0,45 %** | 0,30 % | 1,54 % | 8/30 |
| 50 % | **0,29 %** | 0,18 % | 1,17 % | 7/30 |
| 500 projets, 1,6 % | **0,14 %** | 0,12 % | 0,30 % | 1/10 |
| **ensemble des 130** | **0,82 %** | — | **13,83 %** | **50/130 (38 %)** |

Trois enseignements :

* **l'écart moyen est faible — 0,82 % sur l'ensemble, de 0,1 % à 1,7 % selon
  l'enveloppe — mais le pire cas observé atteint 13,8 %** : sur un budget
  participatif, perdre 14 % des voix exprimées n'est pas défendable devant
  les habitants ;
* l'écart se creuse quand **l'enveloppe est petite** et quand il y a **peu de
  projets** : moins on finance de projets, plus chaque erreur pèse. C'est
  exactement la situation de la petite commune (4,90 %) ;
* le glouton n'est optimal que dans **38 %** des cas (50 instances sur 130) ;
  à 500 projets, une fois sur dix. Autrement dit, « on perd peu en moyenne »
  ne veut pas dire « on a la bonne réponse ».

### Et le coût de calcul, dans les deux langages ?

C'est l'approche où le choix du langage importe le moins, parce qu'elle ne
fait presque rien : `OPERATIONS` vaut `n`.

| Jeu | C | Python | Rapport |
|---|---|---|---|
| petite commune (50 projets) | 0,002 ms | 0,038 ms | 19× |
| ville moyenne (500) | 0,020 ms | 0,483 ms | 24× |
| métropole (5 000) | 0,246 ms | 7,10 ms | 29× |

**7 millisecondes pour 5 000 projets en Python** : largement sous le seuil de
perception. Le glouton reste donc l'outil de simulation en réunion dans les
deux langages, et c'est le seul des quatre dont on puisse dire cela sans
réserve.

---

## 2. Jusqu'à combien de projets la recherche exhaustive reste-t-elle utilisable ?

**La réponse dépend du langage, mais beaucoup moins qu'on ne le croirait :
~25 projets en C, ~20 en Python.** C'est le résultat le plus instructif de
tout le rapport, et on l'explique plus bas.

Mesures (enveloppe = moitié du coût total ; `OPERATIONS` = 2ⁿ dans les deux
langages) :

| n | Combinaisons | C | Python | Rapport |
|---|---|---|---|---|
| 10 | 1 024 | 0,023 ms | 0,39 ms | 17× |
| 15 | 32 768 | 0,80 ms | 16,8 ms | 21× |
| 20 | 1 048 576 | 28,0 ms | 686 ms | 24× |
| 22 | 4 194 304 | 120 ms | 2,98 s | 25× |
| 24 | 16 777 216 | 0,50 s | *écartée* | — |
| 25 | 33 554 432 | 0,99 s | *écartée* | — |
| 26 | 67 108 864 | 2,16 s | *écartée* | — |
| 28 | 268 435 456 | 8,78 s | *écartée* | — |
| 30 | 1 073 741 824 | **35,2 s** | *écartée* | — |

Débit mesuré : **35,1 millions de combinaisons par seconde en C, 1,41 million
en Python** — un rapport de 25×.

**Pourquoi la limite existe.** Chaque projet supplémentaire **double** le
travail : ajouter un projet, c'est ajouter un bit au masque, donc deux fois
plus de masques. Aucune optimisation ne survit à un doublement par projet.

Extrapolation à partir des débits mesurés :

| n | Combinaisons | C | Python |
|---|---|---|---|
| 25 | 3,4·10⁷ | **1,0 s** | 23,8 s |
| 30 | 1,1·10⁹ | 30,6 s | 12,7 min |
| 35 | 3,4·10¹⁰ | 16,3 min | 6,8 h |
| 40 | 1,1·10¹² | 8,7 h | 9,0 jours |
| 45 | 3,5·10¹³ | 11,6 jours | 289 jours |
| 50 | 1,1·10¹⁵ | **1,0 an** | **25 ans** |
| 5 000 | 2^5000 | 10^1490 ans | 10^1492 ans |

Ces extrapolations sont légèrement **optimistes**, et pour une raison qui est
dans l'énoncé : la complexité est O(2ⁿ·**n**), pas O(2ⁿ). Chaque combinaison
demande de parcourir n bits, donc le débit en combinaisons par seconde baisse
quand n monte — de 4,45·10⁷ à n = 10 jusqu'à 3,05·10⁷ à n = 30 côté C. En
extrapolant depuis le débit mesuré à n = 22, on obtient 30,6 s pour n = 30
alors que la mesure réelle donne 35,2 s : 15 % d'écart. Les ordres de
grandeur, eux, ne bougent pas — et c'est tout ce dont on a besoin pour
conclure.

**Réponse : utilisable jusqu'à ~25 projets en C (1 s) et ~20 en Python
(0,7 s) ; supportable jusqu'à 30 en C (35 s), ce qui demanderait 13 minutes
en Python ; inutilisable au-delà dans les deux langages.** La limite reste
fixée à 30 dans les deux implémentations (`--max-exhaustif`).

### Le résultat à retenir : un langage 25 fois plus lent coûte 4,6 projets

Le seuil « une seconde de calcul » tombe à n = 25,1 en C et n = 20,4 en
Python. L'écart est de **4,7 projets pour un rapport de vitesse de 25×** — et
ce n'est pas un hasard : `log₂(25) = 4,6`. Puisque le coût double à chaque
projet, **diviser la vitesse par 25 ne retire que log₂(25) ≈ 5 projets au
problème que l'on sait traiter.**

C'est le propre des algorithmes exponentiels : ils sont presque insensibles à
la constante. Un ordinateur un million de fois plus rapide ne gagnerait que
20 projets — et c'est pour cela qu'à 50 projets le problème n'est pas réglé
par du matériel ni par un changement de langage. **Ce n'est pas un problème
de machine, c'est la nature de 2ⁿ.** On verra en § 3 que la programmation
dynamique, elle, est au contraire très sensible à la constante.

### Lancée sur la petite commune (50 projets)

Comme le demande le sujet. Les deux implémentations refusent, avec le même
code de retour 1, et chacune annonce le temps qu'il faudrait *sur sa propre
vitesse*, mesurée sur un échantillon réellement exécuté :

```
C      : [exhaustif] refus : 50 projets = 1125899906842624 combinaisons,
         environ 1.48 ans de calcul (limite --max-exhaustif=30, ...)
Python : [exhaustif] refus : 50 projets = 1125899906842624 combinaisons,
         environ 35.6 ans de calcul (limite --max-exhaustif=30, ...)
```

Les durées annoncées sont celles que chaque implémentation mesure sur son
propre échantillon : elles peuvent varier de quelques pour cent d'une
exécution à l'autre, et c'est normal — ce sont des mesures, pas des calculs.
Aucune des deux ne plante ni ne reste bloquée : elles expliquent. C'est
d'ailleurs la seule différence de sortie entre les deux implémentations, et
elle est volontaire — c'est une mesure, pas un résultat, et elle ne sort que
sur la sortie d'erreur.

---

## 3. Programmation dynamique : évolution du temps et de la mémoire

Le tableau fait n × (M+1) cases, où M est l'enveloppe **exprimée dans l'unité
de calcul**. Donc O(n·M) en temps comme en mémoire : linéaire dans les deux
paramètres, et c'est bien ce qu'on mesure — dans les deux langages, puisque
les deux calculent le même nombre de cases (`OPERATIONS`).

### Quand le nombre de projets augmente (enveloppe fixée à 500 000 €)

| n | Cases | C `pd-eco` | Python `pd-eco` | Python `pd-vectorise` | Mémoire `pd-eco` | Mémoire `pd` (tableau complet) |
|---|---|---|---|---|---|---|
| 50 | 25,0 M | **19,9 ms** | 2,42 s | 1,20 s | 18,2 Mo | 389 Mo |
| 100 | 50,0 M | 36,0 ms | 4,74 s | 2,50 s | 21,2 Mo | 771 Mo |
| 200 | 100 M | 72,9 ms | 9,20 s | 5,02 s | 27,2 Mo | 1 534 Mo |
| 400 | 200 M | 131 ms | *écartée* | 9,90 s | 39,1 Mo | 3 059 Mo |
| 800 | 400 M | 253 ms | *écartée* | 19,9 s | 62,9 Mo | *refusé (6 111 Mo)* |
| 1 600 | 800 M | 494 ms | *écartée* | *écartée* | 111 Mo | *refusé (12 215 Mo)* |
| 3 200 | 1,60 G | 972 ms | *écartée* | *écartée* | 206 Mo | *refusé (24 422 Mo)* |

Doubler le nombre de projets double le temps, dans les deux langages. La
mémoire du tableau complet double aussi ; celle de la version économe
augmente beaucoup plus lentement, car elle ne stocke qu'un bit par case au
lieu de deux entiers 64 bits.

### Quand l'enveloppe augmente (200 projets)

| Enveloppe | Cases | C `pd-eco` | Python `pd-eco` | Python `pd-vectorise` | Mémoire `pd-eco` | Mémoire `pd` |
|---|---|---|---|---|---|---|
| 125 000 € | 25,0 M | **14,5 ms** | 1,71 s | 0,33 s | 6,8 Mo | 383 Mo |
| 250 000 € | 50,0 M | 31,3 ms | 3,89 s | 1,28 s | 13,6 Mo | 767 Mo |
| 500 000 € | 100 M | 69,6 ms | *écartée* | 4,74 s | 27,2 Mo | 1 534 Mo |
| 1 000 000 € | 200 M | 155 ms | *écartée* | 14,5 s | 54,4 Mo | 3 067 Mo |
| 2 000 000 € | 400 M | 339 ms | *écartée* | *écartée* | 109 Mo | *refusé (6 134 Mo)* |
| 4 000 000 € | 800 M | 762 ms | *écartée* | *écartée* | 218 Mo | *refusé (12 268 Mo)* |

**Doubler l'enveloppe double le temps ET la mémoire, à nombre de projets
constant.** C'est la particularité de cet algorithme : il est
*pseudo-polynomial*. Son coût ne dépend pas de la taille du problème écrit
sur le papier (quelques milliers de lignes) mais de la **valeur** de
l'enveloppe. Passer l'enveloppe de 2 M€ à 20 M€ sans changer un seul projet
multiplie par dix le temps et la mémoire. C'est contre-intuitif pour un élu :
« on a plus d'argent, donc le calcul est plus long ».

### La mémoire, elle, ne dépend pas du langage

C'est un point qui mérite d'être dit explicitement, parce qu'il est
contre-intuitif pour qui s'attend à ce que Python « consomme plus ».

Les colonnes de mémoire ci-dessus valent **pour les deux langages**. La
version Python utilise `array('q')` et `bytearray` : 8 octets par case et un
octet par octet, exactement comme un tableau de `long long` ou d'octets en C.
Les deux implémentations acceptent et **refusent donc aux mêmes seuils, avec
le même message** :

```
[pd] refus : le tableau fait 5001 x 20000001 cases, soit 1526184.2 Mo
     (limite 1024.0 Mo ; essayez l'algorithme pd-eco ou l'option --arrondi=1000)
```

À ce message s'ajoute, côté Python, le coût fixe de l'interpréteur. Mesuré
sur le pic de mémoire du processus :

| Cas | C | Python | Écart |
|---|---|---|---|
| exemple du sujet (5 projets) | 1,3 Mo | 16,1 Mo | +14,8 Mo |
| glouton sur la métropole | 1,8 Mo | 17,5 Mo | +15,7 Mo |
| backtracking sur la métropole | 1,9 Mo | 18,8 Mo | +16,9 Mo |
| `pd-eco` sur la petite commune | 18,4 Mo | 35,3 Mo | +16,9 Mo |

Soit **une constante d'environ 16 Mo**, négligeable dès que le calcul est
gros. Conclusion : **le mur mémoire de la programmation dynamique est une
propriété de l'algorithme, pas du langage.** Les réponses mémoire de ce
rapport, y compris les refus de la § 4, sont donc valables telles quelles
dans les deux implémentations.

### Bonus mémoire : `pd-eco`

La version `pd-eco` garde deux lignes de valeurs et un seul bit par case (le
projet a-t-il été pris ?) : `32·M + n·M/8` octets au lieu de `16·n·M`. Gain
mesuré sur la petite commune : **389 Mo → 18,2 Mo, soit 21×**, et le facteur
tend vers 128 quand n grandit. Les résultats sont rigoureusement identiques à
ceux de `pd` (vérifié sur 300 instances par `make tests`, et dans les deux
langages par `make comparer`).

En C, `pd-eco` est donc meilleur que `pd` sur les deux tableaux à la fois :
**2,3 fois plus rapide** (21,0 ms contre 47,8 ms sur la petite commune, le
tableau complet tenant moins bien dans les caches) et 21 fois plus économe.
Il n'y a aucune raison de préférer `pd`, sauf à vouloir lire le code de la
fiche B3 tel quel.

**En Python, ce raisonnement s'inverse** — c'est l'objet de la § 7.

### Le temps, lui, dépend beaucoup du langage : 126×

C'est l'approche où l'écart entre les deux langages est le plus grand de tout
le projet.

| | Débit mesuré |
|---|---|
| C | **1,37 milliard de cases par seconde** |
| Python, portage fidèle (`pd-eco`) | 10,9 millions de cases/s — **126× plus lent** |
| Python, écriture idiomatique (`pd-vectorise`) | 20,2 millions de cases/s — **68× plus lent** |

Et contrairement au cas exponentiel de la § 2, ici **la constante coûte
cher** : le coût étant *linéaire* en n·M, être 126 fois plus lent, c'est
pouvoir traiter un problème 126 fois plus petit. Concrètement, à budget de
1 seconde de calcul :

| | Cases en 1 s | À 50 projets, enveloppe max | À 500 projets, enveloppe max |
|---|---|---|---|
| C | 1,37 G | 27 M€ | 2,7 M€ |
| Python `pd-eco` | 10,9 M | 218 000 € | 21 800 € |
| Python `pd-vectorise` | 20,2 M | 404 000 € | 40 400 € |

Autrement dit : **la petite commune (50 projets, 500 000 €) est juste hors
d'atteinte d'un calcul exact interactif en Python** (environ 2,5 s mesurées), alors
qu'elle demande 21 ms en C. Et la ville moyenne en euros, qui prend 0,75 s en
C, demanderait environ 1,5 minute en Python — mesuré à 85,6 s avec
`pd-vectorise`.

**C'est la vraie différence entre les deux langages dans ce projet, et elle
ne vient pas d'une maladresse de programmation :** la boucle interne de la
PD est le meilleur cas possible pour un compilateur C (deux lectures de
tableau, deux comparaisons, deux écritures, aucune branche coûteuse — clang
la vectorise et en traite plusieurs par cycle d'horloge) et le pire cas
possible pour un interpréteur, qui doit décoder une douzaine d'instructions
de machine virtuelle par case.

---

## 4. Que se passe-t-il pour la métropole ?

5 000 projets, 20 M€. Les deux implémentations rendent **exactement la même
réponse** — y compris la liste des 506 projets financés et le nombre de nœuds
explorés par le backtracking.

| Approche | Résultat | C | Python |
|---|---|---|---|
| recherche exhaustive | **refusée** : 2^5000 combinaisons | 10^1490 ans | 10^1492 ans |
| PD, tableau complet | **refusée** : 1 526 184 Mo (1 490 Go) de tableau | — | — |
| PD économe, en euros | **refusée** : 12 531 Mo (12,2 Go) | — | — |
| PD économe, arrondi au millier | 1 715 742 votes mais **20 000 545 €, soit 545 € de trop** | 75,8 ms / 12,5 Mo | 12,0 s |
| PD vectorisée, arrondi au millier | idem | — | 9,42 s / 95,7 Mo |
| PD économe, arrondi au millier (mode `sup`) | 1 703 934 votes, 19 749 262 € | 75,2 ms | 9,42 s |
| glouton | 1 715 533 votes, 19 995 538 € | **0,246 ms** | **7,10 ms** |
| **backtracking avec élagage** | **1 715 726 votes, 19 999 871 € — optimum exact** | **26,1 ms** | **2,09 s** |

Trois choses se passent à cette taille, et les trois sont vraies dans les
deux langages :

1. **Les deux approches du socle s'effondrent.** L'exhaustive est hors de
   portée depuis longtemps, et la programmation dynamique bute sur la
   mémoire : 5 001 × 20 000 001 cases, c'est 1 490 Go. Même la version
   économe demande 12,2 Go, au-dessus de ce que la mairie a dans son poste de
   travail. **Ce refus est identique en C et en Python** (§ 3) : changer de
   langage n'y change rien.
2. **L'arrondi sauve la PD mais fait dépasser l'enveloppe** de 545 € (§ 5).
3. **Le backtracking, lui, passe très bien** : 27 503 nœuds explorés
   seulement, optimum prouvé — 26 ms en C, **2,1 s en Python**. La borne
   fractionnaire est très serrée ici parce que l'enveloppe ne représente que
   1,6 % du coût total : le glouton est déjà à 0,011 % de l'optimum, il
   fournit donc un record initial excellent et presque toutes les branches
   sont coupées immédiatement.

**Le résultat marquant du sujet tient donc dans les deux langages :** on
obtient l'optimum prouvé sur 5 000 projets, en 26 ms en C et en 2 secondes en
Python — là où l'énumération complète demanderait 10^1490 ans et la
programmation dynamique 1 490 Go. C'est l'élagage qui fait tout, pas le
langage.

### Mais le backtracking n'offre aucune garantie

Sur une instance dégénérée construite exprès (`data/donnees/pire_cas_60.txt`,
60 projets dont les votes sont proportionnels aux coûts, donc tous les
rapports égaux), la borne ne distingue plus rien :

| Approche | Votes | Opérations | C | Python |
|---|---|---|---|---|
| glouton | 68 325 | 60 | 0,002 ms | 0,049 ms |
| PD économe | 68 364 (exact) | 410 237 340 cases | 461 ms | 39,4 s (`pd-vectorise`) |
| backtracking, élagage strict | 68 364 trouvé, **optimalité non prouvée** | 30 000 000 nœuds (limite) | 83 ms | *écarté* |
| backtracking, élagage rapide | 68 364 | 1 474 nœuds | 0,011 ms | 0,448 ms |

En mode strict, l'algorithme explore aussi toutes les branches qui *égalent*
le record — il le faut pour appliquer la règle de départage — et il y en a une
infinité pratique quand tous les rapports sont identiques. En mode rapide il
répond en 1 474 nœuds, avec le même total de votes mais une autre combinaison
(6 837 261 € et 25 projets au lieu de 6 837 204 € et 21 projets).

La PD, elle, donne une réponse en un temps **parfaitement prévisible** :
461 ms en C, 39 s en Python, quoi qu'il arrive. C'est le vrai arbitrage entre
les deux approches exactes, et le langage ne le déplace pas : **le
backtracking est beaucoup plus rapide en pratique, la PD est la seule dont on
puisse promettre le temps à l'avance.**

---

## 5. Arrondir les coûts au millier d'euros est-il une bonne idée ?

**Oui pour la vitesse, non tel quel pour la sincérité du budget** — et en
Python, l'arrondi passe du statut de commodité à celui de **nécessité**.

L'intérêt est évident : l'enveloppe passe de 20 000 000 à 20 000 unités, donc
le tableau de la PD est **1 000 fois plus petit et 1 000 fois plus rapide**.
Mesures sur la ville moyenne :

| | En euros | Au millier d'euros | Gain |
|---|---|---|---|
| C | 751 ms / 180 Mo | 0,71 ms / 0,2 Mo | ×1 064 |
| Python | ≈ 1,5 min (85,6 s mesurées) | 85,0 ms / 1,0 Mo | ×1 007 |

### Ce que l'arrondi coûte en qualité

Les résultats sont **identiques dans les deux langages** (25 couples de
mesures comparés, 0 écart) : la qualité de l'arrondi est une propriété de
l'algorithme, pas du langage. Trois façons d'arrondir ont été mesurées
(l'enveloppe est toujours arrondie vers le bas) :

| Jeu | Exact | `proche` | `inf` | `sup` |
|---|---|---|---|---|
| petite commune | 37 750 | 37 750 | 38 099 **(+5 276 € de trop)** | 37 455 (−0,78 %) |
| ville moyenne | 162 596 | 162 596 | 163 747 **(+24 336 €)** | 161 545 (−0,65 %) |
| métropole | 1 715 726 | 1 715 742 **(+545 €)** | 1 727 638 **(+258 055 €)** | 1 703 934 (−0,69 %) |
| 400 projets / 500 k€ | 69 399 | 69 160 (−0,34 %) | 70 332 **(+12 002 €)** | 68 834 (−0,81 %) |
| 200 projets / 2 M€ | 120 502 | 120 174 (−0,27 %) | 120 855 **(+18 952 €)** | 119 587 (−0,76 %) |

En gras : le coût réel des projets retenus **dépasse l'enveloppe**. Le
mécanisme est simple — si on compte un projet moins cher qu'il n'est,
l'algorithme croit avoir de la place qu'il n'a pas.

* arrondir **vers le bas** (`inf`) dépasse l'enveloppe **systématiquement**,
  et de beaucoup : 258 055 € sur la métropole. À proscrire ;
* arrondir **au plus proche** (`proche`) dépasse dans 2 cas sur 5 ici, de
  545 € sur la métropole et de 12 738 € sur la ville moyenne avec un pas de
  10 000 €. Un dépassement petit reste un dépassement : la mairie n'a pas cet
  argent ;
* arrondir **vers le haut** (`sup`) est le seul mode **toujours sûr** : chaque
  projet est compté au moins à son prix, donc le budget est forcément tenu. Il
  coûte entre **0,65 % et 0,81 % des votes** — nettement moins que l'écart du
  glouton sur la petite commune (4,9 %).

**Recommandation : si on arrondit, on arrondit les coûts vers le haut.** On
gagne un facteur 1 000 en temps et en mémoire, on perd moins de 1 % des
votes, et on ne dépasse jamais l'enveloppe. Le programme signale de toute
façon tout dépassement (`statut = depassement`), il ne le dissimule pas.

À noter : sur la petite commune et la ville moyenne, l'arrondi `proche` donne
**exactement la même sélection** que le calcul exact. L'arrondi n'est pas
intrinsèquement mauvais — c'est son absence de garantie qui l'est.

### Ce que le second langage change à cette réponse

En C, l'arrondi est une **optimisation** : on peut s'en passer jusqu'à la
ville moyenne (0,75 s en euros, c'est acceptable) et ne l'activer que pour la
métropole, où la mémoire l'impose.

En Python, l'arrondi devient une **condition d'utilisation**. Le calcul exact
en euros demande 2,5 s dès la petite commune et environ 1,5 minute à la ville
moyenne : hors de portée d'un usage interactif. Au millier d'euros, les mêmes
calculs prennent 1,1 ms et 85 ms.

Cela déplace un arbitrage **politique**, pas seulement technique : en Python,
la mairie ne peut pratiquement pas se payer le calcul exact à l'euro, elle
doit accepter de perdre 0,7 % des votes (mode `sup`) pour obtenir une réponse
en temps raisonnable. C'est le genre de conséquence qu'un choix de langage ne
laisse pas deviner, et qui justifie de l'avoir mesuré.

---

## 6. Quel algorithme recommander pour chaque taille de commune ?

La recommandation **n'est pas la même dans les deux langages**. C'est le
résultat le plus utile de la comparaison, et il n'était pas prévisible avant
de mesurer.

| Taille | En C | En Python |
|---|---|---|
| **≤ 20 projets** | recherche exhaustive, < 30 ms | recherche exhaustive, < 0,7 s |
| **25 projets** | recherche exhaustive, 1 s | **PD ou backtracking** — l'exhaustive demande déjà 24 s |
| **Petite commune (50)** | **PD économe en euros**, 21 ms | **backtracking**, 0,17 ms — la PD exacte en euros coûte 2,5 s |
| **Ville moyenne (500)** | **PD économe en euros**, 0,75 s | **backtracking**, 12 ms — la PD exacte coûte ≈ 1,5 min |
| **Métropole (5 000)** | **backtracking**, 26 ms, PD arrondie `sup` en filet | **backtracking**, 2,1 s, PD arrondie `sup` en filet (9,4 s) |
| **Toutes tailles, en complément** | glouton, 0,25 ms | glouton, 7 ms |

### En C : la programmation dynamique jusqu'à la ville moyenne

* **≤ 25 projets → recherche exhaustive.** Moins d'une seconde, optimum
  certain, et le code tient en vingt lignes : c'est le plus facile à
  expliquer et à faire vérifier par un tiers.
* **Petite commune → PD économe en euros** (21 ms, 18,2 Mo) : optimum exact,
  sans arrondi, sans aléa. Le glouton perd ici 4,9 % des votes, c'est le cas
  où il est le plus mauvais.
* **Ville moyenne → PD économe en euros** (0,75 s, 180 Mo) : tient largement
  sur un poste de travail, temps prévisible, optimum exact.
* **Métropole → backtracking** (26 ms, 185 Ko), avec la **PD arrondie vers le
  haut** comme filet de sécurité : la PD exacte en euros demanderait 12,2 Go,
  et si le backtracking atteint sa limite de nœuds, il le dit.

### En Python : le backtracking partout, la PD seulement arrondie

Le classement change parce que les deux approches exactes ne sont pas
pénalisées de la même façon. La PD paie 126× parce qu'elle fait
`n × (M+1)` opérations très simples — exactement ce qu'un interpréteur fait
mal. Le backtracking ne paie que 34 à 80×, et surtout il part de bien plus
bas : **27 503 nœuds contre 100 005 000 cases sur la métropole**, soit
3 600 fois moins de travail. En Python, cet écart de volume écrase l'écart de
langage.

* **Petite commune et ville moyenne → backtracking** (0,17 ms et 12 ms). La
  PD exacte en euros, qui est la bonne réponse en C, devient ici un calcul de
  plusieurs secondes à plusieurs minutes.
* **Si l'on veut malgré tout un temps garanti → PD arrondie vers le haut**
  (1,1 ms et 85 ms), en acceptant les 0,7 % de votes perdus de la § 5.
* **Métropole → backtracking** (2,1 s), PD arrondie en filet (9,4 s). Deux
  secondes restent compatibles avec le fait de « relancer le calcul pour
  tester des scénarios », à condition de prévenir l'utilisateur.
* **Le glouton reste l'outil de simulation immédiate** : 7 ms sur 5 000
  projets.

### Les deux contraintes du client

Le client précise qu'il **relance le calcul plusieurs fois pour tester des
scénarios**. En C, tous les ordres de grandeur recommandés sont
interactifs. En Python, il faut écarter la PD exacte en euros au-delà de
quelques dizaines de projets : c'est elle, et elle seule, qui sort du
domaine interactif.

Dernière contrainte : **le résultat doit pouvoir être expliqué aux élus et
aux habitants.** C'est un argument pour la programmation dynamique et la
recherche exhaustive, dont on peut dire simplement « aucune autre
combinaison ne fait mieux, c'est démontré ». Le backtracking donne la même
garantie mais demande d'expliquer l'élagage — et c'est lui que la version
Python impose. Autrement dit, **choisir Python a un coût pédagogique** : on
passe de l'algorithme le plus facile à défendre à celui qui demande le plus
d'explications. Le glouton, lui, s'explique en une phrase (« on prend les
projets du plus rentable au moins rentable ») mais ne garantit rien — et
l'expérience montre qu'il se trompe 6 fois sur 10.

**En une phrase.** En C : la programmation dynamique économe en mémoire
jusqu'à la ville moyenne, le backtracking pour la métropole, le glouton
seulement comme outil de simulation rapide. En Python : le backtracking à
toutes les tailles, la programmation dynamique uniquement avec un arrondi
vers le haut, et le même glouton pour simuler.

---

## 7. Ce que la comparaison des deux langages apprend

### 7.1 Le langage ne change pas la réponse, il change le seuil

Sur 1 144 sorties comparées, aucun écart : mêmes votes, mêmes coûts, mêmes
projets, même nombre d'opérations. Tout ce que les § 1 à § 5 affirment sur la
*qualité* des algorithmes — l'écart du glouton, le danger de l'arrondi vers
le bas, le caractère pseudo-polynomial de la PD, l'absence de garantie du
backtracking — est donc une propriété des algorithmes, et pas du langage.

Ce que le langage déplace, c'est **la frontière de l'utilisable**. Et il la
déplace très différemment selon l'approche.

### 7.2 Le ralentissement n'est pas uniforme : de 17× à 158×

| Approche | Ce que compte `OPERATIONS` | Rapport Python/C mesuré |
|---|---|---|
| glouton | projets examinés | **19 à 29×** |
| recherche exhaustive | combinaisons testées | **17 à 25×** |
| backtracking | nœuds explorés | **34 à 80×** |
| PD, tableau complet (`pd`) | cases calculées | **56×** |
| PD économe (`pd-eco`) | cases calculées | **118 à 158×** |
| PD sous contrainte de quartiers | cases calculées | **144 à 150×** |

Médiane sur les calculs de plus de 0,5 ms mesurés dans les deux langages
(43 couples) : **118×**, avec un minimum de 21× et un maximum de 150×.
Chiffre produit par `scripts/comparer_mesures.py`, qui écrit aussi
`results/mesures.csv`.

L'explication tient en une phrase : **plus la boucle interne est simple, plus
le C gagne.** La boucle de la PD ne fait que deux lectures de tableau, deux
comparaisons et deux écritures ; clang la vectorise et atteint 1,37 milliard
de cases par seconde, soit plusieurs cases par cycle d'horloge, là où
l'interpréteur doit décoder une douzaine d'instructions par case. À l'inverse,
la boucle du backtracking contient des branches imprévisibles et des sorties
anticipées : le compilateur n'a presque rien à optimiser, et l'écart retombe
à 80×. Le tri du glouton, lui, paie des deux côtés le coût d'un appel de
fonction de comparaison — d'où un écart de seulement 19 à 29×.

La ligne `pd` mérite un mot : le tableau complet est l'un des rares cas où
l'avantage du C **se réduit** (56× au lieu de 118×). Ses 389 Mo ne tiennent
dans aucun cache, le calcul devient limité par la mémoire, et les deux
langages attendent alors la même chose — la RAM. Autrement dit, l'avance du
C vient de sa vitesse de calcul, et elle s'évapore dès que le calcul n'est
plus ce qui limite. C'est une raison de plus de préférer `pd-eco`, qui tient
dans les caches.

### 7.3 Les algorithmes exponentiels se moquent du langage, les autres non

C'est la leçon la plus importante, et elle n'apparaît **que** parce qu'on a
mesuré deux langages.

* **Recherche exhaustive, coût 2ⁿ.** Python est 25 fois plus lent, mais le
  seuil « une seconde » ne recule que de **4,7 projets** : n = 25,1 en C,
  n = 20,4 en Python. Et ce n'est pas un hasard : `log₂(25) = 4,6`. Puisque
  le coût double à chaque projet, diviser la vitesse par 25 ne retire que
  `log₂(25)` projets au problème traitable. **Changer de langage ne sauve pas
  un algorithme exponentiel — et ne le condamne pas non plus.**
* **Programmation dynamique, coût n·M.** Python est 126 fois plus lent, donc
  il traite un problème **126 fois plus petit** à temps égal. Le seuil passe
  de 1,37 milliard de cases par seconde à 10,9 millions. La petite commune
  exacte (25 M cases) passe de 21 ms à 2,5 s : elle sort du domaine
  interactif. **Sur un algorithme polynomial, la constante se paie
  intégralement.**

D'où la règle pratique : **le choix du langage compte d'autant plus que
l'algorithme est bon.** Sur un algorithme exponentiel, le langage est un
détail — c'est l'algorithme qu'il faut changer. Sur un algorithme polynomial
bien choisi, le langage devient le facteur limitant.

### 7.4 L'arbitrage temps/mémoire s'inverse

En C, la version économe en mémoire `pd-eco` est meilleure que le tableau
complet `pd` **sur les deux critères à la fois** : 21,0 ms contre 47,8 ms
(2,3× plus rapide, parce que 18 Mo tiennent dans les caches du processeur et
389 Mo non) et 21 fois moins de mémoire. Il n'y a rien à arbitrer.

En Python, ce confort disparaît. Le portage fidèle de `pd-eco` plafonne à
10,9 millions de cases par seconde, et pour aller plus vite il faut
**acheter de la vitesse avec de la mémoire** : c'est ce que fait
l'algorithme `pd-vectorise` (voir README § 9), qui écrit la même récurrence avec
les opérations globales du langage et garde un octet de trace par case au
lieu d'un bit.

| Jeu | `pd-eco` | `pd-vectorise` | Gain en temps | Coût en mémoire |
|---|---|---|---|---|
| petite commune (`n_50`) | 2,42 s / 18,2 Mo | 1,20 s / 31,5 Mo | ×2,0 | ×1,7 |
| 200 projets, 125 000 € | 1,71 s / 6,8 Mo | 0,33 s / 25,7 Mo | ×5,2 | ×3,8 |
| 800 projets, 500 000 € | ≈ 37 s (extrapolé) | 19,9 s / 389 Mo | ×1,9 | ×6,2 |
| ville moyenne en euros | ≈ 1,5 min | 85,6 s / 984 Mo | ×1,1 | ×5,5 |

Le gain s'érode quand la trace grossit : à 984 Mo, la pression mémoire
reprend ce que les opérations globales avaient fait gagner (85,6 s mesurées
contre 50 s attendues du débit). **En Python, le bonus mémoire du sujet et la
recherche de vitesse tirent donc dans des directions opposées**, alors qu'en
C ils vont dans le même sens. C'est une conclusion qu'une implémentation
unique ne permettait pas de voir.

### 7.5 La mémoire de l'algorithme, elle, ne change pas

Par construction : la version Python utilise `array('q')` et `bytearray`,
soit 8 octets par case et un octet par octet, comme en C. Les deux
implémentations acceptent et refusent **aux mêmes seuils, avec le même
message**, et les tableaux de mémoire de la § 3 valent pour les deux.

S'y ajoute une constante d'environ **16 Mo** pour l'interpréteur Python
(mesurée § 3), négligeable dès que le calcul est gros. Conclusion : les
1 490 Go de la métropole ou les 12,2 Go de `pd-eco` en euros ne sont pas des
problèmes de langage. Ce sont des problèmes d'algorithme, et aucun langage ne
les résout.

### 7.6 Ce que chaque langage a coûté à écrire

| | C | Python | Écart |
|---|---|---|---|
| total, périmètre commun | 2 143 lignes | 1 914 lignes | **−11 %** |
| lecture / validation / affichage | 495 (`io.c`) | 334 (`entree_sortie.py`) | **−33 %** |
| les quatre algorithmes | 787 | 694 | −12 % |
| ligne de commande | 291 (`main.c`) | 332 (`budget.py`) | +14 % |

L'écart se concentre sur la validation d'entrée, et pour une raison précise :
le C doit refermer le fichier et libérer l'instance **sur chacun des 21
chemins d'erreur** de la seule fonction de lecture, là où Python le fait une
fois pour toutes avec une exception et un `try/finally`. À l'inverse, la
ligne de commande est plus longue en Python, parce que l'analyse des
arguments y est écrite à la main pour rester strictement équivalente à celle
du C.

Mais Python a aussi demandé du code **que le C n'avait pas besoin d'écrire** :

* le masquage explicite sur 64 bits dans le générateur (`& 0xFFFF...`), sans
  quoi `xorshift64*` produirait des entiers de taille arbitraire et donc
  d'autres fichiers ;
* la **vérification explicite de la borne 64 bits** à la lecture, pour
  refuser les mêmes entrées que l'`ERANGE` de `strtoll`
  (`tests/17_borne_64_bits.txt`) ;
* `array('q')` au lieu de listes, sans quoi la mémoire ne serait pas
  comparable : un entier Python occupe 28 octets, plus 8 pour le pointeur
  rangé dans la liste, soit **36 octets par case au lieu de 8** ;
* un fil d'exécution doté d'une grande pile et une limite de récursion
  relevée, le backtracking descendant jusqu'à n+1 niveaux — soit 5 001 sur la
  métropole, bien au-delà de la limite par défaut de Python.

Autrement dit, les facilités de Python se paient par des précautions
inhabituelles dès qu'on veut un comportement **identique** à celui du C, y
compris dans les débordements et les refus. C'est la partie du travail que la
simple lecture du nombre de lignes ne montre pas.

### 7.7 En résumé

1. Les deux implémentations rendent la même réponse : **1 144 sorties
   comparées, 0 écart.** Les conclusions algorithmiques sont indépendantes du
   langage.
2. Python est **17 à 158 fois plus lent** selon l'approche, et l'écart est
   d'autant plus grand que la boucle interne est simple.
3. Sur un algorithme **exponentiel**, ce facteur ne coûte que `log₂` de
   lui-même en taille de problème : **5 projets**. Sur un algorithme
   **polynomial**, il se paie intégralement : **126 fois moins de cases**.
4. La **mémoire** de l'algorithme est la même dans les deux langages, à
   16 Mo d'interpréteur près. Les murs mémoire du sujet ne sont pas des murs
   de langage.
5. La recommandation au client **change** : PD exacte en C, backtracking en
   Python, et l'arrondi passe de commodité à nécessité.
6. Écrire la seconde version a **corrigé un défaut de la première** (§ 0).
   C'est, en pratique, le meilleur retour sur investissement du double
   travail demandé par le sujet.

---

## Annexe A — bonus « au moins un projet par quartier »

Sur `data/donnees/quartiers_50.txt` (50 projets, 6 quartiers, 1,5 M€) :

| Approche | Votes | Coût | C | Python | Rapport |
|---|---|---|---|---|---|
| glouton sous contrainte (heuristique) | 41 957 | 1 388 911 € | 0,002 ms | 0,040 ms | 20× |
| **PD sous contrainte (exacte)** | **44 153** | 1 499 156 € | 127 ms | 19,1 s | 150× |

Sans la contrainte, l'optimum sur le même fichier est de **48 420 votes**
pour 1 496 900 €. Garantir un projet à chacun des six quartiers coûte donc
**4 267 votes, soit 8,8 %** du total : c'est le prix chiffré de l'équité
territoriale, et c'est précisément ce qu'un élu a besoin de savoir pour
trancher.

On note aussi que la contrainte dégrade nettement le glouton : sur ce fichier
il était à 0,01 % de l'optimum sans contrainte (48 414 contre 48 420), il
tombe à 5,0 % en dessous avec la contrainte (41 957 contre 44 153). Réserver
d'abord le projet le moins cher de chaque quartier est ce qui garantit la
faisabilité, mais c'est aussi ce qui lui fait manquer les bons projets.

Côté langages, la PD sous contrainte est l'approche la plus pénalisée du
projet (**150×**), pour la même raison qu'en § 7.2 : sa boucle interne est
encore plus régulière que celle de la PD simple, puisqu'elle met à jour deux
couches par case. En Python, le bonus quartiers n'est donc exploitable qu'avec
un arrondi — ce qui ne change rien aux 8,8 %, qui sont un résultat
algorithmique.

---

## Annexe B — reproduire les mesures

```sh
make                 # compile le C
make donnees         # fabrique data/ (graines fixes : fichiers reproductibles)

make tests           # 35 tests sur l'implémentation C
make tests-py        # les mêmes 35 tests sur l'implémentation Python
make comparer        # 1 144 sorties comparées entre les deux

make mesures         # mesures des deux langages -> results/mesures.csv  (≈ 20 min)
make graphiques      # graphiques                -> results/fig*.png     (≈ 5 s)
```

`make mesures` écrit un seul fichier pour les deux langages, qui joint les deux
séries de mesures et calcule le rapport des temps, et
`results/mesures.csv`, dont la colonne `statut` marque les cas écartés
côté Python (ceux qui demanderaient plus d'un quart d'heure) ainsi que les
refus rencontrés. Les durées de ces cas sont extrapolées dans ce rapport à
partir des débits mesurés, et c'est signalé par le mot *écartée* dans les
tableaux.

État au moment de la rédaction : `make tests` 35/35, `make tests-py` 35/35,
`make comparer` 1 144 sorties comparées et **0 écart**.
