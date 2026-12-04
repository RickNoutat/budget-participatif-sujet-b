#!/usr/bin/env python3
"""
tracer.py - trace les graphiques du rapport a partir de results/mesures.csv.

Ce script ne mesure rien : il ne fait que relire le CSV produit par
scripts/mesurer.py (fourni avec le sujet) et en tirer les figures de la
partie 4 du rapport.

    python3 scripts/tracer.py --mesures results/mesures.csv --sortie results

Il a besoin de matplotlib :

    python3 -m pip install --user matplotlib

Les lignes dont le statut n'est pas OK (DEPASSEMENT, ERREUR) ne sont pas
tracables : elles sont listees a l'ecran et reprises dans le rapport, car
elles font partie des resultats.
"""

import argparse
import csv
import math
import os
import shlex
import sys

try:
    import matplotlib
    matplotlib.use("Agg")           # aucune fenetre : on ecrit des fichiers
    import matplotlib.pyplot as plt
except ImportError:
    sys.exit("ERREUR matplotlib est absent : python3 -m pip install --user "
             "matplotlib")

# Les quatre premieres figures sont montees par paires dans le rapport, donc
# a demi-largeur : on les dessine petites pour que leurs textes restent
# lisibles. La cinquieme occupe toute la largeur, mais doit rester basse.
FORMAT_DEMI = (4.8, 3.2)
FORMAT_LARGE = (6.6, 2.5)

# Une couleur par langage, la meme sur toutes les figures.
COULEUR = {"C": "#1f3b63", "Python": "#c2541b"}
MARQUEUR = {"C": "o", "Python": "s"}

# Taille de l'instance, lue dans le nom du fichier de donnees.
TAILLES = {
    "petite_commune": 50,
    "ville_moyenne": 500,
    "metropole": 5000,
    "pire_cas_60": 60,
}


def taille_du_cas(fichier):
    """Nombre de projets d'un jeu de donnees, d'apres son nom."""
    base = os.path.basename(fichier)
    base = base[:-4] if base.endswith(".txt") else base
    if base in TAILLES:
        return TAILLES[base]
    morceaux = base.rsplit("_", 1)
    if len(morceaux) == 2 and morceaux[1].isdigit():
        return int(morceaux[1])
    return None


def enveloppe_du_cas(fichier):
    """Enveloppe d'un jeu de la serie env_*, en euros."""
    base = os.path.basename(fichier)
    if base.startswith("env_") and base.endswith(".txt"):
        return int(base[4:-4])
    return None


def lire_mesures(chemin):
    """Renvoie la liste des lignes du CSV, enrichies de l'algorithme, du
    fichier de donnees et des options, extraits de la colonne "cas"."""
    lignes = []
    with open(chemin, encoding="utf-8") as fichier:
        for brute in csv.DictReader(fichier):
            morceaux = shlex.split(brute["cas"])
            if not morceaux:
                continue
            ligne = dict(brute)
            ligne["algo"] = morceaux[0]
            ligne["fichier"] = morceaux[1] if len(morceaux) > 1 else ""
            ligne["options"] = morceaux[2:]
            try:
                ligne["ms"] = float(brute["mediane_ms"])
            except ValueError:
                ligne["ms"] = None
            try:
                ligne["ko"] = float(brute["memoire_pic_ko"])
            except ValueError:
                ligne["ko"] = None
            lignes.append(ligne)
    return lignes


def choisir(lignes, langage=None, algo=None, options=None, statut="OK",
            mesure="TEMPS_MS"):
    """Filtre les lignes du CSV. options=None accepte toutes les options,
    options=[] n'accepte que les cas lances sans option."""
    retenues = []
    for l in lignes:
        if langage is not None and l["langage"] != langage:
            continue
        if algo is not None and l["algo"] != algo:
            continue
        if options is not None and l["options"] != options:
            continue
        if statut is not None and l["statut"] != statut:
            continue
        if mesure is not None and l["mesure"] != mesure:
            continue
        retenues.append(l)
    return retenues


