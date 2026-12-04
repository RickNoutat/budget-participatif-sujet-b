"""
comparer.py - Vérifie que deux programmes donnent exactement la même sortie.

Le script lance vos deux versions (par exemple la version C et la version
dans votre second langage) sur une liste de cas de test, puis compare :
  - la sortie standard (stdout), ligne par ligne ;
  - le code de sortie (0 si tout va bien, 1 en cas d'erreur).

Lancement (depuis le dossier principal du projet) :

    python scripts/comparer.py --cmd1 "c/exemple" --cmd2 "python exemple/somme.py" --cas exemple/cas_tests.txt

Le fichier de cas contient une ligne par test : les arguments à donner
aux deux programmes. Les lignes vides et les lignes qui commencent par #
sont ignorées. Exemple :

    # algorithme  fichier
    somme exemple/donnees/petit.txt
    somme exemple/donnees/vide.txt

Le script affiche [OK] ou [DIFFERENT] pour chaque cas, puis un bilan.
Il se termine avec le code 0 si tous les cas sont identiques, 1 sinon.
"""

import argparse
import os
import shlex
import subprocess
import sys


def decouper_commande(texte):
    """Transforme une commande écrite comme dans un terminal en liste de mots."""
    return shlex.split(texte, posix=(os.name != "nt"))


def lire_cas(chemin):
    """Renvoie la liste des cas (une liste d'arguments par cas)."""
    cas = []
    with open(chemin, encoding="utf-8") as fichier:
        for ligne in fichier:
            ligne = ligne.strip()
            if ligne and not ligne.startswith("#"):
                cas.append(ligne)
    return cas


def executer(commande, arguments, limite):
    """Lance une commande. Renvoie (sortie, code) ou (None, 'DEPASSEMENT')."""
    try:
        resultat = subprocess.run(
            commande + arguments,
            capture_output=True,
            timeout=limite,
        )
    except subprocess.TimeoutExpired:
        return None, "DEPASSEMENT"
    except OSError as e:
        print(f"Impossible de lancer {commande[0]} : {e}")
        sys.exit(2)
    # On uniformise les fins de ligne (Windows écrit \r\n).
    sortie = resultat.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n")
    return sortie, resultat.returncode


def premiere_difference(sortie1, sortie2):
    """Renvoie (numéro de ligne, ligne 1, ligne 2) de la première différence."""
    lignes1 = sortie1.split("\n")
    lignes2 = sortie2.split("\n")
    for i in range(max(len(lignes1), len(lignes2))):
        l1 = lignes1[i] if i < len(lignes1) else "<rien>"
        l2 = lignes2[i] if i < len(lignes2) else "<rien>"
        if l1 != l2:
            return i + 1, l1, l2
    return None


def main():
    parseur = argparse.ArgumentParser(description="Compare les sorties de deux programmes.")
    parseur.add_argument("--cmd1", required=True, help='première commande, ex. "c/programme"')
    parseur.add_argument("--cmd2", required=True, help='seconde commande, ex. "python python/main.py"')
    parseur.add_argument("--cas", required=True, help="fichier listant les cas de test")
    parseur.add_argument("--timeout", type=float, default=60, help="limite en secondes par exécution (60 par défaut)")
    options = parseur.parse_args()

    commande1 = decouper_commande(options.cmd1)
    commande2 = decouper_commande(options.cmd2)
    liste_cas = lire_cas(options.cas)

    nombre_ok = 0
    for texte_cas in liste_cas:
        arguments = decouper_commande(texte_cas)
        sortie1, code1 = executer(commande1, arguments, options.timeout)
        sortie2, code2 = executer(commande2, arguments, options.timeout)

        if code1 == "DEPASSEMENT" or code2 == "DEPASSEMENT":
            print(f"[DEPASSEMENT] {texte_cas}")
            print(f"    cmd1 : {code1}   cmd2 : {code2}")
            continue

        if sortie1 == sortie2 and code1 == code2:
            print(f"[OK]        {texte_cas}")
            nombre_ok += 1
            continue

        print(f"[DIFFERENT] {texte_cas}")
        if code1 != code2:
            print(f"    codes de sortie differents : cmd1 = {code1}, cmd2 = {code2}")
        difference = premiere_difference(sortie1, sortie2)
        if difference:
            numero, l1, l2 = difference
            print(f"    premiere difference a la ligne {numero} :")
            print(f"    cmd1 : {l1}")
            print(f"    cmd2 : {l2}")

    print()
    print(f"Bilan : {nombre_ok} cas identiques sur {len(liste_cas)}.")
    sys.exit(0 if nombre_ok == len(liste_cas) else 1)


main()
