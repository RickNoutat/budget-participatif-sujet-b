"""
exhaustif.py - Approche 2 (fiche B2)

On enumere les 2^n combinaisons. Chaque combinaison est un masque binaire :
le bit i vaut 1 quand le projet d'indice i est finance.

Complexite : O(2^n * n) en temps, O(n) en memoire.
OPERATIONS  : nombre de combinaisons testees (2^n).

Au-dela de n_max projets (30 par defaut) le calcul est refuse : le
programme affiche a la place une estimation du temps necessaire, mesuree
sur la machine courante. L'option --force passe outre.

Equivalent de src/exhaustif.c. L'enumeration est volontairement ecrite de
la meme facon qu'en C (boucle sur les masques, boucle interne sur les bits)
pour que la comparaison des deux langages porte sur le langage et non sur
une astuce d'implementation.
"""

import math

from .entree_sortie import solution_recalculer
from .outils import chrono_ms

_LOG10_2 = math.log10(2.0)


def _masque_mieux(a, b):
    """Depart entre deux masques a votes et cout egaux : gagne celui qui
    contient le projet de plus petit indice parmi ceux ou les deux
    different (indice 0 = plus petit identifiant)."""
    d = a ^ b
    if d == 0:
        return False
    d &= -d                       # bit de poids le plus faible
    return (a & d) != 0


def _estimer_log10_secondes(inst):
    """Logarithme decimal de la duree estimee de l'enumeration complete,
    mesure a partir d'un echantillon reellement execute sur les donnees. On
    raisonne en logarithme parce que 2^5000 ne tient dans aucun flottant.

    La version C execute un echantillon fixe de 2^20 combinaisons. Python
    etant beaucoup plus lent, l'echantillon est ici adaptatif : on double
    jusqu'a depasser 20 ms de mesure, ce qui donne une estimation de meme
    qualite sans faire attendre l'utilisateur. Le resultat ne sort que sur
    la sortie d'erreur : la sortie standard reste identique a celle du C.
    """
    n = inst.n
    bits = min(n, 63)
    couts = [p.cout_calc for p in inst.projets[:bits]]
    votes = [p.votes for p in inst.projets[:bits]]
    plafond = inst.enveloppe_calc
    echantillon = 1 << 10
    while True:
        t0 = chrono_ms()
        puits = 0
        for masque in range(echantillon):
            cout = 0
            vote = 0
            for i in range(bits):
                if (masque >> i) & 1:
                    cout += couts[i]
                    vote += votes[i]
            if cout <= plafond:
                puits += vote
        dt = (chrono_ms() - t0) / 1000.0
        if dt >= 0.020 or echantillon >= (1 << 20):
            break
        echantillon <<= 1
    if dt <= 0.0:
        dt = 1e-6
    return math.log10(dt / echantillon) + n * _LOG10_2


def _formater_duree(log10_s):
    annees_log = log10_s - 7.4989          # log10(31 557 600 s)
    if log10_s < 14.0:
        s = 10.0 ** log10_s
        if s < 60.0:
            return "%.1f s" % s
        if s < 3600.0:
            return "%.1f min" % (s / 60.0)
        if s < 86400.0:
            return "%.1f h" % (s / 3600.0)
        if s < 31557600.0:
            return "%.1f jours" % (s / 86400.0)
        return "%.3g ans" % (s / 31557600.0)
    return "10^%.0f ans" % annees_log


def _formater_combinaisons(n):
    if n < 63:
        return "%d combinaisons" % (1 << n)
    return "2^%d combinaisons" % n


def algo_exhaustif(inst, sol, n_max=30, force=False):
    """Renvoie 0 si le calcul a abouti, -1 si le calcul est refuse."""
    sol.remettre_a_zero()
    n = inst.n

    if n >= 64 or (n > n_max and not force):
        duree = _formater_duree(_estimer_log10_secondes(inst))
        sol.complet = False
        sol.message = ("refus : %d projets = %s, environ %s de calcul "
                       "(limite --max-exhaustif=%d, --force pour passer "
                       "outre)" % (n, _formater_combinaisons(n), duree,
                                   n_max))
        return -1

    t0 = chrono_ms()
    couts = [p.cout_calc for p in inst.projets]
    votes = [p.votes for p in inst.projets]
    plafond = inst.enveloppe_calc
    total = 1 << n

    meilleurs_votes = -1
    meilleur_cout = 0
    meilleur_masque = 0
    operations = 0

    for masque in range(total):
        cout = 0
        vote = 0
        operations += 1                       # une combinaison testee
        for i in range(n):
            if (masque >> i) & 1:
                cout += couts[i]
                vote += votes[i]
        if cout > plafond:
            continue
        if (vote > meilleurs_votes
                or (vote == meilleurs_votes
                    and (cout < meilleur_cout
                         or (cout == meilleur_cout
                             and _masque_mieux(masque, meilleur_masque))))):
            meilleurs_votes = vote
            meilleur_cout = cout
            meilleur_masque = masque

    for i in range(n):
        sol.pris[i] = (meilleur_masque >> i) & 1

    sol.operations = operations
    sol.temps_ms = chrono_ms() - t0
    sol.memoire_octets = n if n > 0 else 1    # le masque suffit
    solution_recalculer(inst, sol)
    return 0


def algo_exhaustif_quartiers(inst, sol, n_max=30, force=False):
    """BONUS : recherche exhaustive avec la contrainte "au moins un projet
    par quartier". On rejette les combinaisons qui laissent un quartier
    sans projet."""
    sol.remettre_a_zero()
    n = inst.n

    if inst.nb_quartiers > 63:
        sol.complet = False
        sol.message = "trop de quartiers pour la recherche exhaustive"
        return -1
    if n >= 64 or (n > n_max and not force):
        duree = _formater_duree(_estimer_log10_secondes(inst))
        sol.complet = False
        sol.message = ("refus : %d projets = %s, environ %s de calcul"
                       % (n, _formater_combinaisons(n), duree))
        return -1

    cible = (1 << inst.nb_quartiers) - 1
    t0 = chrono_ms()
    couts = [p.cout_calc for p in inst.projets]
    votes = [p.votes for p in inst.projets]
    bits_q = [1 << p.q_idx for p in inst.projets]
    plafond = inst.enveloppe_calc
    total = 1 << n

    meilleurs_votes = -1
    meilleur_cout = 0
    meilleur_masque = 0
    trouve = False
    operations = 0

    for masque in range(total):
        cout = 0
        vote = 0
        couvert = 0
        operations += 1
        for i in range(n):
            if (masque >> i) & 1:
                cout += couts[i]
                vote += votes[i]
                couvert |= bits_q[i]
        if cout > plafond:
            continue
        if couvert != cible:
            continue
        if (not trouve
                or vote > meilleurs_votes
                or (vote == meilleurs_votes
                    and (cout < meilleur_cout
                         or (cout == meilleur_cout
                             and _masque_mieux(masque, meilleur_masque))))):
            meilleurs_votes = vote
            meilleur_cout = cout
            meilleur_masque = masque
            trouve = True

    sol.operations = operations
    sol.temps_ms = chrono_ms() - t0
    sol.memoire_octets = n if n > 0 else 1

    if not trouve:
        sol.complet = False
        sol.message = ("aucune combinaison ne finance au moins un projet "
                       "par quartier sans depasser l'enveloppe")
        solution_recalculer(inst, sol)
        return -1
    for i in range(n):
        sol.pris[i] = (meilleur_masque >> i) & 1
    solution_recalculer(inst, sol)
    return 0
