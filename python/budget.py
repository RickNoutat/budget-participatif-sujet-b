#!/usr/bin/env python3
"""
budget.py - interface en ligne de commande de l'implementation Python.

Utilisation : python3 python/budget.py <algorithme> <fichier> [options]

L'interface, les formats de sortie et les codes de retour sont ceux imposes
par la partie commune du sujet, et sont strictement identiques a ceux du
binaire C c/budget : les deux programmes sont interchangeables, et
scripts/comparer.py verifie qu'ils rendent la meme chose.

Seule addition cote Python : l'algorithme pd-vectorise, la meme programmation
dynamique ecrite avec les operations globales du langage (voir
sujetb/dynamique_rapide.py). Il n'entre pas dans "tous".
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
from sujetb.mitm import algo_mitm                           # noqa: E402
from sujetb.modele import (ARRONDI_INF, ARRONDI_PROCHE,      # noqa: E402
                           ARRONDI_SUP, EntreeInvalide, Solution,
                           VERSION_PROJET)
from sujetb.outils import (Arret, afficher_temps, erreur,     # noqa: E402
                           memoire_pic_octets)
from sujetb.quartiers import algo_pd_quartiers               # noqa: E402

# Les algorithmes acceptes, et la cle de temps associee quand on enchaine
# "tous" (le motif de scripts/mesurer.py n'accepte ni tiret ni accent).
ALGOS = ("glouton", "exhaustif", "pd", "pd-eco", "backtracking", "mitm")
CLES_TEMPS = ("TEMPS_GLOUTON_MS", "TEMPS_EXHAUSTIF_MS", "TEMPS_PD_MS",
              "TEMPS_PD_ECO_MS", "TEMPS_BACKTRACKING_MS", "TEMPS_MITM_MS")
ALGOS_ACCEPTES = ALGOS + ("pd-vectorise", "tous")


class Options:
    __slots__ = ("algo", "fichier", "format_csv", "entete_csv", "pas",
                 "mode_arrondi", "max_exhaustif", "memoire_max",
                 "elagage_rapide", "limite_noeuds", "quartiers", "force",
                 "details")

    def __init__(self):
        self.algo = None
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

Utilisation : budget.py <algorithme> <fichier> [options]
              budget.py <algorithme> -  [options]   (lit l'entree standard)

Algorithmes : glouton, exhaustif, pd, pd-eco, backtracking, mitm, tous

  mitm est le COMPLEMENT : rencontre au milieu (Horowitz-Sahni 1974).
  Exact, hors sujet : il coupe les projets en deux moities.
              pd-vectorise (specifique a Python, hors de "tous")

Options :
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
  --details             ajoute memoire et detail sur la sortie d'erreur
  --aide                affiche ce message

Sortie standard :
  VOTES <total de votes>
  COUT <total des couts>
  PROJETS <identifiants par ordre croissant>
  OPERATIONS <travail effectue>

Sortie d'erreur :
  TEMPS_MS <duree du calcul>      (une cle par algorithme avec "tous")

Codes de retour : 0 si tout va bien, 1 en cas d'erreur.
""" % VERSION_PROJET


def _vaut(arg, cle):
    """Renvoie la valeur de '--cle=valeur', ou None."""
    prefixe = cle + "="
    if arg.startswith(prefixe):
        return arg[len(prefixe):]
    return None


def _entier(texte, nom):
    """Convertit un argument d'option en entier, ou arrete le programme.
    Equivalent de texte_vers_entier() cote C."""
    try:
        return int(texte)
    except ValueError:
        erreur("%s attend un entier, recu : %s", nom, texte)


def lancer(algo, inst, sol, o):
    """Lance l'algorithme demande.
    Renvoie 0 si le calcul a abouti, -1 sinon."""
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
    if algo == "mitm":
        if inst.contrainte_quartiers:
            sol.complet = False
            sol.message = ("la contrainte de quartiers n'est pas implementee "
                           "pour mitm (utilisez pd ou exhaustif)")
            return -1
        return algo_mitm(inst, sol, o.memoire_max)

    sol.complet = False
    sol.message = "algorithme inconnu : %s" % algo
    return -1


