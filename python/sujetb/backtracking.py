"""
backtracking.py - Approche 4 (defi facultatif)

Exploration en profondeur de l'arbre des decisions (prendre / ne pas
prendre), avec elagage.

Comment savoir qu'une branche est perdue ?
------------------------------------------
On calcule une BORNE SUPERIEURE des votes encore atteignables dans la
branche : on relache la contrainte "entier ou rien" et on autorise des
fractions de projet. Les projets restants etant tries du meilleur au moins
bon rapport votes/cout, le meilleur remplissage fractionnaire consiste a
prendre les projets entiers tant qu'ils rentrent, puis une fraction du
premier qui ne rentre plus. Aucune solution entiere de la branche ne peut
faire mieux que cette borne.

Si borne < meilleur deja connu, la branche est perdue : on l'abandonne.

Deux modes d'elagage :
  - strict (defaut) : on coupe seulement si borne < meilleur. Les branches
    qui egalent le record sont explorees, ce qui garantit que la regle de
    departage est respectee a l'identique par tous les algorithmes ;
  - rapide : on coupe aussi quand borne == meilleur. C'est nettement plus
    rapide, le total de votes reste optimal, mais la liste de projets
    rendue peut etre une autre combinaison de meme valeur.

OPERATIONS : nombre de noeuds explores.

Equivalent de src/backtracking.c. L'ordre d'exploration est le meme
(on essaie d'abord de prendre le projet, puis de ne pas le prendre), donc
le nombre de noeuds est identique a celui de la version C.
"""

from .entree_sortie import solution_recalculer
from .glouton import algo_glouton
from .modele import Solution
from .outils import chrono_ms, trier_par_ratio


class _Ctx:
    __slots__ = ("n", "couts", "votes", "ordre", "plafond", "pris",
                 "meilleur_pris", "meilleur_votes", "meilleur_cout",
                 "trouve", "noeuds", "limite", "rapide", "stop")


def _courante_meilleure(ctx, votes, cout):
    """Regle de departage, appliquee sur les couts utilises par le calcul."""
    if not ctx.trouve:
        return True
    if votes != ctx.meilleur_votes:
        return votes > ctx.meilleur_votes
    if cout != ctx.meilleur_cout:
        return cout < ctx.meilleur_cout
    pris = ctx.pris
    meilleur = ctx.meilleur_pris
    for i in range(ctx.n):
        if pris[i] != meilleur[i]:
            return pris[i] != 0
    return False


def _borne_superieure(ctx, k, reste, votes):
    """Borne superieure : remplissage fractionnaire des projets restants."""
    couts = ctx.couts
    vot = ctx.votes
    ordre = ctx.ordre
    for j in range(k, ctx.n):
        p = ordre[j]
        c = couts[p]
        v = vot[p]
        if c <= reste:
            reste -= c
            votes += v
        else:
            if c > 0:
                votes += (reste * v) // c      # fraction du projet
            return votes
    return votes


def _explorer(ctx, k, cout, votes):
    if ctx.stop:
        return
    ctx.noeuds += 1
    if ctx.noeuds >= ctx.limite:
        ctx.stop = True
        return

    # toute selection en cours est deja une solution valide
    if _courante_meilleure(ctx, votes, cout):
        ctx.meilleur_pris[:] = ctx.pris
        ctx.meilleur_votes = votes
        ctx.meilleur_cout = cout
        ctx.trouve = True
    if k >= ctx.n:
        return

    reste = ctx.plafond - cout
    borne = _borne_superieure(ctx, k, reste, votes)
    if ctx.rapide:
        if borne <= ctx.meilleur_votes:
            return                              # branche perdue
    else:
        if borne < ctx.meilleur_votes:
            return

    p = ctx.ordre[k]
    c = ctx.couts[p]
    if c <= reste:                              # on le prend
        ctx.pris[p] = 1
        _explorer(ctx, k + 1, cout + c, votes + ctx.votes[p])
        ctx.pris[p] = 0
    _explorer(ctx, k + 1, cout, votes)          # on ne le prend pas


def algo_backtracking(inst, sol, elagage_rapide=False,
                      limite_noeuds=200000000):
    sol.remettre_a_zero()
    if inst.n == 0:
        solution_recalculer(inst, sol)
        return

    ctx = _Ctx()
    ctx.n = inst.n
    ctx.couts = [p.cout_calc for p in inst.projets]
    ctx.votes = [p.votes for p in inst.projets]
    ctx.plafond = inst.enveloppe_calc
    ctx.pris = bytearray(inst.n)
    ctx.meilleur_pris = bytearray(inst.n)
    ctx.meilleur_votes = 0
    ctx.meilleur_cout = 0
    ctx.trouve = False
    ctx.noeuds = 0
    ctx.limite = limite_noeuds
    ctx.rapide = bool(elagage_rapide)
    ctx.stop = False

    t0 = chrono_ms()
    ctx.ordre = trier_par_ratio(inst)

    # on part de la solution du glouton : un bon record des le depart rend
    # l'elagage beaucoup plus efficace
    depart = Solution(inst.n)
    algo_glouton(inst, depart)
    cc = 0
    for i in range(inst.n):
        if depart.pris[i]:
            cc += ctx.couts[i]
    ctx.meilleur_pris[:] = depart.pris
    ctx.meilleur_votes = depart.votes
    ctx.meilleur_cout = cc
    ctx.trouve = True

    _explorer(ctx, 0, 0, 0)

    sol.pris[:] = ctx.meilleur_pris
    sol.operations = ctx.noeuds
    sol.temps_ms = chrono_ms() - t0
    sol.memoire_octets = inst.n * (4 + 2 + 32)
    if ctx.stop:
        sol.complet = False
        sol.message = ("limite de %d noeuds atteinte : resultat non garanti "
                       "optimal (--limite-noeuds pour l'augmenter)"
                       % ctx.limite)
    solution_recalculer(inst, sol)
