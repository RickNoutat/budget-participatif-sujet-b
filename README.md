# Sujet B — Allocation de budget participatif

Projet final d'algorithmie comparative. Une commune dispose d'une enveloppe et
d'une liste de projets, chacun avec un coût et un nombre de votes. Il faut
choisir le sous-ensemble de projets qui **maximise le total des votes** sans
dépasser l'enveloppe : c'est un problème du sac à dos 0/1.

Le même problème est résolu **quatre fois** (glouton, recherche exhaustive,
programmation dynamique, backtracking avec élagage) et dans **deux langages**
(C et Python), pour pouvoir comparer les approches entre elles et les deux
langages entre eux.

S'y ajoute une **cinquième approche, hors sujet**, demandée par le complément
du projet : la *rencontre au milieu* (`mitm`), exacte, qui coupe les projets en
deux moitiés. Elle est documentée dans [docs/ANNEXE_COMPLEMENT.pdf](docs/ANNEXE_COMPLEMENT.pdf).

**Équipe** : Rick Noutat, Mensah Mawulolo, Mouamar Adjaho.

Le rapport d'analyse est dans [`docs/RAPPORT.pdf`](docs/RAPPORT.pdf)
(6 parties, 6 pages), l'annexe sur l'algorithme complémentaire dans
[`docs/ANNEXE_COMPLEMENT.pdf`](docs/ANNEXE_COMPLEMENT.pdf), et le support
d'oral dans [`docs/SOUTENANCE.txt`](docs/SOUTENANCE.txt).
[`docs/notes_de_travail.md`](docs/notes_de_travail.md) est notre journal de
travail — la version longue, qui ne fait pas partie du rendu mais qui nous
sert de référence.

---

## 1. Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `c/` | sources C, `commun.c`, `commun.h` et le `Makefile` de compilation |
| `python/` | sources Python (`budget.py` et le paquet `sujetb/`) |
| `data/` | le générateur de données, et les jeux générés dans `data/donnees/` |
| `tests/` | les fichiers de test et la liste des cas (`cas_tests.txt`) |
| `bench/` | la liste des cas de mesure (`cas_mesures.txt`, `cas_vide.txt`) |
| `scripts/` | `comparer.py` et `mesurer.py` (fournis), plus nos scripts |
| `results/` | les mesures (CSV) et les graphiques |
| `docs/` | le rapport d'analyse, l'annexe du complément, le support d'oral |

`c/commun.c`, `c/commun.h`, `c/lanceur_memoire.c`, `scripts/comparer.py` et
`scripts/mesurer.py` sont les fichiers fournis avec le sujet, repris sans
modification.

Les deux arborescences se correspondent fichier par fichier, volontairement :
on peut lire les deux versions d'un algorithme côte à côte.

| Rôle | C | Python |
|---|---|---|
| types et constantes | `c/projet.h` | `python/sujetb/modele.py` |
| lecture, écriture, vérification | `c/io.c` | `python/sujetb/entree_sortie.py` |
| chronomètre, mémoire, tri | `c/outils.c` | `python/sujetb/outils.py` |
| glouton | `c/glouton.c` | `python/sujetb/glouton.py` |
| recherche exhaustive | `c/exhaustif.c` | `python/sujetb/exhaustif.py` |
| programmation dynamique | `c/dynamique.c` | `python/sujetb/dynamique.py` |
| backtracking | `c/backtracking.c` | `python/sujetb/backtracking.py` |
| rencontre au milieu (complément) | `c/mitm.c` | `python/sujetb/mitm.py` |
| bonus quartiers | `c/quartiers.c` | `python/sujetb/quartiers.py` |
| ligne de commande | `c/main.c` | `python/budget.py` |
| générateur | `data/generateur.c` | `data/generateur.py` |
| programme vide (mémoire de base) | `c/vide.c` | `python/vide.py` |

---

## 2. Tout reproduire

### Ce qu'il faut

* un compilateur C compatible C11 (`gcc` ou `clang`) et `make` ;
* Python 3.8 ou plus récent, sans aucune bibliothèque externe pour exécuter
  le programme ;
* `matplotlib` pour **retracer les graphiques** uniquement :
  `python3 -m pip install --user matplotlib`.

