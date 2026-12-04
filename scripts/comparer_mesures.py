#!/usr/bin/env python3
"""
comparer_mesures.py - joint resultats/mesures.csv (C) et
resultats/mesures_python.csv (Python) et ecrit resultats/comparaison.csv.

Une ligne par couple (algorithme, fichier, enveloppe, pas) mesure dans les
deux langages, avec :
  - le temps et la memoire de chaque implementation ;
  - le rapport des temps (combien de fois le C est plus rapide) ;
  - un marqueur si les deux implementations n'ont pas rendu le meme
    resultat, ce qui ne doit jamais arriver.

Aucune dependance : seule la bibliotheque standard est utilisee.
"""

import csv
import os
import sys

RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DOSSIER = os.path.join(RACINE, "resultats")


def charger(nom):
    chemin = os.path.join(DOSSIER, nom)
    if not os.path.exists(chemin):
        sys.stderr.write("fichier absent : %s\n" % chemin)
        return {}
    table = {}
    with open(chemin, newline="") as f:
        for ligne in csv.DictReader(f):
            cle = (ligne["algo"], os.path.basename(ligne["fichier"]),
                   ligne["enveloppe"], ligne["pas"])
            table[cle] = ligne
    return table


def main():
    c = charger("mesures.csv")
    p = charger("mesures_python.csv")
    if not c or not p:
        return 1

    communes = [cle for cle in c if cle in p]
    # ordre de lecture : par fichier puis par algorithme
    communes.sort(key=lambda k: (k[1], k[0], k[3]))

    sortie = os.path.join(DOSSIER, "comparaison.csv")
    with open(sortie, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["fichier", "algo", "n", "enveloppe", "pas", "votes",
                    "operations", "temps_ms_C", "temps_ms_Python",
                    "rapport_temps", "memoire_ko_C", "memoire_ko_Python",
                    "statut_C", "statut_Python", "accord"])
        nb_desaccords = 0
        rapports = []
        for cle in communes:
            lc, lp = c[cle], p[cle]
            accord = ("oui" if (lc["votes"] == lp["votes"]
                                and lc["cout"] == lp["cout"]
                                and lc["operations"] == lp["operations"]
                                and lc["statut"] == lp["statut"]) else "NON")
            if accord == "NON":
                nb_desaccords += 1
            tc = float(lc["temps_ms"])
            tp = float(lp["temps_ms"])
            rapport = (tp / tc) if tc > 0 else 0.0
            if tc > 0.5 and lc["statut"] == "ok":
                rapports.append(rapport)
            w.writerow([cle[1], cle[0], lc["n"], cle[2], cle[3], lc["votes"],
                        lc["operations"], "%.3f" % tc, "%.3f" % tp,
                        "%.1f" % rapport, lc["memoire_ko"], lp["memoire_ko"],
                        lc["statut"], lp["statut"], accord])

    print("comparaison.csv : %d couples mesures dans les deux langages"
          % len(communes))
    if rapports:
        rapports.sort()
        milieu = rapports[len(rapports) // 2]
        print("rapport Python/C sur les calculs > 0,5 ms : "
              "median %.0fx, min %.0fx, max %.0fx"
              % (milieu, rapports[0], rapports[-1]))
    if nb_desaccords:
        print("ATTENTION : %d desaccord(s) de resultat entre C et Python"
              % nb_desaccords)
        return 1
    print("aucun desaccord : les deux implementations rendent la meme chose")
    return 0


if __name__ == "__main__":
    sys.exit(main())
