"""
quartiers.py - BONUS : contrainte "chaque quartier obtient au moins un
projet", resolue exactement par programmation dynamique.

Principe
--------
On traite les quartiers l'un apres l'autre. Pendant le traitement du
quartier q on manipule deux couches, indexees par le montant m :
    P[m] : tous les quartiers precedents sont servis, aucun projet du
           quartier q n'est encore pris ;
    A[m] : tous les quartiers precedents sont servis ET au moins un projet
           du quartier q est pris.
Pour un projet p du quartier q :
    A'[m] = max( A[m],                 ... on ne prend pas p
                 A[m - cout] + votes,  ... p s'ajoute au quartier deja servi
                 P[m - cout] + votes ) ... p est le premier du quartier
A la fin du quartier, A devient le P du quartier suivant.

Complexite : O(n * M), exactement comme le sac a dos sans contrainte.
On memorise 2 bits par case (quel choix a gagne) pour retrouver la liste
des projets.

Note sur la regle de departage : l'ordre de traitement est
(quartier croissant, puis identifiant croissant), pas l'ordre global des
identifiants. A votes ET cout egaux, la combinaison rendue peut donc
differer de celle de la recherche exhaustive ; VOTES et COUT, eux, sont
toujours identiques.

Equivalent de src/quartiers.c.
"""

from array import array

from .entree_sortie import solution_recalculer
from .outils import chrono_ms

INACCESSIBLE = -1


def _code_ecrire(codes, pos, val):
    o = pos >> 2
    d = (pos & 3) * 2
    codes[o] = (codes[o] & ~(3 << d) & 0xFF) | ((val & 3) << d)


def _code_lire(codes, pos):
    return (codes[pos >> 2] >> ((pos & 3) * 2)) & 3


def algo_pd_quartiers(inst, sol, memoire_max):
    sol.remettre_a_zero()
    n = inst.n
    M = inst.enveloppe_calc

    if inst.nb_quartiers == 0:                 # rien a couvrir
        solution_recalculer(inst, sol)
        return 0

    largeur = M + 1
    besoin = 4 * (M + 1) * 8 + (n * (M + 1)) / 4.0
    if besoin > memoire_max:
        sol.complet = False
        sol.message = ("refus : il faudrait %.1f Mo (limite %.1f Mo ; "
                       "essayez --arrondi=1000)"
                       % (besoin / 1048576.0, memoire_max / 1048576.0))
        return -1

    taille_codes = (n * largeur + 3) // 4
    try:
        VP = array("q", bytes(8 * largeur))
        CP = array("q", bytes(8 * largeur))
        VA = array("q", bytes(8 * largeur))
        CA = array("q", bytes(8 * largeur))
        codes = bytearray(taille_codes if taille_codes > 0 else 1)
    except MemoryError:
        sol.complet = False
        sol.message = "memoire insuffisante"
        return -1

    projets = inst.projets
    # cles trie par (quartier, identifiant) : les projets d'un meme quartier
    # occupent une plage continue, et l'etape de la programmation dynamique
    # porte le meme numero que la position dans cles.
    cles = sorted(range(n), key=lambda k: (projets[k].q_idx, projets[k].id))

    t0 = chrono_ms()
    operations = 0

    etape = 0
    for q in range(inst.nb_quartiers):
        for m in range(largeur):
            VA[m] = INACCESSIBLE
            CA[m] = 0

        while etape < n and projets[cles[etape]].q_idx == q:
            p = cles[etape]
            c = projets[p].cout_calc
            v = projets[p].votes
            base = etape * largeur

            # m decroissant : chaque projet n'est utilise qu'une fois
            for m in range(largeur - 1, -1, -1):
                mv = VA[m]
                mc = CA[m]
                choix = 0
                if c <= m:
                    mp = m - c
                    if VA[mp] != INACCESSIBLE:
                        vt = VA[mp] + v
                        ct = CA[mp] + c
                        if (mv == INACCESSIBLE or vt > mv
                                or (vt == mv and ct <= mc)):
                            mv = vt
                            mc = ct
                            choix = 1
                    if VP[mp] != INACCESSIBLE:
                        vt = VP[mp] + v
                        ct = CP[mp] + c
                        if (mv == INACCESSIBLE or vt > mv
                                or (vt == mv and ct <= mc)):
                            mv = vt
                            mc = ct
                            choix = 2
                VA[m] = mv
                CA[m] = mc
                _code_ecrire(codes, base + m, choix)
            operations += largeur
            etape += 1
        VP[:] = VA
        CP[:] = CA

    sol.operations = operations
    sol.temps_ms = chrono_ms() - t0
    sol.memoire_octets = 4 * largeur * 8 + taille_codes

    if VP[M] == INACCESSIBLE:
        sol.complet = False
        sol.message = ("aucune selection ne finance au moins un projet par "
                       "quartier sans depasser l'enveloppe")
        solution_recalculer(inst, sol)
        return -1

    # Remontee : quartiers du dernier au premier. Dans un quartier on
    # parcourt ses etapes a l'envers jusqu'au code 2, qui signale le premier
    # projet pris du quartier et fait basculer sur le quartier precedent.
    reste = M
    pris = sol.pris
    k2 = n - 1
    for q in range(inst.nb_quartiers - 1, -1, -1):
        saute = False
        while k2 >= 0 and projets[cles[k2]].q_idx == q:
            p = cles[k2]
            choix = _code_lire(codes, k2 * largeur + reste)
            k2 -= 1
            if choix == 0:
                continue
            pris[p] = 1
            reste -= projets[p].cout_calc
            if choix == 2:
                saute = True
                break
        if not saute:
            sol.complet = False
            sol.message = ("erreur interne : remontee incoherente "
                           "(quartier %d)" % q)
            break
        # on saute les etapes restantes du quartier q
        while k2 >= 0 and projets[cles[k2]].q_idx == q:
            k2 -= 1

    solution_recalculer(inst, sol)
    return 0
