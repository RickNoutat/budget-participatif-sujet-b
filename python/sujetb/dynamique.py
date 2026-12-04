"""
dynamique.py - Approche 3 (fiche B3), approfondissement

meilleur[i][m] = meilleur total de votes atteignable avec les i premiers
projets et une enveloppe de m. Deux choix pour le projet i :
    - on ne le prend pas  : meilleur[i-1][m]
    - on le prend s'il rentre : meilleur[i-1][m - cout] + votes

Deux details par rapport a la fiche :

1. On remplit le tableau en traitant les projets du PLUS GRAND au plus
   petit identifiant. La remontee parcourt donc les projets du plus petit
   au plus grand identifiant, ce qui permet d'appliquer directement la
   regle de departage n.3 : a votes et cout egaux, on prefere la
   combinaison qui contient le plus petit identifiant.

2. On stocke en parallele le cout minimal cout[i][m] qui atteint
   meilleur[i][m], pour appliquer la regle n.2 (a votes egaux, le moins
   cher gagne).

Complexite : O(n * M) en temps comme en memoire, avec M l'enveloppe.
C'est pseudo-polynomial : le cout depend de la VALEUR de l'enveloppe, pas
seulement du nombre de projets.

OPERATIONS : nombre de cases calculees par la recurrence, soit n*(M+1).

Equivalent de src/dynamique.c. Les tableaux sont des array('q'), soit
8 octets par case comme les `long long` du C : les chiffres de memoire des
deux implementations sont donc directement comparables.

Les boucles sont ecrites comme en C (parcours explicite des cases). C'est
ce qui rend la comparaison des deux langages honnete : meme algorithme,
meme structure de code. Le module dynamique_rapide.py donne la meme
recurrence ecrite avec les operations globales de Python, pour mesurer ce
que coute le style et non seulement le langage.
"""

from array import array

from .entree_sortie import solution_recalculer
from .outils import chrono_ms


def algo_pd(inst, sol, memoire_max):
    """Version "fiche" : tableau complet, lisible, remontee explicite.
    Renvoie 0 si le calcul a abouti, -1 s'il est refuse."""
    sol.remettre_a_zero()
    n = inst.n
    M = inst.enveloppe_calc

    besoin = (n + 1) * (M + 1) * 16
    if besoin > memoire_max:
        sol.complet = False
        sol.message = ("refus : le tableau fait %d x %d cases, soit %.1f Mo "
                       "(limite %.1f Mo ; essayez l'algorithme pd-eco "
                       "ou l'option --arrondi=1000)"
                       % (n + 1, M + 1, besoin / 1048576.0,
                          memoire_max / 1048576.0))
        return -1

    largeur = M + 1
    try:
        V = array("q", bytes(8 * (n + 1) * largeur))
        C = array("q", bytes(8 * (n + 1) * largeur))
    except MemoryError:
        sol.complet = False
        sol.message = ("memoire insuffisante pour le tableau (%.1f Mo)"
                       % (besoin / 1048576.0))
        return -1

    t0 = chrono_ms()
    projets = inst.projets
    operations = 0

    # ligne 0 : aucun projet traite (les tableaux sont deja a zero)
    for i in range(1, n + 1):
        p = n - i                            # identifiants decroissants
        c = projets[p].cout_calc
        v = projets[p].votes
        base_p = (i - 1) * largeur
        base_i = i * largeur

        for m in range(largeur):
            vs = V[base_p + m]
            cs = C[base_p + m]
            if c <= m:
                vt = V[base_p + m - c] + v
                ct = C[base_p + m - c] + c
                if vt > vs or (vt == vs and ct < cs):
                    vs = vt
                    cs = ct
            V[base_i + m] = vs
            C[base_i + m] = cs
        operations += largeur

    # remontee : du plus petit au plus grand identifiant
    reste = M
    pris = sol.pris
    for i in range(n, 0, -1):
        p = n - i
        c = projets[p].cout_calc
        v = projets[p].votes
        base_p = (i - 1) * largeur
        base_i = i * largeur
        if (c <= reste
                and V[base_p + reste - c] + v == V[base_i + reste]
                and C[base_p + reste - c] + c == C[base_i + reste]):
            pris[p] = 1
            reste -= c

    sol.operations = operations
    sol.temps_ms = chrono_ms() - t0
    sol.memoire_octets = (n + 1) * largeur * 2 * 8
    solution_recalculer(inst, sol)
    return 0


def algo_pd_eco(inst, sol, memoire_max):
    """BONUS memoire : on ne garde que deux lignes de valeurs, plus un bit
    par case pour savoir si le projet a ete pris. La memoire passe de
    16*n*M octets a 32*M + n*M/8 octets, soit environ 128 fois moins quand
    n est grand, tout en retrouvant la liste des projets. Le resultat est
    rigoureusement identique a celui de algo_pd."""
    sol.remettre_a_zero()
    n = inst.n
    M = inst.enveloppe_calc
    largeur = M + 1

    besoin = 4 * (M + 1) * 8 + (n * (M + 1)) / 8.0
    if besoin > memoire_max:
        sol.complet = False
        sol.message = ("refus : il faudrait %.1f Mo (limite %.1f Mo ; "
                       "essayez --arrondi=1000)"
                       % (besoin / 1048576.0, memoire_max / 1048576.0))
        return -1

    nb_bits = n * largeur
    taille_bits = (nb_bits + 7) // 8
    try:
        Vp = array("q", bytes(8 * largeur))
        Cp = array("q", bytes(8 * largeur))
        Vi = array("q", bytes(8 * largeur))
        Ci = array("q", bytes(8 * largeur))
        bits = bytearray(taille_bits if taille_bits > 0 else 1)
    except MemoryError:
        sol.complet = False
        sol.message = ("memoire insuffisante (%.1f Mo demandes)"
                       % (besoin / 1048576.0))
        return -1

    t0 = chrono_ms()
    projets = inst.projets
    operations = 0

    for i in range(1, n + 1):
        p = n - i
        c = projets[p].cout_calc
        v = projets[p].votes
        base = (i - 1) * largeur

        for m in range(largeur):
            vs = Vp[m]
            cs = Cp[m]
            if c <= m:
                vt = Vp[m - c] + v
                ct = Cp[m - c] + c
                # a egalite parfaite on prefere prendre : regle n.3
                if vt > vs or (vt == vs and ct <= cs):
                    vs = vt
                    cs = ct
                    pos = base + m
                    bits[pos >> 3] |= 1 << (pos & 7)
            Vi[m] = vs
            Ci[m] = cs
        operations += largeur
        Vp, Vi = Vi, Vp
        Cp, Ci = Ci, Cp

    reste = M
    pris = sol.pris
    for i in range(n, 0, -1):
        pos = (i - 1) * largeur + reste
        p = n - i
        if bits[pos >> 3] & (1 << (pos & 7)):
            pris[p] = 1
            reste -= projets[p].cout_calc

    sol.operations = operations
    sol.temps_ms = chrono_ms() - t0
    sol.memoire_octets = 4 * largeur * 8 + taille_bits
    solution_recalculer(inst, sol)
    return 0