### Les commandes, dans l'ordre

```sh
make                # compile c/budget, c/vide, c/lanceur_memoire, data/generateur
make donnees        # (re)génère les jeux de données dans data/donnees/   (~2 s)
make tests          # batterie de tests de la version C                   (~20 s)
make tests-py       # la même batterie sur la version Python              (~4 min)
make comparer       # C et Python donnent-ils exactement la même chose ?  (~2 min)
make mesures        # campagne de mesure -> results/mesures.csv           (~20 min)
make graphiques     # graphiques -> results/fig*.png                      (~5 s)
make ecart          # écart glouton / optimum -> results/ecart_glouton.csv (~1 min)
make arrondi        # coût et gain de --arrondi -> results/arrondi.csv     (~1 min)
```

`make donnees` est reproductible à l'octet : le générateur utilise un
générateur pseudo-aléatoire écrit à la main (xorshift64\*) avec une **graine
fixée** pour chaque jeu, et il produit les mêmes fichiers en C et en Python.

`make mesures` efface `results/mesures.csv` avant de recommencer, pour que le
fichier corresponde exactement à une seule campagne. Plusieurs lignes
dépassent volontairement la limite de 60 s et ressortent en `DEPASSEMENT` :
c'est un résultat, pas une panne (voir la partie 4 du rapport).

### Détail des commandes de mesure

`make mesures` enchaîne les quatre appels suivants, tous avec la médiane de
5 exécutions et une limite de 60 s :

```sh
python3 scripts/mesurer.py --langage "C" \
    --cmd "c/budget" --cas bench/cas_mesures.txt --sortie results/mesures.csv
python3 scripts/mesurer.py --langage "Python" \
    --cmd "python3 python/budget.py" --cas bench/cas_mesures.txt \
    --sortie results/mesures.csv
python3 scripts/mesurer.py --langage "C (programme vide)" \
    --cmd "c/vide" --cas bench/cas_vide.txt --sortie results/mesures.csv
python3 scripts/mesurer.py --langage "Python (programme vide)" \
    --cmd "python3 python/vide.py" --cas bench/cas_vide.txt \
    --sortie results/mesures.csv
```

Les deux dernières lignes mesurent un programme qui ne fait rien : elles
donnent la **mémoire de base** de chaque langage, qu'il faut retrancher pour
comparer honnêtement la consommation des algorithmes.

`make ecart` et `make arrondi` produisent les deux analyses chiffrées que
citent les parties 5 et 6 du rapport :

* `results/ecart_glouton.csv` — l'écart entre le glouton et l'optimum sur
  130 instances, à 13 taux de remplissage différents ;
* `results/arrondi.csv` — pour chaque pas d'arrondi et chaque mode, les votes
  perdus, le dépassement d'enveloppe éventuel et le temps gagné.

`make comparer` lance :

```sh
python3 scripts/comparer.py --cmd1 "c/budget" \
    --cmd2 "python3 python/budget.py" --cas tests/cas_tests.txt
```

---

## 3. Utilisation du programme

```
budget <algorithme> <fichier> [options]
```

Les deux programmes ont **exactement** la même ligne de commande :

```sh
c/budget            glouton tests/00_exemple_sujet.txt
python3 python/budget.py glouton tests/00_exemple_sujet.txt
```

Algorithmes : `glouton`, `exhaustif`, `pd`, `pd-eco`, `backtracking`,
`mitm`, `tous`.
Python accepte en plus `pd-vectorise` (§ 9).

Un `-` à la place du fichier lit l'entrée standard.

| Option | Effet |
|---|---|
| `--format=texte\|csv` | format de sortie (texte par défaut) |
| `--entete-csv` | écrit la ligne d'en-tête du CSV |
| `--arrondi=N` | arrondit les coûts à un multiple de N euros et calcule en unités de N |
| `--arrondi-mode=proche\|inf\|sup` | mode d'arrondi (`proche` par défaut) |
| `--max-exhaustif=N` | refuse la recherche exhaustive au-delà de N projets (30 par défaut) |
| `--memoire-max=Mo` | plafond mémoire des tableaux de la PD (1024 par défaut) |
| `--elagage=strict\|rapide` | mode d'élagage du backtracking |
| `--limite-noeuds=N` | garde-fou du backtracking |
| `--quartiers` | BONUS : impose au moins un projet par quartier |
| `--force` | passe outre le refus de la recherche exhaustive |
| `--details` | ajoute la mémoire sur la sortie d'erreur |
| `--aide` | affiche l'aide |

