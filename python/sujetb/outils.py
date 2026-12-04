"""
outils.py : chronometre, affichage du temps, arret sur erreur, mesure
memoire, tri par rapport votes/cout.

Equivalent de c/outils.c, plus les trois utilitaires que le kit fournit en C
dans c/commun.c (chrono_ms, afficher_temps, erreur) et qu'il faut reecrire
ici pour que les deux langages se comportent exactement pareil.
"""

import functools
import resource
import sys
import time


def chrono_ms():
    """Horloge monotone, en millisecondes (equivalent de clock_gettime)."""
    return time.perf_counter() * 1000.0


def afficher_temps(cle, duree_ms):
    """Ecrit une duree sur la sortie d'erreur, au format attendu par
    scripts/mesurer.py. Equivalent de afficher_temps() dans commun.c."""
    sys.stderr.write("%s %.3f\n" % (cle, duree_ms))


class Arret(Exception):
    """Levee par erreur(). budget.py la rattrape et sort avec le code 1.

    En C, erreur() appelle exit(1) directement. Ici le calcul tourne dans un
    fil d'execution (voir budget.py), et sys.exit() n'y arreterait que le fil
    sans fixer le code de retour du processus : on remonte donc par une
    exception, qui donne le meme resultat observable."""


def erreur(format_, *arguments):
    """Affiche "ERREUR <message>" sur la sortie d'erreur et arrete le
    programme avec le code 1. Equivalent de erreur() dans commun.c."""
    message = format_ % arguments if arguments else format_
    sys.stdout.flush()
    sys.stderr.write("ERREUR %s\n" % message)
    sys.stderr.flush()
    raise Arret(message)


def memoire_pic_octets():
    """Pic de memoire resident du processus, en octets.

    macOS compte en octets, Linux en kilo-octets : meme distinction que
    dans la version C.
    """
    pic = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        return int(pic)
    return int(pic) * 1024


# ---------------------------------------------------------------------------
#  Tri du glouton.
#
#  Le projet a passe avant le projet b si  a.votes * b.cout > b.votes * a.cout
#  (produit en croix : aucune division, aucun flottant).
#  A rapport egal, le plus petit identifiant passe en premier.
#
#  Les produits valent au plus 5 000 * 500 000 = 2,5e9 : ils depassent un
#  entier 32 bits, d'ou l'usage de long long impose par le sujet cote C.
#
#  Les projets de cout nul sont classes a part, sinon le produit en croix
#  vaut 0 des deux cotes et la comparaison n'est plus transitive : l'ordre
#  obtenu dependrait alors de l'algorithme de tri, donc du langage.
#      classe 0 : cout nul et des votes  -> rapport infini, en premier
#      classe 1 : cout non nul           -> produit en croix
#      classe 2 : cout nul et zero vote  -> projet sans effet, en dernier
#  Avec ces trois classes, la comparaison est un ordre TOTAL (les
#  identifiants sont uniques) : le tri de Python et le qsort du C donnent
#  forcement le meme resultat.
# ---------------------------------------------------------------------------

def _classe(cout, votes):
    if cout == 0:
        return 0 if votes > 0 else 2
    return 1


def _comparer_ratio(a, b):
    ca = _classe(a.cout_calc, a.votes)
    cb = _classe(b.cout_calc, b.votes)
    if ca != cb:
        return -1 if ca < cb else 1
    if ca == 1:
        ga = a.votes * b.cout_calc
        gb = b.votes * a.cout_calc
        if ga > gb:
            return -1          # a est plus rentable
        if ga < gb:
            return 1
    if a.id < b.id:
        return -1              # egalite : plus petit identifiant
    if a.id > b.id:
        return 1
    return 0


def trier_par_ratio(inst):
    """Renvoie la liste des indices des projets, du plus rentable au moins
    rentable (equivalent de trier_par_ratio en C, qui remplit ordre[])."""
    if inst.n <= 0:
        return []
    indices = list(range(inst.n))
    projets = inst.projets
    indices.sort(key=functools.cmp_to_key(
        lambda i, j: _comparer_ratio(projets[i], projets[j])))
    return indices


def cout_total_reel(inst, pris):
    return sum(p.cout for p, f in zip(inst.projets, pris) if f)


def votes_total(inst, pris):
    return sum(p.votes for p, f in zip(inst.projets, pris) if f)
