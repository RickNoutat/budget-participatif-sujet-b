"""
dynamique_rapide.py - la MEME recurrence que dynamique.py, ecrite avec les
operations globales de Python (tranches, map, comprehensions) au lieu d'une
boucle sur les cases.

Pourquoi ce module existe
-------------------------
dynamique.py est un portage fidele du C : meme algorithme, meme structure
de code, boucle explicite sur chaque case. Il repond a la question "que
coute le meme programme dans l'autre langage ?".

Ce module repond a la question suivante : "que peut faire Python quand on
l'ecrit comme du Python ?". L'algorithme, les resultats et le compte
OPERATIONS sont identiques ; seule l'ecriture change. Les boucles internes
descendent dans le code C de l'interpreteur (map, max, tranches d'array),
ce qui evite des millions d'allers-retours dans la machine virtuelle.

Deux idees
----------
1. Au lieu de deux tableaux paralleles (votes et cout), on range le couple
   dans un seul entier :  clef = votes * K - cout  avec K superieur au cout
   total. Comparer deux clefs revient exactement a comparer d'abord les
   votes puis, a votes egaux, le cout le plus faible : c'est la regle de
   departage, en une seule comparaison d'entiers. La ligne se met donc a
   jour avec un simple map(max, ...).
2. La trace de la remontee est gardee a raison d'un OCTET par case et non
   d'un bit, parce que fabriquer un champ de bits case par case annulerait
   le gain de vitesse. C'est le compromis assume de cette variante : elle
   est plus rapide que pd-eco mais occupe 8 fois plus de memoire de trace.

Disponible uniquement dans l'implementation Python, sous le nom
l'algorithme pd-vectorise. Il n'entre pas dans "tous", pour que `tous`
designe la meme liste d'algorithmes dans les deux langages.
"""

from array import array

from .entree_sortie import solution_recalculer
from .modele import MAX_I64
from .outils import chrono_ms


def algo_pd_vectorise(inst, sol, memoire_max):
    sol.remettre_a_zero()
    n = inst.n
    M = inst.enveloppe_calc
    largeur = M + 1

    couts = [p.cout_calc for p in inst.projets]
    votes = [p.votes for p in inst.projets]

    # K doit depasser le cout de n'importe quelle selection.
    K = sum(couts) + 1
    if sum(votes) * K > MAX_I64:
        sol.complet = False
        sol.message = ("refus : les totaux ne tiennent plus dans la clef "
                       "64 bits de cette variante (utilisez "
                       "l'algorithme pd-eco)")
        return -1

    besoin = 2 * largeur * 8 + n * largeur
    if besoin > memoire_max:
        sol.complet = False
        sol.message = ("refus : il faudrait %.1f Mo (limite %.1f Mo ; "
                       "essayez l'algorithme pd-eco ou --arrondi=1000)"
                       % (besoin / 1048576.0, memoire_max / 1048576.0))
        return -1

    try:
        ligne = array("q", bytes(8 * largeur))
        traces = []
    except MemoryError:
        sol.complet = False
        sol.message = ("memoire insuffisante (%.1f Mo demandes)"
                       % (besoin / 1048576.0))
        return -1

    t0 = chrono_ms()
    zeros = bytes(largeur)
    operations = 0
    inferieur_ou_egal = int.__le__

    for i in range(1, n + 1):
        p = n - i                              # identifiants decroissants
        c = couts[p]
        operations += largeur
        if c >= largeur:                       # le projet ne rentre jamais
            traces.append(zeros)
            continue
        poids = votes[p] * K - c
        candidats = [x + poids for x in ligne[:largeur - c]]
        anciens = ligne[c:]
        # pris[m] vaut 1 si le candidat est au moins aussi bon que l'ancien :
        # a egalite parfaite on prefere prendre, exactement comme pd-eco.
        traces.append(bytes(map(inferieur_ou_egal, anciens, candidats)))
        ligne = ligne[:c] + array("q", map(max, candidats, anciens))
        if c > 0:
            traces[-1] = zeros[:c] + traces[-1]

    reste = M
    pris = sol.pris
    for i in range(n, 0, -1):
        p = n - i
        if traces[i - 1][reste]:
            pris[p] = 1
            reste -= couts[p]

    sol.operations = operations
    sol.temps_ms = chrono_ms() - t0
    sol.memoire_octets = 2 * largeur * 8 + n * largeur
    solution_recalculer(inst, sol)
    return 0
