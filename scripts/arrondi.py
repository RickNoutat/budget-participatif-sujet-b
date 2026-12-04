#!/usr/bin/env python3
"""
arrondi.py - mesure ce que coute et ce que rapporte l'arrondi des couts.

La programmation dynamique est pseudo-polynomiale : son cout depend de la
VALEUR de l'enveloppe. Arrondir les couts a un multiple de N divise cette
valeur par N, donc le temps et la memoire aussi, mais la reponse peut cesser
d'etre optimale et peut meme depasser l'enveloppe reelle. Ce script chiffre
les deux cotes du marche.

    python3 scripts/arrondi.py --sortie results/arrondi.csv

Il faut avoir compile le programme avant (make).
"""

import argparse
import csv
import os
import subprocess
import sys

JEUX = ("data/donnees/petite_commune.txt", "data/donnees/ville_moyenne.txt")
PAS = (1000, 5000, 10000, 50000)
MODES = ("proche", "inf", "sup")


def lancer(commande):
    """Lance le programme. Renvoie (dictionnaire de sortie, statut)."""
    resultat = subprocess.run(commande, capture_output=True, text=True)
    if resultat.returncode != 0:
        return None, resultat.stderr.strip()
    sortie = {}
    for ligne in resultat.stdout.splitlines():
        morceaux = ligne.split(None, 1)
        if morceaux:
            sortie[morceaux[0]] = morceaux[1] if len(morceaux) > 1 else ""
    temps = 0.0
    for ligne in resultat.stderr.splitlines():
        if ligne.startswith("TEMPS_MS"):
            temps = float(ligne.split()[1])
    sortie["_temps_ms"] = temps
    sortie["_alerte"] = ("ATTENTION" in resultat.stderr)
    return sortie, "ok"


def enveloppe_du_jeu(chemin):
    with open(chemin, encoding="utf-8") as fichier:
        for ligne in fichier:
            ligne = ligne.strip()
            if ligne and not ligne.startswith("#"):
                return int(ligne.split()[1])
    sys.exit("ERREUR %s est vide" % chemin)


def main():
    parseur = argparse.ArgumentParser(
        description="Cout et gain de l'arrondi des couts.")
    parseur.add_argument("--programme", default="c/budget")
    parseur.add_argument("--sortie", default="results/arrondi.csv")
    parseur.add_argument("--exact", default="backtracking",
                         help="algorithme exact de reference, sans arrondi")
    options = parseur.parse_args()

    programme = options.programme.split()
    dossier = os.path.dirname(options.sortie)
    if dossier:
        os.makedirs(dossier, exist_ok=True)

    with open(options.sortie, "w", newline="",
              encoding="utf-8") as fichier_csv:
        ecrivain = csv.writer(fichier_csv)
        ecrivain.writerow(["fichier", "pas", "mode", "votes", "cout",
                           "enveloppe", "depassement", "perte_votes_pct",
                           "temps_ms", "statut"])
        for jeu in JEUX:
            if not os.path.exists(jeu):
                print("absent, ignore : %s" % jeu)
                continue
            enveloppe = enveloppe_du_jeu(jeu)
            nom = os.path.basename(jeu)

            # Reference : la vraie reponse optimale, sans aucun arrondi.
            reference, statut = lancer(programme + [options.exact, jeu])
            if reference is None:
                print("reference impossible sur %s : %s" % (nom, statut))
                continue
            votes_exacts = int(reference["VOTES"])
            ecrivain.writerow([nom, 1, "reference", votes_exacts,
                               reference["COUT"], enveloppe, 0, "0.0000",
                               "%.3f" % reference["_temps_ms"], "ok"])
            print("%-22s reference : %d votes" % (nom, votes_exacts))

            for pas in PAS:
                for mode in MODES:
                    sortie, statut = lancer(
                        programme + ["pd-eco", jeu, "--arrondi=%d" % pas,
                                     "--arrondi-mode=%s" % mode])
                    if sortie is None:
                        ecrivain.writerow([nom, pas, mode, "", "", enveloppe,
                                           "", "", "", "refus"])
                        print("   pas %6d %-6s : refus" % (pas, mode))
                        continue
                    votes = int(sortie["VOTES"])
                    cout = int(sortie["COUT"])
                    depassement = max(0, cout - enveloppe)
                    perte = (0.0 if votes_exacts == 0
                             else 100.0 * (votes_exacts - votes)
                             / votes_exacts)
                    ecrivain.writerow([
                        nom, pas, mode, votes, cout, enveloppe, depassement,
                        "%.4f" % perte, "%.3f" % sortie["_temps_ms"],
                        "arrondi_depasse" if sortie["_alerte"] else "ok"])
                    print("   pas %6d %-6s : %.3f %% de votes perdus, "
                          "depassement %d EUR, %.3f ms"
                          % (pas, mode, perte, depassement,
                             sortie["_temps_ms"]))
    print("Resultats ecrits dans %s" % options.sortie)


main()
