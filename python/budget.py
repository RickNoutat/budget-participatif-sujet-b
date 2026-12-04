#!/usr/bin/env python3
"""
budget.py - interface en ligne de commande de l'implementation Python.

Usage : python3 budget.py [options] fichier

Les options, les formats de sortie et les codes de retour sont identiques
a ceux du binaire C ./budget : les deux programmes sont interchangeables et
scripts/comparer.sh verifie qu'ils rendent la meme chose.

Seule addition cote Python : --algo=pd-vectorise, la meme programmation
dynamique ecrite avec les operations globales du langage (voir
sujetb/dynamique_rapide.py). Elle n'entre pas dans --algo=tous.
"""

import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sujetb import entree_sortie as es                      # noqa: E402
from sujetb.backtracking import algo_backtracking            # noqa: E402
from sujetb.dynamique import algo_pd, algo_pd_eco            # noqa: E402
from sujetb.dynamique_rapide import algo_pd_vectorise        # noqa: E402
from sujetb.exhaustif import (algo_exhaustif,                # noqa: E402
                              algo_exhaustif_quartiers)
from sujetb.glouton import algo_glouton, algo_glouton_quartiers  # noqa: E402
from sujetb.modele import (ARRONDI_INF, ARRONDI_PROCHE,      # noqa: E402
                           ARRONDI_SUP, EntreeInvalide, SORTIE_ENTREE,
                           SORTIE_OK, SORTIE_REFUS, SORTIE_USAGE,
                           SORTIE_VERIF, Solution, VERSION_PROJET)
from sujetb.outils import memoire_pic_octets                 # noqa: E402
from sujetb.quartiers import algo_pd_quartiers               # noqa: E402

ALGOS_TOUS = ("glouton", "exhaustif", "pd", "pd-eco", "backtracking")


class Options:
    __slots__ = ("algo", "fichier", "format_csv", "entete_csv", "pas",
                 "mode_arrondi", "max_exhaustif", "memoire_max",
                 "elagage_rapide", "limite_noeuds", "quartiers", "force",
                 "details")

    def __init__(self):
        self.algo = "glouton"
        self.fichier = None
        self.format_csv = False
        self.entete_csv = False
        self.pas = 1
        self.mode_arrondi = ARRONDI_PROCHE
        self.max_exhaustif = 30
        self.memoire_max = 1024 * 1024 * 1024
        self.elagage_rapide = False
        self.limite_noeuds = 200000000
        self.quartiers = False
        self.force = False
        self.details = False


AIDE = """Sujet B - Allocation de budget participatif (version %s, Python)

Usage : budget.py [options] fichier
        budget.py [options] -            (lit l'entree standard)

Options :
  --algo=NOM            glouton (defaut), exhaustif, pd, pd-eco,
                        backtracking, pd-vectorise, ou tous
  --format=texte|csv    format de sortie (defaut texte)
  --entete-csv          ecrit la ligne d'en-tete du CSV
  --arrondi=N           arrondit les couts a un multiple de N euros et
                        calcule en unites de N (0 ou 1 = pas d'arrondi)
  --arrondi-mode=M      proche (defaut), inf ou sup
  --max-exhaustif=N     refuse la recherche exhaustive au-dela de N
                        projets (defaut 30)
  --memoire-max=Mo      plafond memoire des tableaux de la PD (defaut 1024)
  --elagage=strict|rapide   mode d'elagage du backtracking (defaut strict)
  --limite-noeuds=N     garde-fou du backtracking (defaut 200000000)
  --quartiers           BONUS : impose au moins un projet par quartier
                        (le fichier doit avoir une 4e colonne)
  --force               passe outre les refus de la recherche exhaustive
  --details             ajoute temps et memoire sur la sortie d'erreur
  --aide                affiche ce message

Sortie texte :
  VOTES <total de votes>
  COUT <total des couts>
  PROJETS <identifiants par ordre croissant>
  OPERATIONS <travail effectue>

Codes de retour : 0 ok, 1 usage, 2 entree invalide, 3 calcul refuse,
                  4 auto-verification en echec.
""" % VERSION_PROJET


