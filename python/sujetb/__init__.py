"""
sujetb : implementation Python du sujet B (allocation de budget
participatif), portage de l'implementation C de c/.

Correspondance des modules :
    modele.py            <- c/projet.h
    entree_sortie.py     <- c/io.c
    outils.py            <- c/outils.c
    glouton.py           <- c/glouton.c
    exhaustif.py         <- c/exhaustif.c
    dynamique.py         <- c/dynamique.c
    backtracking.py      <- c/backtracking.c
    quartiers.py         <- c/quartiers.c
    dynamique_rapide.py  <- (specifique Python : meme recurrence ecrite
                             avec les operations globales du langage)
"""

__all__ = ["modele", "entree_sortie", "outils", "glouton", "exhaustif",
           "dynamique", "dynamique_rapide", "backtracking", "quartiers"]