---

## 4. Formats

### Entrée

```
n enveloppe
id cout votes            (n lignes)
```

Avec le bonus quartiers, une 4ᵉ colonne `quartier` sur chaque ligne de projet.
Les lignes vides et les lignes commençant par `#` sont ignorées. Tous les
calculs se font sur des entiers 64 bits.

Un fichier est **refusé** si l'en-tête n'a pas deux entiers, si `n` ou
l'enveloppe est négatif, si le nombre de lignes ne correspond pas à celui
annoncé, si un jeton n'est pas un entier, si un coût ou un nombre de votes est
négatif, si un identifiant apparaît deux fois, si les lignes n'ont pas toutes
le même nombre de colonnes, ou si une valeur sort des bornes 64 bits.

### Sortie

Sur la **sortie standard** :

```
VOTES 80
COUT 100
PROJETS 1 4
OPERATIONS 32
```

`PROJETS` donne les identifiants par ordre croissant, et la ligne est vide
quand aucun projet n'est financé. `OPERATIONS` compte le travail réellement
effectué, et sa définition est la même dans les deux langages :

| Algorithme | `OPERATIONS` compte |
|---|---|
| `glouton` | les projets examinés |
| `exhaustif` | les combinaisons testées |
| `pd`, `pd-eco` | les cases de tableau calculées |
| `backtracking` | les nœuds explorés de l'arbre |
| `mitm` | les sous-ensembles énumérés dans les deux moitiés, plus les étapes de dichotomie |

C'est l'invariant le plus fort entre les deux langages : à instance égale, les
deux programmes affichent le **même** nombre d'opérations.

Sur la **sortie d'erreur** :

```
TEMPS_MS 0.003
```

Avec `tous`, une clé par algorithme : `TEMPS_GLOUTON_MS`, `TEMPS_EXHAUSTIF_MS`,
`TEMPS_PD_MS`, `TEMPS_PD_ECO_MS`, `TEMPS_BACKTRACKING_MS`.

### Erreurs et codes de retour

Toute erreur — fichier illisible, entrée invalide, algorithme inconnu, option
inconnue, calcul refusé, auto-vérification en échec — affiche

```
ERREUR <explication>
```

sur la sortie d'erreur, n'écrit rien sur la sortie standard, et le programme
se termine avec le **code 1**. Tout va bien : **code 0**. Il n'y a pas d'autre
code de retour, dans aucun des deux langages.

---

## 5. Règle de départage

C'est le point qui doit être **identique dans les deux langages**, et qui
l'est : `make comparer` le vérifie sur les 36 cas de `tests/cas_tests.txt`, et
`make tests` sur 300 instances aléatoires. Une solution A est strictement
meilleure qu'une solution B si :

1. **A rapporte plus de votes** ;
2. à votes égaux, **A coûte moins cher** (on ne dépense pas l'argent des
   habitants pour rien) ;
3. à coût égal, **A contient le projet de plus petit identifiant parmi ceux
   sur lesquels les deux solutions diffèrent** (on privilégie les projets
   déposés en premier).

Cette règle définit un ordre **total** : pour une instance donnée il existe une
et une seule réponse, et les quatre algorithmes la trouvent, dans les deux
langages.

Mise en œuvre dans chaque approche :

* **glouton** : règle imposée par le sujet — tri par produit en croix
  (`a.votes * b.cout > b.votes * a.cout`, aucune division, aucun flottant), et
  à rapport égal le plus petit identifiant d'abord. Les projets de **coût nul**
  sont classés à part, sans quoi le produit en croix vaut 0 des deux côtés et
  la comparaison n'est plus transitive : l'ordre dépendrait alors de
  l'algorithme de tri, donc du langage ;