def _vaut(arg, cle):
    """Renvoie la valeur de '--cle=valeur', ou None."""
    prefixe = cle + "="
    if arg.startswith(prefixe):
        return arg[len(prefixe):]
    return None


def lancer(algo, inst, sol, o):
    """Lance l'algorithme demande. Renvoie 0 si le calcul a abouti, -1 sinon."""
    sol.message = ""

    if algo == "glouton":
        if inst.contrainte_quartiers:
            algo_glouton_quartiers(inst, sol)
        else:
            algo_glouton(inst, sol)
        return 0 if sol.complet else -1
    if algo == "exhaustif":
        if inst.contrainte_quartiers:
            return algo_exhaustif_quartiers(inst, sol, o.max_exhaustif,
                                            o.force)
        return algo_exhaustif(inst, sol, o.max_exhaustif, o.force)
    if algo == "pd":
        if inst.contrainte_quartiers:
            return algo_pd_quartiers(inst, sol, o.memoire_max)
        return algo_pd(inst, sol, o.memoire_max)
    if algo == "pd-eco":
        if inst.contrainte_quartiers:
            return algo_pd_quartiers(inst, sol, o.memoire_max)
        return algo_pd_eco(inst, sol, o.memoire_max)
    if algo == "pd-vectorise":
        if inst.contrainte_quartiers:
            return algo_pd_quartiers(inst, sol, o.memoire_max)
        return algo_pd_vectorise(inst, sol, o.memoire_max)
    if algo == "backtracking":
        if inst.contrainte_quartiers:
            sol.complet = False
            sol.message = ("la contrainte de quartiers n'est pas implementee "
                           "pour le backtracking (utilisez pd ou exhaustif)")
            return -1
        algo_backtracking(inst, sol, o.elagage_rapide, o.limite_noeuds)
        return 0 if sol.complet else -1

    sol.complet = False
    sol.message = "algorithme inconnu : %s" % algo
    return -1


def executer(algo, inst, o, plusieurs):
    sol = Solution(inst.n)
    rc = lancer(algo, inst, sol, o)

    if rc != 0:
        sys.stderr.write("[%s] %s\n"
                         % (algo, sol.message or "calcul impossible"))
        if o.format_csv:
            es.solution_afficher_csv(inst, sol, algo, o.fichier, "refuse")
        return SORTIE_REFUS

    # ---- auto-verification ----
    statut = "ok"
    erreur = es.solution_verifier(inst, sol)
    if erreur:
        if inst.pas > 1 and sol.cout > inst.enveloppe:
            # consequence connue de l'arrondi, pas un bug : on le signale
            statut = "depassement"
            sys.stderr.write("[%s] ATTENTION : l'arrondi au multiple de %d "
                             "fait depasser l'enveloppe de %d euros\n"
                             % (algo, inst.pas, sol.cout - inst.enveloppe))
        else:
            sys.stderr.write("[%s] ECHEC DE L'AUTO-VERIFICATION : %s\n"
                             % (algo, erreur))
            if o.format_csv:
                es.solution_afficher_csv(inst, sol, algo, o.fichier,
                                         "invalide")
            return SORTIE_VERIF

    if o.format_csv:
        es.solution_afficher_csv(inst, sol, algo, o.fichier, statut)
    else:
        if plusieurs:
            sys.stdout.write("# %s\n" % algo)
        es.solution_afficher(inst, sol)
        if plusieurs:
            sys.stdout.write("\n")
    if o.details:
        sys.stderr.write("[%s] temps %.3f ms, memoire %.1f Ko, "
                         "pic du processus %.1f Mo\n"
                         % (algo, sol.temps_ms, sol.memoire_octets / 1024.0,
                            memoire_pic_octets() / 1048576.0))
    return SORTIE_OK


