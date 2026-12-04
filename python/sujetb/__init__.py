"""
sujetb : implementation Python du sujet B (allocation de budget
participatif), portage de l'implementation C de src/.

Correspondance des modules :
    modele.py            <- src/projet.h
    entree_sortie.py     <- src/io.c
    outils.py            <- src/outils.c
    glouton.py           <- src/glouton.c
    exhaustif.py         <- src/exhaustif.c
    dynamique.py         <- src/dynamique.c
    backtracking.py      <- src/backtracking.c
    quartiers.py         <- src/quartiers.c
    dynamique_rapide.py  <- (specifique Python : meme recurrence ecrite
                             avec les operations globales du langage)
"""

__all__ = ["modele", "entree_sortie", "outils", "glouton", "exhaustif",
           "dynamique", "dynamique_rapide", "backtracking", "quartiers"]