* **exhaustif** et **backtracking** : comparaison directe des trois critères ;
* **programmation dynamique** : le tableau mémorise en parallèle le *coût
  minimal* qui atteint chaque total de votes (règle 2) et il est rempli **du
  plus grand au plus petit identifiant**. La remontée parcourt donc les projets
  du plus petit au plus grand identifiant et prend le projet dès qu'il reste
  compatible avec l'optimum : c'est exactement la règle 3.

Deux précisions honnêtes :

* avec `--arrondi=N`, la règle 2 s'applique au coût arrondi utilisé par le
  calcul, pas au coût réel ;
* avec `--quartiers`, la PD traite les projets quartier par quartier : l'ordre
  de remontée n'est plus l'ordre global des identifiants, donc la règle 3 peut
  désigner une autre combinaison que la recherche exhaustive. `VOTES` et `COUT`
  restent identiques.

---

## 6. Auto-vérification

Avant d'afficher quoi que ce soit, le programme recalcule le coût et les votes
à partir de la liste des projets retenus et vérifie que :

* le coût total ne dépasse pas l'enveloppe ;
* les totaux annoncés sont bien ceux de la liste ;
* chaque quartier est servi quand la contrainte est active.

En cas d'échec, rien n'est affiché sur la sortie standard, le message part sur
la sortie d'erreur sous la forme `ERREUR ...` et le code de retour vaut 1.
Seule exception : avec `--arrondi`, un dépassement de l'enveloppe est une
conséquence connue de l'arrondi — il est signalé comme un avertissement
(`statut = arrondi_depasse` en CSV) et non comme un bug.

---

## 7. Les approches

| Approche | Temps | Mémoire | Exacte ? |
|---|---|---|---|
| `glouton` | O(n log n) | O(n) | non, approximation |
| `exhaustif` | O(2ⁿ · n) | O(n) | oui |
| `pd` | O(n · M) | O(n · M) | oui |
| `pd-eco` | O(n · M) | O(n + M) | oui |
| `backtracking` | O(2ⁿ) au pire | O(n) | oui |
| `mitm` *(complément, hors sujet)* | O(n · 2^(n/2)) | O(2^(n/2)) | oui |

`M` est la **valeur** de l'enveloppe, pas la taille de l'entrée : la
programmation dynamique est *pseudo-polynomiale*. `--arrondi=N` divise `M`
par `N` et c'est ce qui la rend utilisable sur les vraies tailles du sujet.

`pd-eco` est l'optimisation mémoire demandée en bonus : elle ne garde que deux
lignes de la table des coûts et un bit par case pour la remontée, au lieu de
toute la table.

`mitm` est l'algorithme supplémentaire demandé par le complément du projet
(Horowitz & Sahni, 1974). Il remplace avantageusement la recherche exhaustive
— même réponse exacte, plusieurs milliers de fois plus vite, et 50 projets au
lieu de 25 — mais il reste très loin derrière le backtracking sur les trois
communes du sujet, et son mur mémoire arrive tôt (769 Mo à 50 projets, refus à
60). Le raisonnement complet, l'exemple déroulé et les mesures sont dans
[docs/ANNEXE_COMPLEMENT.pdf](docs/ANNEXE_COMPLEMENT.pdf).

---

## 8. Jeux de données et cas de test

`make donnees` écrit dans `data/donnees/` :

* les **trois communes du sujet** : `petite_commune.txt` (50 projets,
  500 000 €), `ville_moyenne.txt` (500 projets, 2 M€),
  `metropole.txt` (5 000 projets, 20 M€) ;
* la série pour la **recherche exhaustive**, enveloppe à la moitié du coût
  total : `exhaustif_10` à `exhaustif_30` ;
* une série à **nombre de projets variable** (`n_50` … `n_3200`, enveloppe
  fixée à 500 000 €) ;
* une série à **enveloppe variable** (`env_125000` … `env_4000000`,
  200 projets) ;
* des cas particuliers : `tout_rentre_25`, `quartiers_18`, `quartiers_50`, et
  `pire_cas_50` / `pire_cas_60` où les votes sont exactement proportionnels
  aux coûts, ce qui rend la borne du backtracking inutile ;
* `instance_personnelle.txt` (6 projets, graine 2026) : l'instance de notre
  groupe, assez petite pour être déroulée à la main. C'est elle qui sert
  d'exemple dans la fiche de l'algorithme complémentaire, et le glouton s'y
  trompe (93 votes au lieu de 97).

