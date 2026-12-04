"""
glouton.py - Approche 1 (fiche B1)

On trie les projets du plus rentable au moins rentable (votes par euro,
compare par produit en croix), puis on les prend dans cet ordre tant qu'ils
rentrent dans l'enveloppe. On ne revient jamais en arriere.

Complexite : O(n log n) pour le tri, O(n) pour le parcours.
OPERATIONS  : nombre de projets examines (comme dans le pseudo-code du
              sujet ; le cout du tri n'y est pas compte).

Equivalent de src/glouton.c.
"""

from .entree_sortie import solution_recalculer
from .outils import chrono_ms, trier_par_ratio


def algo_glouton(inst, sol):
    sol.remettre_a_zero()

    if inst.n == 0:
        sol.memoire_octets = 0
        sol.temps_ms = 0.0
        return

    t0 = chrono_ms()

    ordre = trier_par_ratio(inst)

    reste = inst.enveloppe_calc
    projets = inst.projets
    pris = sol.pris
    operations = 0
    for i in ordre:
        operations += 1                      # un projet examine
        c = projets[i].cout_calc
        if c <= reste:
            pris[i] = 1
            reste -= c
    sol.operations = operations

    sol.temps_ms = chrono_ms() - t0
    # tableau d'ordre + tableau temporaire du tri : meme formule qu'en C
    sol.memoire_octets = inst.n * (4 + 32)

    solution_recalculer(inst, sol)


def algo_glouton_quartiers(inst, sol):
    """BONUS : glouton sous contrainte "au moins un projet par quartier".

    Passe 1 : on reserve le projet LE MOINS CHER de chaque quartier (a cout
              egal, le plus petit identifiant). La somme de ces couts est un
              minorant du cout de toute solution valide : si elle depasse
              l'enveloppe, c'est qu'aucune solution n'existe, et le glouton
              peut le dire avec certitude.
    Passe 2 : glouton habituel sur les projets restants.

    Reste une heuristique : le total de votes n'est pas garanti optimal.
    """
    sol.remettre_a_zero()

    if inst.n == 0:
        if inst.nb_quartiers > 0:
            sol.complet = False
            sol.message = ("aucun projet : la contrainte de quartiers est "
                           "impossible a satisfaire")
        solution_recalculer(inst, sol)
        return

    t0 = chrono_ms()
    ordre = trier_par_ratio(inst)
    reste = inst.enveloppe_calc
    projets = inst.projets
    pris = sol.pris
    operations = 0

    # passe 1 : le projet le moins cher de chaque quartier
    choix_q = [-1] * (inst.nb_quartiers if inst.nb_quartiers > 0 else 1)
    for i in range(inst.n):
        operations += 1
        q = projets[i].q_idx
        if (choix_q[q] < 0
                or projets[i].cout_calc < projets[choix_q[q]].cout_calc):
            choix_q[q] = i       # projets deja tries par identifiant
    for q in range(inst.nb_quartiers):
        if choix_q[q] < 0:
            continue
        reste -= projets[choix_q[q]].cout_calc
        pris[choix_q[q]] = 1
    if reste < 0:
        sol.complet = False
        sol.message = ("impossible : financer le projet le moins cher de "
                       "chaque quartier coute deja plus que l'enveloppe")
        for i in range(inst.n):
            pris[i] = 0
        sol.operations = operations
        sol.temps_ms = chrono_ms() - t0
        solution_recalculer(inst, sol)
        return

    # passe 2 : glouton classique sur le reste
    for i in ordre:
        operations += 1
        c = projets[i].cout_calc
        if not pris[i] and c <= reste:
            pris[i] = 1
            reste -= c

    sol.operations = operations
    sol.temps_ms = chrono_ms() - t0
    sol.memoire_octets = inst.n * (4 + 32) + inst.nb_quartiers * 4
    solution_recalculer(inst, sol)