def habiller(ax, titre, x, y):
    ax.set_title(titre, fontsize=10.5, color="#1f3b63")
    ax.set_xlabel(x, fontsize=9)
    ax.set_ylabel(y, fontsize=9)
    ax.grid(True, which="both", linewidth=0.4, alpha=0.5)
    ax.tick_params(labelsize=8.5)
    ax.legend(fontsize=7, ncol=2 if len(ax.get_legend_handles_labels()[0])
              > 3 else 1)


def enregistrer(figure, dossier, nom):
    chemin = os.path.join(dossier, nom)
    figure.tight_layout()
    figure.savefig(chemin, dpi=200)
    plt.close(figure)
    print("   %s" % chemin)
    return chemin


# ---------------------------------------------------------------------------
#  Figure 1 - le glouton : temps en fonction du nombre de projets
# ---------------------------------------------------------------------------
# La serie a enveloppe fixe (n_50 ... n_3200) porte la courbe ; les trois
# communes du sujet sont des jeux differents, on les montre a part pour ne pas
# faire croire a un saut dans la serie.
SERIE_N = ["n_50.txt", "n_100.txt", "n_200.txt", "n_400.txt", "n_800.txt",
           "n_1600.txt", "n_3200.txt"]
COMMUNES = ["petite_commune.txt", "ville_moyenne.txt", "metropole.txt"]


def figure_glouton(lignes, dossier):
    figure, ax = plt.subplots(figsize=FORMAT_DEMI)
    trace = False
    for langage in ("C", "Python"):
        serie, communes = [], []
        for l in choisir(lignes, langage, "glouton", options=[]):
            n = taille_du_cas(l["fichier"])
            if not n or l["ms"] is None:
                continue
            base = os.path.basename(l["fichier"])
            if base in SERIE_N:
                serie.append((n, l["ms"]))
            elif base in COMMUNES:
                communes.append((n, l["ms"]))
        serie.sort()
        if not serie:
            continue
        trace = True
        ax.plot([p[0] for p in serie], [p[1] for p in serie],
                marker=MARQUEUR[langage], color=COULEUR[langage],
                linewidth=1.4, markersize=4, label=langage)
        if communes:
            ax.plot([p[0] for p in communes], [p[1] for p in communes],
                    marker=MARQUEUR[langage], color=COULEUR[langage],
                    linestyle="none", markersize=5, markerfacecolor="white",
                    markeredgewidth=1.2,
                    label="%s (communes)" % langage)
    if not trace:
        plt.close(figure)
        return None
    # Reference n log n, calee sur le dernier point du C.
    reperes = sorted((taille_du_cas(l["fichier"]), l["ms"])
                     for l in choisir(lignes, "C", "glouton", options=[])
                     if os.path.basename(l["fichier"]) in SERIE_N and l["ms"])
    if reperes:
        n0, t0 = reperes[-1]
        xs = [p[0] for p in reperes]
        k = t0 / (n0 * math.log2(n0))
        ax.plot(xs, [k * n * math.log2(n) for n in xs], "--",
                color="#777777", linewidth=1.0, label="reference n log n")
    ax.set_xscale("log")
    ax.set_yscale("log")
    habiller(ax, "Glouton : le temps suit n log n",
             "nombre de projets n (echelle log)",
             "temps du calcul en ms (echelle log)")
    return enregistrer(figure, dossier, "fig1_glouton.png")


