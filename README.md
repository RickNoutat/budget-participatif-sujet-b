# Sujet B — Allocation de budget participatif

**Deux implémentations complètes et interchangeables** — une en C, une en
Python — des quatre approches demandées par le sujet : glouton, recherche
exhaustive, programmation dynamique et backtracking avec élagage, plus les
deux bonus (réduction mémoire de la PD, contrainte « au moins un projet par
quartier »).

Les deux versions implémentent le *même* algorithme, avec la même règle de
départage, et `make comparer` vérifie qu'elles rendent la même sortie —
octet pour octet, ligne `OPERATIONS` et code de retour compris. C'est ce qui
permet d'attribuer chaque écart de performance au langage, et non à une
différence de programme.

---

## 1. Compilation et exécution

### Version C

```sh
make                 # produit ./budget et ./generateur
make debug           # mêmes binaires avec AddressSanitizer + UBSan
make tests           # batterie de tests (dont 300 vérifications croisées)
make donnees         # génère les jeux de données dans data/
make bench           # mesures du C dans resultats/
make clean           # supprime les objets
```

Aucune dépendance en dehors de la bibliothèque standard C (C11) et de `-lm`.
Compilé sans aucun avertissement avec `-Wall -Wextra -Wpedantic`.

Tous les calculs utilisent `long long` (64 bits), comme l'impose le sujet.
Le produit en croix du glouton vaut jusqu'à 5 000 × 500 000 = 2,5·10⁹ : il ne
tient pas sur 32 bits, d'où l'obligation du 64 bits.

### Version Python

```sh
python3 python/budget.py --algo=pd data/petite_commune.txt
python3 python/generateur.py --n=50 --enveloppe=500000 --graine=101

make tests-py        # la même batterie de tests, sur la version Python
make comparer        # vérifie que C et Python rendent la même chose
make bench-py        # mesures du Python dans resultats/
```

Rien à installer et rien à compiler : seule la bibliothèque standard est
utilisée. Le code n'emploie aucune syntaxe récente : il a été vérifié sur
CPython 3.9.6 (celui livré avec macOS) et sur CPython 3.15.2.
`PYTHON=... make bench-py` choisit l'interpréteur.

Les entiers de Python sont de taille arbitraire : la contrainte 64 bits du
sujet est donc **vérifiée explicitement à la lecture** du fichier, pour que
les deux implémentations refusent exactement les mêmes entrées. Les tableaux
de la programmation dynamique utilisent `array('q')`, soit 8 octets par case
comme un `long long` : les chiffres de mémoire des deux versions sont
directement comparables.

---

## 2. Utilisation

Les deux programmes prennent les mêmes options, écrivent la même chose et
rendent les mêmes codes de retour. Partout dans ce document, `./budget` et
`python3 python/budget.py` sont interchangeables.

```sh
./budget [options] fichier
./budget --algo=pd data/petite_commune.txt
./budget --aide

python3 python/budget.py --algo=pd data/petite_commune.txt
```

| Option | Effet |
|---|---|
| `--algo=NOM` | `glouton` (défaut), `exhaustif`, `pd`, `pd-eco`, `backtracking`, `tous` |
| `--algo=pd-vectorise` | **Python uniquement** : la même PD écrite avec les opérations globales du langage (§ 13) |
| `--format=texte\|csv` | sortie lisible (défaut) ou ligne CSV pour les mesures |
| `--entete-csv` | écrit la ligne d'en-tête du CSV |
| `--arrondi=N` | arrondit les coûts à un multiple de N € et calcule en unités de N |
| `--arrondi-mode=M` | `proche` (défaut), `inf`, `sup` |
| `--max-exhaustif=N` | refuse la recherche exhaustive au-delà de N projets (défaut 30) |
| `--memoire-max=Mo` | plafond mémoire des tableaux de la PD (défaut 1024) |
| `--elagage=strict\|rapide` | mode d'élagage du backtracking (défaut `strict`) |
| `--limite-noeuds=N` | garde-fou du backtracking (défaut 200 000 000) |
| `--quartiers` | **bonus** : impose au moins un projet par quartier |
| `--force` | passe outre les refus de la recherche exhaustive |
| `--details` | temps et mémoire sur la sortie d'erreur |