def executer_ligne_de_commande(argv):
    o = Options()

    for a in argv[1:]:
        if a in ("--aide", "-h", "--help"):
            sys.stdout.write(AIDE)
            return SORTIE_OK
        v = _vaut(a, "--algo")
        if v is not None:
            o.algo = v
            continue
        v = _vaut(a, "--format")
        if v is not None:
            if v == "csv":
                o.format_csv = True
            elif v == "texte":
                o.format_csv = False
            else:
                sys.stderr.write("format inconnu : %s\n" % v)
                return SORTIE_USAGE
            continue
        if a == "--entete-csv":
            o.entete_csv = True
            continue
        v = _vaut(a, "--arrondi-mode")
        if v is not None:
            if v == "proche":
                o.mode_arrondi = ARRONDI_PROCHE
            elif v == "inf":
                o.mode_arrondi = ARRONDI_INF
            elif v == "sup":
                o.mode_arrondi = ARRONDI_SUP
            else:
                sys.stderr.write("mode d'arrondi inconnu : %s\n" % v)
                return SORTIE_USAGE
            continue
        v = _vaut(a, "--arrondi")
        if v is not None:
            o.pas = int(v)
            if o.pas < 0:
                sys.stderr.write("--arrondi doit etre positif\n")
                return SORTIE_USAGE
            continue
        v = _vaut(a, "--max-exhaustif")
        if v is not None:
            o.max_exhaustif = int(v)
            continue
        v = _vaut(a, "--memoire-max")
        if v is not None:
            mo = float(v)
            if mo <= 0:
                sys.stderr.write("--memoire-max doit etre positif\n")
                return SORTIE_USAGE
            o.memoire_max = int(mo * 1048576.0)
            continue
        v = _vaut(a, "--elagage")
        if v is not None:
            if v == "strict":
                o.elagage_rapide = False
            elif v == "rapide":
                o.elagage_rapide = True
            else:
                sys.stderr.write("elagage inconnu : %s\n" % v)
                return SORTIE_USAGE
            continue
        v = _vaut(a, "--limite-noeuds")
        if v is not None:
            o.limite_noeuds = int(v)
            continue
        if a == "--quartiers":
            o.quartiers = True
            continue
        if a == "--force":
            o.force = True
            continue
        if a == "--details":
            o.details = True
            continue
        if a.startswith("--"):
            sys.stderr.write("option inconnue : %s (--aide pour la liste)\n"
                             % a)
            return SORTIE_USAGE
        if o.fichier is not None:
            sys.stderr.write("un seul fichier attendu\n")
            return SORTIE_USAGE
        o.fichier = a

    if o.entete_csv:
        es.csv_entete()

    if o.fichier is None:
        if o.entete_csv:
            return SORTIE_OK
        sys.stderr.write(AIDE)
        return SORTIE_USAGE

    try:
        inst = es.instance_lire(o.fichier)
    except EntreeInvalide as e:
        sys.stderr.write("ENTREE INVALIDE : %s\n" % e)
        return SORTIE_ENTREE

    if o.quartiers:
        if not inst.avec_quartiers:
            sys.stderr.write("ENTREE INVALIDE : --quartiers demande une 4e "
                             "colonne 'quartier' sur chaque ligne de "
                             "projet\n")
            return SORTIE_ENTREE
        inst.contrainte_quartiers = True

    es.instance_appliquer_arrondi(inst, o.pas, o.mode_arrondi)

    code = SORTIE_OK
    if o.algo == "tous":
        for nom in ALGOS_TOUS:
            r = executer(nom, inst, o, True)
            if r == SORTIE_VERIF:
                code = SORTIE_VERIF
    else:
        code = executer(o.algo, inst, o, False)
    return code


def main(argv):
    """Le backtracking descend jusqu'a n+1 niveaux de recursion. On eleve
    donc la limite de Python et on execute dans un fil dote d'une grande
    pile, ce qui est l'equivalent de la pile d'appels native du C."""
    sys.setrecursionlimit(1000000)
    resultat = []
    try:
        threading.stack_size(256 * 1024 * 1024)
    except (ValueError, RuntimeError):
        pass
    fil = threading.Thread(
        target=lambda: resultat.append(executer_ligne_de_commande(argv)))
    fil.start()
    fil.join()
    sys.stdout.flush()
    return resultat[0] if resultat else SORTIE_USAGE


if __name__ == "__main__":
    sys.exit(main(sys.argv))
