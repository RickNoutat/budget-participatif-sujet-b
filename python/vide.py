#!/usr/bin/env python3
"""
vide.py - programme qui ne fait rien.

La partie commune du sujet demande de mesurer un programme vide pour
connaitre la memoire de base du langage : c'est cette base qu'il faut
retrancher des mesures pour comparer honnetement C et Python.

Il importe les memes modules que budget.py, car l'interpreteur et les
modules charges font partie de cette base. Il accepte et ignore ses
arguments, pour etre lance par scripts/mesurer.py exactement comme le vrai
programme.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sujetb import entree_sortie  # noqa: F401,E402
from sujetb.outils import afficher_temps  # noqa: E402

afficher_temps("TEMPS_MS", 0.0)