Codes de retour : `0` succès, `1` erreur d'usage, `2` entrée invalide,
`3` calcul refusé (trop long ou trop de mémoire), `4` auto-vérification en échec.

---

## 3. Formats

### Entrée

```
5 100
1 40 30
2 50 45
3 30 20
4 60 50
5 20 10
```

Ligne 1 : nombre de projets, puis enveloppe. Lignes suivantes : identifiant,
coût, nombre de votes. Une **4e colonne facultative** donne le quartier
(bonus). Les lignes vides et les lignes commençant par `#` sont ignorées.

Une entrée est **invalide** (code 2) si : un jeton n'est pas un entier 64 bits,
l'en-tête n'a pas exactement 2 valeurs, une ligne de projet n'a pas 3 ou 4
valeurs, le nombre de lignes ne correspond pas au nombre annoncé, un coût ou un
nombre de votes est négatif, ou un identifiant apparaît deux fois (la mairie ne
peut pas financer deux fois le même projet).

### Sortie

```
VOTES 80
COUT 100
PROJETS 1 4
OPERATIONS 32
```

`OPERATIONS` compte le travail effectué, et son sens dépend de l'approche —
c'est ce que demande le sujet :

| Approche | Ce que compte OPERATIONS |
|---|---|
| glouton | projets examinés (le coût du tri n'y est pas compté) |
| exhaustif | combinaisons testées, soit 2ⁿ |
| pd / pd-eco | cases du tableau calculées par la récurrence, soit n × (M+1) |
| backtracking | nœuds explorés dans l'arbre de décision |

Si aucun projet n'est choisi, la ligne `PROJETS` reste vide.

---

## 4. Règle de départage

C'est le point qui doit être **identique dans les deux langages**, et qui l'est :
`make comparer` le vérifie sur 1 144 sorties (§ 12). Une solution A est
strictement meilleure qu'une solution B si :

1. **A rapporte plus de votes** ;
2. à votes égaux, **A coûte moins cher** (on ne dépense pas l'argent des
   habitants pour rien) ;
3. à coût égal, **A contient le projet de plus petit identifiant parmi ceux sur
   lesquels les deux solutions diffèrent** (on privilégie les petits
   identifiants, donc les projets déposés en premier).

Cette règle définit un ordre total : pour une instance donnée, il existe une et
une seule réponse, et les quatre algorithmes la trouvent — dans les deux
langages. C'est vérifié automatiquement sur 300 instances aléatoires par
`make tests` et `make tests-py`, puis entre les deux implémentations par
`make comparer`.

Mise en œuvre dans chaque approche :

* **glouton** : règle imposée par le sujet — tri par produit en croix
  (`a.votes * b.cout > b.votes * a.cout`, aucune division), et à rapport égal le
  plus petit identifiant d'abord. Les projets de **coût nul** sont classés à
  part, sans quoi le produit en croix vaut 0 des deux côtés et la comparaison
  n'est plus transitive : l'ordre dépendrait alors de l'algorithme de tri, donc
  du langage (§ 12) ;
* **exhaustif** et **backtracking** : comparaison directe des trois critères ;
* **programmation dynamique** : le tableau mémorise en parallèle le *coût
  minimal* qui atteint chaque total de votes (règle 2) et il est rempli **du
  plus grand au plus petit identifiant**. La remontée parcourt donc les projets
  du plus petit au plus grand identifiant, et prend le projet dès qu'il reste
  compatible avec l'optimum : c'est exactement la règle 3.

Deux précisions honnêtes :

* avec `--arrondi=N`, la règle 2 s'applique au coût arrondi utilisé par le
  calcul, pas au coût réel ;
* avec `--quartiers`, la PD traite les projets quartier par quartier : l'ordre
  de remontée n'est plus l'ordre global des identifiants, donc la règle 3 peut
  désigner une autre combinaison que la recherche exhaustive. `VOTES` et `COUT`
  restent identiques.

---

## 5. Auto-vérification

Avant d'afficher quoi que ce soit, le programme recalcule le coût et les votes
à partir de la liste des projets retenus et vérifie que :

* le coût total ne dépasse pas l'enveloppe ;
* les totaux annoncés sont bien ceux de la liste ;
* chaque quartier est servi quand la contrainte est active.

En cas d'échec, rien n'est affiché sur la sortie standard, le message part sur
la sortie d'erreur et le code de retour vaut 4. Seule exception : avec
`--arrondi`, un dépassement de l'enveloppe est une conséquence connue de
l'arrondi — il est signalé comme un avertissement (`statut = depassement` en
CSV) et non comme un bug.