def executer(algo, inst, o, cle_temps, plusieurs):
    """Execute un algorithme et affiche son resultat."""
    sol = Solution(inst.n)

    if lancer(algo, inst, sol, o) != 0:
        # Un calcul refuse (trop de projets, trop de memoire, garde-fou
        # atteint) est une erreur comme une autre : on le dit et on sort.
        erreur("[%s] %s", algo, sol.message or "calcul impossible")

    # ---- le programme verifie sa propre reponse ----
    statut = "ok"
    message = es.solution_verifier(inst, sol)
    if message:
        if inst.pas > 1 and sol.cout > inst.enveloppe:
            # Consequence connue de l'arrondi, pas un bug : on le signale
            # sans arreter le programme.
            statut = "arrondi_depasse"
            sys.stderr.write("ATTENTION [%s] : l'arrondi au multiple de %d "
                             "fait depasser l'enveloppe de %d euros\n"
                             % (algo, inst.pas, sol.cout - inst.enveloppe))
        else:
            erreur("[%s] auto-verification en echec : %s", algo, message)

    if o.format_csv:
        es.solution_afficher_csv(inst, sol, algo, o.fichier, statut)
    else:
        if plusieurs:
            sys.stdout.write("# %s\n" % algo)
        es.solution_afficher(inst, sol)
        if plusieurs:
            sys.stdout.write("\n")

    afficher_temps(cle_temps, sol.temps_ms)
    if o.details:
        sys.stderr.write("[%s] memoire des tableaux %.1f Ko, "
                         "pic du processus %.1f Mo\n"
                         % (algo, sol.memoire_octets / 1024.0,
                            memoire_pic_octets() / 1048576.0))


def executer_ligne_de_commande(argv):
    o = Options()

    # --aide est accepte n'importe ou, et avant tout le reste.
    for a in argv[1:]:
        if a in ("--aide", "-h", "--help"):
            sys.stdout.write(AIDE)
            return

    if len(argv) < 3:
        erreur("utilisation : %s <algorithme> <fichier> [options] "
               "(--aide pour la liste)", argv[0])

    o.algo = argv[1]
    o.fichier = argv[2]

    for a in argv[3:]:
        v = _vaut(a, "--format")
        if v is not None:
            if v == "csv":
                o.format_csv = True
            elif v == "texte":
                o.format_csv = False
            else:
                erreur("format inconnu : %s (texte ou csv)", v)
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
                erreur("mode d'arrondi inconnu : %s (proche, inf ou sup)", v)
            continue
        v = _vaut(a, "--arrondi")
        if v is not None:
            o.pas = _entier(v, "--arrondi")
            if o.pas < 0:
                erreur("--arrondi attend un entier positif, recu : %s", v)
            continue
        v = _vaut(a, "--max-exhaustif")
        if v is not None:
            o.max_exhaustif = _entier(v, "--max-exhaustif")
            if not 0 <= o.max_exhaustif <= 64:
                erreur("--max-exhaustif attend un entier de 0 a 64, "
                       "recu : %s", v)
            continue
        v = _vaut(a, "--memoire-max")
        if v is not None:
            try:
                mo = float(v)
            except ValueError:
                mo = 0.0
            if not mo > 0:
                erreur("--memoire-max attend un nombre de megaoctets "
                       "positif, recu : %s", v)
            o.memoire_max = int(mo * 1048576.0)
            continue
        v = _vaut(a, "--elagage")
        if v is not None:
            if v == "strict":
                o.elagage_rapide = False
            elif v == "rapide":
                o.elagage_rapide = True
            else:
                erreur("mode d'elagage inconnu : %s (strict ou rapide)", v)
            continue
        v = _vaut(a, "--limite-noeuds")
        if v is not None:
            o.limite_noeuds = _entier(v, "--limite-noeuds")
            if o.limite_noeuds <= 0:
                erreur("--limite-noeuds attend un entier positif, "
                       "recu : %s", v)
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
        erreur("option inconnue : %s (--aide pour la liste)", a)

    # On refuse un algorithme inconnu avant de lire le fichier : le message
    # est plus clair, et le comportement est le meme dans les deux langages.
    if o.algo not in ALGOS_ACCEPTES:
        erreur("algorithme inconnu : %s (glouton, exhaustif, pd, pd-eco, "
               "backtracking, mitm ou tous)", o.algo)

    try:
        inst = es.instance_lire(o.fichier)
    except EntreeInvalide as e:
        erreur("%s", e)

    if o.quartiers:
        if not inst.avec_quartiers:
            erreur("--quartiers demande une 4e colonne 'quartier' sur chaque "
                   "ligne de projet")
        inst.contrainte_quartiers = True

    es.instance_appliquer_arrondi(inst, o.pas, o.mode_arrondi)

    if o.entete_csv:
        es.csv_entete()

    if o.algo == "tous":
        for nom, cle in zip(ALGOS, CLES_TEMPS):
            executer(nom, inst, o, cle, True)
    else:
        executer(o.algo, inst, o, "TEMPS_MS", False)


def main(argv):
    """Le backtracking descend jusqu'a n+1 niveaux de recursion. On eleve
    donc la limite de Python et on execute dans un fil dote d'une grande
    pile, ce qui est l'equivalent de la pile d'appels native du C."""
    sys.setrecursionlimit(1000000)
    codes = []

    def travail():
        try:
            executer_ligne_de_commande(argv)
        except Arret:
            codes.append(1)
        else:
            codes.append(0)

    try:
        threading.stack_size(256 * 1024 * 1024)
    except (ValueError, RuntimeError):
        pass
    fil = threading.Thread(target=travail)
    fil.start()
    fil.join()
    sys.stdout.flush()
    return codes[0] if codes else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
