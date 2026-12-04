#!/usr/bin/env python3
"""
ecart_glouton.py - mesure l'ecart entre le glouton et l'optimum.

Le sujet demande de dire ce que coute l'approximation du glouton. Ce script
genere des instances aleatoires a differents taux de remplissage (enveloppe
rapportee au cout total), lance le glouton et un algorithme exact sur
chacune, et ecrit l'ecart dans un CSV.

    python3 scripts/ecart_glouton.py --sortie results/ecart_glouton.csv

Il faut avoir compile le programme avant (make).
"""

import argparse
import csv
import os
import subprocess
import sys
import tempfile

RATIOS = (1, 2, 5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 90)
GRAINES = 10
N = 50


def lancer(commande):
    """Lance le programme et renvoie le dictionnaire des lignes de sortie."""
    resultat = subprocess.run(commande, capture_output=True, text=True)
    if resultat.returncode != 0:
        sys.exit("ERREUR %s a echoue : %s"
                 % (" ".join(commande), resultat.stderr.strip()))
    sortie = {}
    for ligne in resultat.stdout.splitlines():
        morceaux = ligne.split(None, 1)
        if morceaux:
            sortie[morceaux[0]] = morceaux[1] if len(morceaux) > 1 else ""
    return sortie


def instance_au_ratio(generateur, n, graine, ratio_pct, chemin):
    """Genere une instance, puis reecrit son en-tete pour que l'enveloppe
    vaille ratio_pct % du cout total. On ne touche pas aux projets : seul le
    taux de remplissage change, ce qui est exactement la variable etudiee."""
    subprocess.run([*generateur, "--n=%d" % n, "--enveloppe=totale",
                    "--graine=%d" % graine, "--sortie=%s" % chemin],
                   capture_output=True, text=True, check=True)
    with open(chemin, encoding="utf-8") as fichier:
        lignes = fichier.read().splitlines()
    total = int(lignes[0].split()[1])
    enveloppe = max(0, total * ratio_pct // 100)
    lignes[0] = "%d %d" % (n, enveloppe)
    with open(chemin, "w", encoding="utf-8") as fichier:
        fichier.write("\n".join(lignes) + "\n")


def main():
    parseur = argparse.ArgumentParser(
        description="Ecart entre le glouton et l'optimum.")
    parseur.add_argument("--programme", default="c/budget")
    parseur.add_argument("--generateur", default="data/generateur")
    parseur.add_argument("--sortie", default="results/ecart_glouton.csv")
    parseur.add_argument("--exact", default="backtracking",
                         help="algorithme exact de reference")
    options = parseur.parse_args()

    programme = options.programme.split()
    generateur = options.generateur.split()
    dossier = os.path.dirname(options.sortie)
    if dossier:
        os.makedirs(dossier, exist_ok=True)

    with tempfile.TemporaryDirectory() as temporaire:
        chemin = os.path.join(temporaire, "instance.txt")
        with open(options.sortie, "w", newline="",
                  encoding="utf-8") as fichier_csv:
            ecrivain = csv.writer(fichier_csv)
            ecrivain.writerow(["ratio_pct", "graine", "n", "votes_glouton",
                               "votes_optimum", "ecart_pct"])
            for ratio in RATIOS:
                ecarts = []
                for k in range(GRAINES):
                    graine = 20000 + ratio * 100 + k
                    instance_au_ratio(generateur, N, graine, ratio, chemin)
                    glouton = lancer(programme + ["glouton", chemin])
                    exact = lancer(programme + [options.exact, chemin])
                    vg = int(glouton["VOTES"])
                    vo = int(exact["VOTES"])
                    ecart = 0.0 if vo == 0 else 100.0 * (vo - vg) / vo
                    ecarts.append(ecart)
                    ecrivain.writerow([ratio, graine, N, vg, vo,
                                       "%.4f" % ecart])
                print("remplissage %2d %% : ecart moyen %.3f %%, "
                      "pire cas %.3f %%"
                      % (ratio, sum(ecarts) / len(ecarts), max(ecarts)))
    print("Resultats ecrits dans %s" % options.sortie)


main()