---

## 6. Les quatre approches

| Approche | Temps | Mémoire | Optimal ? |
|---|---|---|---|
| glouton | O(n log n) | O(n) | non |
| exhaustif | O(2ⁿ · n) | O(n) | oui |
| pd (fiche B3) | O(n · M) | O(n · M) | oui |
| pd-eco | O(n · M) | O(M + n·M/8 bits) | oui |
| backtracking | exponentiel au pire | O(n) | oui |

`n` = nombre de projets, `M` = enveloppe exprimée dans l'unité de calcul.

Ces complexités sont celles de l'algorithme : elles sont les mêmes en C et en
Python, et les deux implémentations exécutent d'ailleurs **exactement le même
nombre d'opérations** (c'est ce que vérifie la ligne `OPERATIONS`). Ce qui
change d'un langage à l'autre, c'est le coût d'une opération — donc la
constante, pas la courbe. Le rapport le mesure.

**Comment le backtracking sait qu'une branche est perdue** (le sujet demande de
le trouver soi-même) : on relâche la contrainte « entier ou rien » et on
autorise des fractions de projet. Les projets restants étant triés par rapport
votes/coût décroissant, le meilleur remplissage fractionnaire consiste à les
prendre entiers tant qu'ils rentrent, puis une fraction du premier qui ne rentre
plus. Aucune solution entière de la branche ne peut dépasser cette borne. Si
`borne < meilleur déjà connu`, la branche est abandonnée. Le record initial est
celui du glouton, ce qui rend l'élagage efficace dès le premier nœud.

L'élagage `strict` ne coupe que si `borne < record` : les branches qui égalent
le record sont explorées, ce qui garantit la règle de départage. L'élagage
`rapide` coupe aussi à égalité : même total de votes, mais la combinaison
rendue peut être une autre de même valeur.

---

## 7. Jeux de données

`make donnees` fabrique tout dans `data/`. Le générateur utilise un
pseudo-aléatoire écrit à la main (xorshift64\*) : à graine égale, les fichiers
sont identiques sur toutes les machines et dans tous les langages, donc les
mesures sont reproductibles.

| Fichier | Contenu |
|---|---|
| `petite_commune.txt` | 50 projets, 500 000 € |
| `ville_moyenne.txt` | 500 projets, 2 M€ |
| `metropole.txt` | 5 000 projets, 20 M€ |
| `exhaustif_10/15/20/22/24/25/26/28/30.txt` | enveloppe = moitié du coût total |
| `n_50 … n_3200.txt` | enveloppe fixe 500 000 €, nombre de projets variable |
| `env_125000 … env_4000000.txt` | 200 projets, enveloppe variable |
| `quartiers_18.txt`, `quartiers_50.txt` | 4e colonne quartier (bonus) |
| `tout_rentre_25.txt` | enveloppe égale au coût total |

Coûts tirés entre 5 000 € et 500 000 €, votes entre 10 et 5 000, coût total
toujours supérieur à l'enveloppe (sauf `tout_rentre_25.txt`, volontairement).

