"""
mitm.py - COMPLEMENT : recherche par rencontre au milieu
          (meet-in-the-middle, Horowitz & Sahni, 1974)

Cet algorithme ne figure ni dans les fiches B1-B3, ni dans le defi, ni dans
les bonus du sujet B. Il est EXACT : il rend exactement la meme reponse que
la recherche exhaustive, regle de departage comprise.

Portage fidele de c/mitm.c : meme algorithme, meme ordre d'enumeration,
meme compteur OPERATIONS. Voir l'en-tete de c/mitm.c pour le raisonnement
complet, en particulier la preuve que le renversement des bits rend la
regle de departage n.3 decomposable sur les deux moities.

Rappel du principe
------------------
On coupe les projets en deux moities. La seconde est enumeree et stockee
(2^(n/2) sous-ensembles), triee par cout, puis reduite a ses records. La
premiere est parcourue en flux, et chaque sous-ensemble y cherche par
dichotomie son meilleur complement.

Complexite : O(2^(n/2) * n) en temps, O(2^(n/2)) en memoire.

OPERATIONS : nombre de sous-ensembles enumeres dans les deux moities, plus
             le nombre d'etapes de recherche dichotomique. Le cout du tri
             n'est pas compte, par coherence avec le glouton.

Source : Ellis Horowitz et Sartaj Sahni, "Computing Partitions with
Applications to the Knapsack Problem", Journal of the ACM, volume 21,
numero 2, avril 1974, pages 277-292.
"""

from .entree_sortie import solution_recalculer
from .outils import chrono_ms

# Un sous-ensemble stocke occupe trois entiers 64 bits : cout, votes et
# masque renverse. On compte 24 octets comme en C, pour que les deux
# langages refusent exactement les memes instances.
OCTETS_PAR_BOUT = 24


def renverser(m, largeur):
    """Renverse les 'largeur' bits de poids faible de m."""
    r = 0
    for i in range(largeur):
        if (m >> i) & 1:
            r |= 1 << (largeur - 1 - i)
    return r


def indice_bit_bas(v):
    """Indice du bit de poids le plus faible d'une valeur non nulle."""
    j = 0
    while ((v >> j) & 1) == 0:
        j += 1
    return j


def algo_mitm(inst, sol, memoire_max):
    sol.remettre_a_zero()
    n = inst.n

    # La moitie A est parcourue en flux, la moitie B est stockee : on range
    # donc la PLUS PETITE moitie en memoire.
    h = (n + 1) // 2          # moitie A : indices 0 .. h-1
    hb = n - h                # moitie B : indices h .. n-1

    if n > 63:
        sol.complet = False
        sol.message = ("refus : au-dela de 63 projets le masque ne tient plus "
                       "dans un entier 64 bits (essayez backtracking ou "
                       "pd-eco)")
        return -1

    taille_a = 1 << h
    taille_b = 1 << hb
    besoin = taille_b * OCTETS_PAR_BOUT
    if besoin > memoire_max:
        sol.complet = False
        sol.message = ("refus : la moitie stockee compte 2^%d = %d "
                       "sous-ensembles, soit %.1f Mo (limite %.1f Mo ; "
                       "essayez backtracking ou pd-eco)"
                       % (hb, taille_b, besoin / 1048576.0,
                          memoire_max / 1048576.0))
        return -1

    couts = [p.cout_calc for p in inst.projets]
    votes = [p.votes for p in inst.projets]
    enveloppe = inst.enveloppe_calc

    t0 = chrono_ms()
    operations = 0

    # ---- 1. enumerer la moitie B -------------------------------------
    # Le cout et les votes du masque m se deduisent de ceux de m prive de
    # son bit le plus bas, deja calcule : une addition par sous-ensemble.
    bouts = [None] * taille_b
    bouts[0] = (0, 0, 0)
    operations += 1
    for m in range(1, taille_b):
        bas = m & (-m)
        j = indice_bit_bas(bas)
        c, v, k = bouts[m ^ bas]
        bouts[m] = (c + couts[h + j], v + votes[h + j],
                    k | (1 << (hb - 1 - j)))
        operations += 1

    # ---- 2. trier, puis ne garder que les records --------------------
    # Le tri suit un ordre TOTAL : cout croissant, puis la regle de
    # departage elle-meme (votes decroissants, puis masque renverse
    # decroissant). Sans cela, deux sous-ensembles de meme cout pourraient
    # sortir dans un ordre different en C et en Python, le nombre de records
    # changerait, et avec lui le nombre d'etapes de dichotomie : les deux
    # langages n'afficheraient plus le meme OPERATIONS.
    bouts.sort(key=lambda b: (b[0], -b[1], -b[2]))

    records = []
    for c, v, k in bouts:
        if not records or _mieux(v, c, k, records[-1][1], records[-1][0],
                                 records[-1][2]):
            records.append((c, v, k))

    # ---- 3. parcourir la moitie A et marier --------------------------
    # Enumeration en code de Gray : deux masques consecutifs ne different
    # que d'un bit, donc le cout et les votes se mettent a jour en une
    # addition. L'ordre n'importe pas : la comparaison finale est un ordre
    # total.
    masque_a = 0
    rev_a = 0
    cout_a = 0
    votes_a = 0
    meilleur_masque = 0
    meilleure_cle = 0
    meilleurs_votes = -1
    meilleur_cout = 0
    nb_records = len(records)

    for i_a in range(taille_a):
        operations += 1                     # un sous-ensemble de A

        if i_a > 0:
            j = indice_bit_bas(i_a)         # le bit qui bascule
            masque_a ^= 1 << j
            if (masque_a >> j) & 1:
                cout_a += couts[j]
                votes_a += votes[j]
                rev_a |= 1 << (h - 1 - j)
            else:
                cout_a -= couts[j]
                votes_a -= votes[j]
                rev_a &= ~(1 << (h - 1 - j))

        if cout_a > enveloppe:
            continue

        # Dernier record dont le cout tient dans ce qui reste. Le record 0
        # est le sous-ensemble vide, de cout nul : on trouve toujours au
        # moins lui.
        reste = enveloppe - cout_a
        bas, haut, trouve = 0, nb_records - 1, 0
        while bas <= haut:
            milieu = bas + (haut - bas) // 2
            operations += 1                 # une etape de dichotomie
            if records[milieu][0] <= reste:
                trouve = milieu
                bas = milieu + 1
            else:
                if milieu == 0:
                    break
                haut = milieu - 1

        c_b, v_b, k_b = records[trouve]
        v_total = votes_a + v_b
        c_total = cout_a + c_b
        cle = (rev_a << hb) | k_b

        if meilleurs_votes < 0 or _mieux(v_total, c_total, cle,
                                         meilleurs_votes, meilleur_cout,
                                         meilleure_cle):
            meilleurs_votes = v_total
            meilleur_cout = c_total
            meilleure_cle = cle
            meilleur_masque = masque_a | (renverser(k_b, hb) << h)

    pris = sol.pris
    for i in range(n):
        pris[i] = (meilleur_masque >> i) & 1

    sol.operations = operations
    sol.temps_ms = chrono_ms() - t0
    sol.memoire_octets = besoin
    solution_recalculer(inst, sol)
    return 0


def _mieux(v1, c1, k1, v2, c2, k2):
    """La regle de departage complete sur un triplet (votes, cout, cle).
    Renvoie True si le premier triplet est strictement meilleur."""
    if v1 != v2:
        return v1 > v2
    if c1 != c2:
        return c1 < c2
    return k1 > k2