Les coûts sont tirés entre 5 000 et 500 000 €, les votes entre 10 et 5 000,
comme le demande le sujet, et le coût total dépasse toujours l'enveloppe.

`tests/` contient un fichier par cas limite, numéroté, dont les **sept cas
exigés par le sujet** : aucun projet, enveloppe nulle, tous les projets
rentrent, un projet plus cher que l'enveloppe, plusieurs combinaisons à votes
égaux, coût ou votes négatif, nombre de lignes différent de celui annoncé.
S'y ajoutent six autres entrées invalides et trois cas particuliers.
`tests/cas_tests.txt` liste les 36 cas passés aux deux langages.

---

## 9. Bonus

* **`pd-eco`** : la programmation dynamique en mémoire réduite, décrite plus
  haut. Le gain est chiffré dans la partie 5 du rapport.
* **`--quartiers`** : impose au moins un projet financé par quartier. Le
  fichier doit avoir une 4ᵉ colonne. Implémenté pour `glouton`, `exhaustif`
  et `pd` ; le backtracking le refuse proprement.
* **`pd-vectorise`** (Python seulement) : la même programmation dynamique
  écrite avec les opérations globales du langage plutôt qu'avec des boucles,
  pour mesurer ce que le langage sait faire quand on arrête de lui faire
  compter case par case. Il ne fait pas partie de `tous`, pour que `tous`
  reste comparable entre les deux langages.

---

## 10. Limites connues

* La PD est pseudo-polynomiale. À l'euro près sur la métropole, sa table
  demanderait 1,5 **téraoctet** : le programme le calcule, le dit, et refuse
  avec un message clair plutôt que de planter.
* Au-delà de 100 projets avec une enveloppe de 500 000 €, `pd` dépasse le
  plafond de 1 Go et refuse ; `pd-eco` passe. C'est exactement la mesure de la
  partie 5 du rapport.
* Le backtracking est exponentiel dans le pire cas. Le garde-fou
  `--limite-noeuds` arrête l'exploration et le signale plutôt que de tourner
  indéfiniment.
* La recherche exhaustive est refusée au-delà de 30 projets ; le programme
  mesure alors la vitesse réelle de la machine sur un échantillon et annonce
  le temps qu'il faudrait (1,58 an pour les 50 projets de la petite commune en
  C). `--force` permet de la lancer quand même, ce que fait
  `bench/cas_mesures.txt` pour que la mesure constate le `DEPASSEMENT`.
* `--arrondi` peut rendre une solution qui dépasse réellement l'enveloppe ;
  c'est détecté et signalé.
* Les deux implémentations rendent la **même réponse**, mais pas dans le même
  temps : les seuils d'utilisabilité ne sont donc pas les mêmes en C et en
  Python. Le rapport chiffre l'écart approche par approche.

---

## 11. Ce qui garantit que les deux langages donnent la même réponse

* le **même ordre total** de départage, et la même règle de classement des
  projets de coût nul ;
* le **même parcours** dans chaque algorithme : la PD remplit son tableau dans
  le même sens, la recherche exhaustive énumère les masques binaires dans le
  même ordre, le backtracking visite les branches dans le même ordre ;
* la **même définition de `OPERATIONS`**, qui sert de témoin : si les deux
  programmes affichaient un compte différent, ils ne feraient pas le même
  travail, même en donnant la même réponse ;
* la **même lecture** : les mêmes fichiers sont refusés, avec la même
  explication ;
* le **même générateur** : `data/generateur.c` et `data/generateur.py`
  produisent des fichiers identiques à l'octet, parce que le générateur
  pseudo-aléatoire est écrit à la main des deux côtés (Python masque à chaque
  étape avec `& 0xFFFFFFFFFFFFFFFF` pour imiter le dépassement silencieux du
  `unsigned long long` du C) ;
* `make comparer` le vérifie automatiquement, sortie standard **et** code de
  retour, sur les 36 cas de `tests/cas_tests.txt`.

Côté mémoire, Python utilise `array('q')` (8 octets par case, comme le C) et
`bytearray` pour les bits de remontée, de façon que la comparaison de mémoire
porte sur les algorithmes et non sur la représentation des entiers.