```sh
./generateur --n=500 --enveloppe=2000000 --graine=102 --sortie=data/x.txt
./generateur --n=20  --enveloppe=moitie --graine=7 --quartiers=4
```

---

## 8. Tests

Trois niveaux, qui répondent à trois questions différentes.

### `make tests` — le programme est-il correct ? (environ 20 s)

1. l'exemple du sujet donne bien `VOTES 80 / COUT 100 / PROJETS 1 4` pour les
   quatre algorithmes exacts, et `75 / 90 / 1 2` pour le glouton ;
2. l'exemple de la fiche B1 donne 70 votes pour 50 € ;
3. les **17 cas limites** rendent le bon code de retour (fichier vide,
   enveloppe nulle, tout rentre, projet plus cher que l'enveloppe, ex æquo,
   coût négatif, votes négatifs, lignes manquantes, lignes en trop, jeton non
   entier, identifiant dupliqué, colonnes incohérentes, tableau trop grand,
   coûts nuls, dépassement de la borne 64 bits) ;
4. **300 instances aléatoires** : `exhaustif`, `pd`, `pd-eco` et `backtracking`
   rendent exactement les mêmes trois lignes, et le glouton ne dépasse jamais
   l'optimum ;
5. 100 instances : l'élagage rapide rend le même total de votes que le strict ;
6. 60 instances : avec la contrainte de quartiers, la PD et la recherche
   exhaustive donnent les mêmes votes et le même coût ;
7. aucune alerte d'auto-vérification sur les jeux de données réels.

Les cas limites sont des fichiers lisibles dans `tests/cas_limites/`.

### `make tests-py` — la version Python est-elle correcte ?

Exactement la même batterie, les mêmes attendus, mais exécutée sur
`python/budget.py`. Le script accepte `BUDGET` et `GENERATEUR` dans
l'environnement, donc il n'y a pas deux jeux de tests à maintenir — un seul,
pointé sur l'une ou l'autre implémentation.

### `make comparer` — les deux versions sont-elles d'accord ?

C'est le test propre à un projet en deux langages, et le plus exigeant :
il compare les sorties **complètes** des deux programmes, caractère pour
caractère, code de retour compris (§ 12).

---

## 9. Bonus

**Mémoire de la PD** (`--algo=pd-eco`) : au lieu de garder tout le tableau, on
ne garde que deux lignes de valeurs plus **un bit par case** indiquant si le
projet a été pris. On passe de `16·n·M` octets à `32·M + n·M/8` octets, soit un
facteur 21 mesuré sur la petite commune (389 Mo → 18,2 Mo) et un facteur 128
quand n est grand. Le résultat est rigoureusement identique à celui de
`--algo=pd` (vérifié sur les 300 instances de test).

**Contrainte de quartiers** (`--quartiers`, 4e colonne) : on traite les
quartiers l'un après l'autre avec deux couches, « quartier pas encore servi » et
« quartier déjà servi ». La complexité reste O(n·M). Disponible pour `glouton`
(heuristique), `exhaustif` et `pd` ; pas pour `backtracking`.

Le glouton réserve d'abord le projet **le moins cher** de chaque quartier : la
somme de ces coûts minore le coût de toute solution valide, donc s'il échoue à
cette étape, c'est qu'aucune solution n'existe. Il reste une heuristique
(44 153 votes pour la PD contre 41 957 pour le glouton sur `quartiers_50.txt`).

---

## 10. Limites connues

* La PD est *pseudo-polynomiale* : son coût dépend de la **valeur** de
  l'enveloppe. En euros, la métropole demanderait 12,5 Go — refusé proprement
  avec un message, pas de plantage.
* Le backtracking est exponentiel dans le pire cas. Le garde-fou
  `--limite-noeuds` arrête l'exploration et le signale (`statut = refuse`)
  plutôt que de tourner indéfiniment.