# ---------------------------------------------------------------------------
#  Figure 2 - la recherche exhaustive : temps en fonction de n
# ---------------------------------------------------------------------------
def figure_exhaustif(lignes, dossier):
    figure, ax = plt.subplots(figsize=FORMAT_DEMI)
    trace = False
    for langage in ("C", "Python"):
        points = []
        for l in choisir(lignes, langage, "exhaustif", options=[]):
            n = taille_du_cas(l["fichier"])
            if n and l["ms"] is not None:
                points.append((n, l["ms"]))
        points.sort()
        if not points:
            continue
        trace = True
        ax.plot([p[0] for p in points], [p[1] for p in points],
                marker=MARQUEUR[langage], color=COULEUR[langage],
                linewidth=1.4, markersize=4, label=langage)
    if not trace:
        plt.close(figure)
        return None
    reference = choisir(lignes, "C", "exhaustif", options=[])
    reperes = sorted((taille_du_cas(l["fichier"]), l["ms"])
                     for l in reference
                     if taille_du_cas(l["fichier"]) and l["ms"])
    if reperes:
        n0, t0 = reperes[-1]
        xs = [p[0] for p in reperes]
        ax.plot(xs, [t0 * 2.0 ** (n - n0) for n in xs], "--",
                color="#777777", linewidth=1.0, label="reference 2^n")
    ax.set_yscale("log")
    habiller(ax, "Exhaustif : un projet de plus double le temps",
             "nombre de projets n", "temps du calcul en ms (echelle log)")
    return enregistrer(figure, dossier, "fig2_exhaustif.png")