* La recherche exhaustive est refusée au-delà de 30 projets ; le programme
  mesure alors la vitesse réelle de la machine sur un échantillon et affiche le
  temps qu'il faudrait (1,5 an pour 50 projets en C, 36 ans en Python ;
  10^1490 et 10^1492 ans pour 5 000 projets).
* `--arrondi` peut rendre une solution qui dépasse réellement l'enveloppe ;
  c'est détecté et signalé, voir le rapport.
* Les deux implémentations rendent la **même réponse**, mais pas dans le même
  temps : les seuils d'utilisabilité ne sont donc pas les mêmes en C et en
  Python. Le rapport chiffre l'écart approche par approche ; en résumé, la
  recherche exhaustive et la programmation dynamique perdent beaucoup en
  Python, alors que le glouton et le backtracking y restent parfaitement
  utilisables.
* La recherche exhaustive estime le temps qu'il faudrait en exécutant un
  échantillon de combinaisons. L'échantillon est fixé à 2²⁰ en C ; en Python
  il est adaptatif (il double jusqu'à dépasser 20 ms), sinon l'estimation
  elle-même ferait attendre. Cette estimation ne sort que sur la sortie
  d'erreur : la sortie standard reste identique dans les deux langages.

---

## 11. Organisation du code

Les deux arborescences se correspondent fichier par fichier, volontairement :
on peut lire les deux versions d'un algorithme côte à côte.

| Rôle | C | Python |
|---|---|---|
| types communs | `src/projet.h` | `python/sujetb/modele.py` |
| lecture, validation, affichage, auto-vérification | `src/io.c` | `python/sujetb/entree_sortie.py` |
| chronomètre, mémoire, tri par produit en croix | `src/outils.c` | `python/sujetb/outils.py` |
| approche 1, glouton (fiche B1) + quartiers | `src/glouton.c` | `python/sujetb/glouton.py` |
| approche 2, exhaustive (fiche B2) + quartiers | `src/exhaustif.c` | `python/sujetb/exhaustif.py` |
| approche 3, PD (fiche B3) + version économe | `src/dynamique.c` | `python/sujetb/dynamique.py` |
| approche 4, backtracking (défi) | `src/backtracking.c` | `python/sujetb/backtracking.py` |
| bonus quartiers par PD | `src/quartiers.c` | `python/sujetb/quartiers.py` |
| ligne de commande | `src/main.c` | `python/budget.py` |
| générateur de jeux de données | `tools/generateur.c` | `python/generateur.py` |
| — (spécifique Python, § 13) | — | `python/sujetb/dynamique_rapide.py` |

```
scripts/generer_donnees.sh   fabrique data/ (graines fixes)
scripts/tests.sh             batterie de tests ; BUDGET=... la pointe sur Python
scripts/comparer.sh          vérification croisée C / Python
scripts/benchmark.sh         mesures du C        -> resultats/mesures.csv
scripts/benchmark_python.sh  mesures du Python   -> resultats/mesures_python.csv
scripts/comparer_mesures.py  joint les deux      -> resultats/comparaison.csv
tests/cas_limites/           les cas limites du sujet, en clair
resultats/                   CSV produits par make bench et make bench-py
RAPPORT.md                   réponses aux questions du sujet, chiffres à l'appui
```

---

## 12. Les deux implémentations

Le sujet demande deux langages. Les deux versions sont complètes : mêmes
algorithmes, mêmes options, mêmes formats, mêmes codes de retour.

### Ce qui garantit qu'elles donnent la même réponse

Une comparaison de performances n'a de sens que si les deux programmes font
réellement la même chose. Cinq points l'assurent :

1. **Le même générateur de données.** `xorshift64*` est réécrit à
   l'identique ; en Python le masquage sur 64 bits est explicite
   (`& 0xFFFF...`) puisque les entiers n'y débordent jamais tout seuls. À
   graine égale, les deux générateurs produisent des fichiers **identiques à
   l'octet près** — c'est le premier test de `make comparer`.
2. **La même règle de départage** (§ 4), y compris le remplissage de la PD
   par identifiants décroissants et la préférence pour le projet pris à
   égalité parfaite.
3. **Le même compte `OPERATIONS`** (§ 3) : c'est un invariant très sensible,
   qui attrape le moindre écart d'ordre de parcours ou de condition d'arrêt.
4. **La même validation d'entrée.** Les messages d'erreur sont identiques
   caractère pour caractère, et la borne 64 bits est vérifiée explicitement
   côté Python (`tests/cas_limites/17_borne_64_bits.txt`).
5. **La même comptabilité mémoire.** Python utilise `array('q')` et
   `bytearray`, soit exactement la même occupation qu'un tableau de
   `long long` ou d'octets en C.

Deux différences sont volontaires, et ne portent pas sur le résultat d'un
calcul : le message de `--aide` annonce « version 1.0, **Python** » pour que
l'on sache ce que l'on exécute, et il liste l'option `pd-vectorise` (§ 13)
qui n'existe que de ce côté.

`make comparer` compare les sorties **complètes** (les quatre lignes, les
messages d'erreur et le code de retour) sur : les deux exemples du sujet, les
17 cas limites, 100 instances aléatoires × 5 algorithmes, 25 instances × 3
modes d'arrondi × 5 algorithmes, 40 instances sous contrainte de quartiers,
40 instances en élagage rapide, et les jeux de données réels du sujet —
backtracking sur les 5 000 projets de la métropole compris.

### Ce que le portage a révélé

Écrire la seconde version a mis au jour un défaut de la première, qui n'était
visible dans aucun test : le tri du glouton comparait les rentabilités par
produit en croix, et pour deux projets de **coût nul** ce produit vaut 0 des
deux côtés. La comparaison n'était donc pas transitive, et l'ordre obtenu
dépendait de l'algorithme de tri — donc du langage. Les deux versions
classent maintenant explicitement les projets en trois catégories (coût nul
avec des votes, coût non nul, coût nul sans vote), ce qui fait de la
comparaison un **ordre total** : `qsort` et le tri de Python ne peuvent plus
donner deux résultats différents. Le cas est devenu
`tests/cas_limites/16_cout_nul.txt`.

C'est l'intérêt concret de faire le travail deux fois : la seconde
implémentation est le meilleur test de la première.

---

## 13. `pd-vectorise` : la même PD écrite en Python

`python/sujetb/dynamique.py` est un portage fidèle du C — même algorithme,
même structure, boucle explicite sur chaque case. Il répond à la question
« que coûte le même programme dans l'autre langage ? ».

`python/sujetb/dynamique_rapide.py` (`--algo=pd-vectorise`, Python
uniquement) répond à la question suivante : « que peut faire Python quand on
l'écrit comme du Python ? ». L'algorithme, le résultat et le compte
`OPERATIONS` sont identiques ; seule l'écriture change. Deux idées :

* **une seule valeur au lieu de deux tableaux.** Au lieu de suivre les votes
  et le coût en parallèle, on range le couple dans un entier :
  `clef = votes × K − coût`, avec `K` supérieur au coût total. Comparer deux
  clefs revient exactement à comparer d'abord les votes, puis à coût égal le
  moins cher : c'est la règle de départage, en une seule comparaison
  d'entiers. La mise à jour d'une ligne devient alors un `map(max, ...)`, qui
  s'exécute dans le code C de l'interpréteur au lieu de faire des millions
  d'allers-retours dans la machine virtuelle ;
* **un octet de trace par case au lieu d'un bit**, parce que fabriquer un
  champ de bits case par case annulerait le gain. C'est le compromis assumé
  de cette variante : plus rapide que `pd-eco`, mais 8 fois plus de mémoire
  de trace.

`make comparer` vérifie que `pd-vectorise` et `pd-eco` rendent exactement la
même sortie sur 60 instances. Cette variante n'entre pas dans `--algo=tous`,
pour que `tous` désigne la même liste d'algorithmes dans les deux langages.