# ---------------------------------------------------------------------------
#  Figure 3 - la programmation dynamique : temps en fonction de l'enveloppe
# ---------------------------------------------------------------------------
def figure_pd_enveloppe(lignes, dossier):
    figure, ax = plt.subplots(figsize=FORMAT_DEMI)
    trace = False
    for langage in ("C", "Python"):
        points = []
        for l in choisir(lignes, langage, "pd-eco",
                         options=["--arrondi=1000"]):
            m = enveloppe_du_cas(l["fichier"])
            if m and l["ms"] is not None:
                points.append((m // 1000, l["ms"]))
        points.sort()
        if not points:
            continue
        trace = True
        ax.plot([p[0] for p in points], [p[1] for p in points],
                marker=MARQUEUR[langage], color=COULEUR[langage],
                linewidth=1.4, markersize=4, label=langage)
    if not trace:
        plt.close(figure)
        return None
    reference = choisir(lignes, "C", "pd-eco", options=["--arrondi=1000"])
    reperes = sorted((enveloppe_du_cas(l["fichier"]) // 1000, l["ms"])
                     for l in reference
                     if enveloppe_du_cas(l["fichier"]) and l["ms"])
    if reperes:
        m0, t0 = reperes[-1]
        xs = [p[0] for p in reperes]
        ax.plot(xs, [t0 * m / m0 for m in xs], "--", color="#777777",
                linewidth=1.0, label="reference proportionnelle a M")
    ax.set_xscale("log")
    ax.set_yscale("log")
    habiller(ax, "PD : le temps suit la VALEUR de l'enveloppe",
             "enveloppe M en unites de 1000 EUR (echelle log)",
             "temps du calcul en ms (echelle log)")
    return enregistrer(figure, dossier, "fig3_pd_enveloppe.png")


# ---------------------------------------------------------------------------
#  Figure 4 - memoire : tableau complet contre deux lignes
# ---------------------------------------------------------------------------
def figure_memoire(lignes, dossier):
    jeux = ["data/donnees/n_50.txt", "data/donnees/n_100.txt",
            "data/donnees/n_200.txt"]
    figure, ax = plt.subplots(figsize=FORMAT_DEMI)
    largeur = 0.35
    rien = True
    refuses = []
    for decalage, algo, couleur, etiquette in (
            (-largeur / 2, "pd", "#1f3b63", "pd (tableau complet)"),
            (+largeur / 2, "pd-eco", "#4e9a5a", "pd-eco (deux lignes)")):
        hauteurs, positions, refus = [], [], []
        for i, jeu in enumerate(jeux):
            trouve = None
            for l in choisir(lignes, "C", algo, options=[],
                             statut=None, mesure=None):
                if l["fichier"] == jeu:
                    trouve = l
                    break
            if trouve is None:
                continue
            if trouve["statut"] == "OK" and trouve["ko"]:
                hauteurs.append(trouve["ko"] / 1024.0)
                positions.append(i + decalage)
                rien = False
            else:
                refus.append(i + decalage)
        if hauteurs:
            ax.bar(positions, hauteurs, largeur, color=couleur,
                   label=etiquette)
            for x, h in zip(positions, hauteurs):
                ax.text(x, h, " %.0f" % h, ha="center", va="bottom",
                        fontsize=7, rotation=90)
        refuses.extend(refus)
    # Les refus sont annotes a la fin : il faut que l'echelle soit fixee pour
    # placer le texte a une hauteur visible.
    haut = ax.get_ylim()[1]
    for x in refuses:
        ax.text(x, haut * 0.30, "refus\n> 1 Go", ha="center", va="bottom",
                fontsize=7.5, color="#b02020", fontweight="bold")
    if rien:
        plt.close(figure)
        return None
    ax.set_xticks(range(len(jeux)))
    ax.set_xticklabels(["n = %s" % taille_du_cas(j) for j in jeux],
                       fontsize=8)
    habiller(ax, "PD a l'euro pres : memoire du tableau (C)",
             "", "pic de memoire du processus en Mo")
    ax.set_xlabel("")
    return enregistrer(figure, dossier, "fig4_memoire.png")


# ---------------------------------------------------------------------------
#  Figure 5 - le prix du langage : rapport Python / C
# ---------------------------------------------------------------------------
def figure_langages(lignes, dossier):
    interessants = [
        ("glouton", "data/donnees/metropole.txt", [],
         "glouton\n5 000 projets"),
        ("exhaustif", "data/donnees/exhaustif_24.txt", [],
         "exhaustif\n24 projets"),
        ("pd-eco", "data/donnees/n_200.txt", [], "pd-eco\n200 projets"),
        ("pd-eco", "data/donnees/metropole.txt", ["--arrondi=1000"],
         "pd-eco arrondi\n5 000 projets"),
        ("backtracking", "data/donnees/pire_cas_60.txt", [],
         "backtracking\npire cas, 60 projets"),
    ]
    etiquettes, rapports = [], []
    for algo, jeu, options, etiquette in interessants:
        temps = {}
        for langage in ("C", "Python"):
            for l in choisir(lignes, langage, algo, options=options):
                if l["fichier"] == jeu and l["ms"]:
                    temps[langage] = l["ms"]
        if len(temps) == 2:
            etiquettes.append(etiquette)
            rapports.append(temps["Python"] / temps["C"])
    if not rapports:
        return None
    figure, ax = plt.subplots(figsize=FORMAT_LARGE)
    positions = range(len(rapports))
    ax.barh(list(positions), rapports, color="#c2541b", height=0.55)
    for y, r in zip(positions, rapports):
        ax.text(r, y, "  x%.0f" % r, va="center", fontsize=8)
    ax.set_yticks(list(positions))
    ax.set_yticklabels(etiquettes, fontsize=8)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.grid(True, axis="x", which="both", linewidth=0.4, alpha=0.5)
    ax.set_title("Le prix du langage : combien de fois Python est plus lent "
                 "que le C", fontsize=10.5, color="#1f3b63")
    ax.set_xlabel("rapport des temps medians, Python / C (echelle log)",
                  fontsize=9)
    ax.tick_params(labelsize=8)
    return enregistrer(figure, dossier, "fig5_langages.png")


def main():
    parseur = argparse.ArgumentParser(
        description="Trace les graphiques du rapport.")
    parseur.add_argument("--mesures", default="results/mesures.csv")
    parseur.add_argument("--sortie", default="results")
    options = parseur.parse_args()

    lignes = lire_mesures(options.mesures)
    os.makedirs(options.sortie, exist_ok=True)
    print("%d lignes lues dans %s" % (len(lignes), options.mesures))

    print("Graphiques ecrits :")
    faits = 0
    for fonction in (figure_glouton, figure_exhaustif, figure_pd_enveloppe,
                     figure_memoire, figure_langages):
        if fonction(lignes, options.sortie):
            faits += 1
    print("%d graphiques." % faits)

    anormales = [l for l in lignes if l["statut"] != "OK"]
    if anormales:
        print("\nLignes non tracables, a commenter dans le rapport :")
        for l in anormales:
            print("   %-24s %-10s %s" % (l["langage"], l["statut"], l["cas"]))


main()
