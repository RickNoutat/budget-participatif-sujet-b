"""
mesurer.py - Mesure le temps et la mémoire d'un programme sur plusieurs cas.

Pour chaque cas, le script :
  1. lance quelques exécutions d'échauffement (non mesurées), si demandé ;
  2. lance le programme plusieurs fois (5 par défaut) ;
  3. récupère les temps affichés par le programme sur stderr
     (toutes les lignes qui commencent par TEMPS et finissent par _MS,
     par exemple TEMPS_MS ou TEMPS_CONSTRUCTION_MS) ;
  4. mesure le pic de mémoire utilisé par le programme ;
  5. calcule la médiane, le minimum et le maximum ;
  6. ajoute une ligne par mesure dans un fichier CSV.

Lancement (depuis le dossier principal du projet) :

    python scripts/mesurer.py --cmd "c/exemple" --langage C --cas exemple/cas_mesures.txt --sortie results/mesures.csv

Options utiles :
    --repetitions 5     nombre d'exécutions mesurées par cas
    --echauffement 3    exécutions non mesurées avant (utile en Java, C#, Node)
    --timeout 60        limite en secondes par exécution

Si le fichier CSV existe déjà, les nouvelles lignes sont ajoutées à la fin.
Vous pouvez donc mesurer la version C, puis l'autre version, dans le même fichier.

Mémoire :
  - Linux, macOS et WSL : compilez d'abord c/lanceur_memoire (voir README.md).
    Le script l'utilise automatiquement s'il le trouve dans le dossier c/.
    Sans lui, la mémoire n'est pas mesurée (colonne vide) ;
  - Windows : pic du "working set" du processus, sans rien à compiler.
La mémoire mesurée inclut celle du langage lui-même (interpréteur, machine
virtuelle). Mesurez un programme vide pour connaître cette base.
"""

import argparse
import csv
import os
import re
import shlex
import signal
import statistics
import subprocess
import sys
import tempfile
import time

MOTIF_MEMOIRE = re.compile(r"^MEMOIRE_PIC_KO\s+([0-9]+)\s*$")
MOTIF_TEMPS = re.compile(r"^(TEMPS\w*_MS)\s+(-?[0-9]+(?:\.[0-9]+)?)\s*$")


def decouper_commande(texte):
    return shlex.split(texte, posix=(os.name != "nt"))


def lire_cas(chemin):
    cas = []
    with open(chemin, encoding="utf-8") as fichier:
        for ligne in fichier:
            ligne = ligne.strip()
            if ligne and not ligne.startswith("#"):
                cas.append(ligne)
    return cas


def memoire_windows(processus):
    """Pic de mémoire (en Ko) d'un processus terminé, sous Windows."""
    import ctypes
    from ctypes import wintypes

    class CompteursMemoire(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    compteurs = CompteursMemoire()
    compteurs.cb = ctypes.sizeof(CompteursMemoire)
    poignee = wintypes.HANDLE(int(processus._handle))
    try:
        fonction = ctypes.windll.kernel32.K32GetProcessMemoryInfo
    except AttributeError:
        fonction = ctypes.windll.psapi.GetProcessMemoryInfo
    if fonction(poignee, ctypes.byref(compteurs), compteurs.cb):
        return compteurs.PeakWorkingSetSize / 1024
    return None


def executer(commande, limite):
    """Lance le programme une fois.
    Renvoie un dictionnaire : statut, code, temps (dict), duree_ms, memoire_ko."""
    with tempfile.TemporaryFile() as erreurs:
        debut = time.perf_counter()
        # stdout est ignoré : seule la sortie d'erreur (les temps) nous intéresse.
        processus = subprocess.Popen(commande, stdout=subprocess.DEVNULL, stderr=erreurs,
                                     start_new_session=(os.name != "nt"))
        memoire_ko = None

        if os.name == "nt":
            try:
                processus.wait(timeout=limite)
            except subprocess.TimeoutExpired:
                processus.kill()
                processus.wait()
                return {"statut": "DEPASSEMENT"}
            code = processus.returncode
            memoire_ko = memoire_windows(processus)
        else:
            # Le programme est lancé dans un nouveau groupe de processus :
            # en cas de dépassement, on peut arrêter le lanceur ET votre programme.
            try:
                processus.wait(timeout=limite)
            except subprocess.TimeoutExpired:
                os.killpg(processus.pid, signal.SIGKILL)
                processus.wait()
                return {"statut": "DEPASSEMENT"}
            code = processus.returncode
        duree_ms = (time.perf_counter() - debut) * 1000
        erreurs.seek(0)
        texte = erreurs.read().decode("utf-8", errors="replace")

    temps = {}
    for ligne in texte.splitlines():
        memoire = MOTIF_MEMOIRE.match(ligne.strip())
        if memoire:
            memoire_ko = int(memoire.group(1))
        correspondance = MOTIF_TEMPS.match(ligne.strip())
        if correspondance:
            temps[correspondance.group(1)] = float(correspondance.group(2))

    statut = "OK" if code == 0 else f"ERREUR(code {code})"
    return {"statut": statut, "code": code, "temps": temps,
            "duree_ms": duree_ms, "memoire_ko": memoire_ko}


def main():
    parseur = argparse.ArgumentParser(description="Mesure le temps et la mémoire d'un programme.")
    parseur.add_argument("--cmd", required=True, help='commande du programme, ex. "c/programme"')
    parseur.add_argument("--langage", required=True, help="nom à écrire dans le CSV, ex. C ou Python")
    parseur.add_argument("--cas", required=True, help="fichier listant les cas à mesurer")
    parseur.add_argument("--sortie", required=True, help="fichier CSV de résultats")
    parseur.add_argument("--repetitions", type=int, default=5)
    parseur.add_argument("--echauffement", type=int, default=0)
    parseur.add_argument("--timeout", type=float, default=60)
    options = parseur.parse_args()

    commande = decouper_commande(options.cmd)
    if os.name != "nt":
        dossier_script = os.path.dirname(os.path.abspath(__file__))
        lanceur = os.path.join(dossier_script, "..", "c", "lanceur_memoire")
        if os.path.exists(lanceur):
            commande = [os.path.normpath(lanceur)] + commande
        else:
            print("Attention : c/lanceur_memoire introuvable, la memoire ne sera pas mesuree.")
            print("Compilez-le avec : make lanceur_memoire (dans le dossier c/)")
    liste_cas = lire_cas(options.cas)

    dossier = os.path.dirname(options.sortie)
    if dossier:
        os.makedirs(dossier, exist_ok=True)
    nouveau_fichier = not os.path.exists(options.sortie)

    with open(options.sortie, "a", newline="", encoding="utf-8") as fichier_csv:
        ecrivain = csv.writer(fichier_csv)
        if nouveau_fichier:
            ecrivain.writerow(["langage", "cas", "statut", "mesure", "mediane_ms", "min_ms",
                               "max_ms", "duree_totale_mediane_ms", "memoire_pic_ko", "repetitions"])

        for texte_cas in liste_cas:
            arguments = decouper_commande(texte_cas)
            print(f"{options.langage} | {texte_cas} ...", end=" ", flush=True)

            for _ in range(options.echauffement):
                executer(commande + arguments, options.timeout)

            resultats = []
            probleme = None
            for _ in range(options.repetitions):
                r = executer(commande + arguments, options.timeout)
                if r["statut"] != "OK":
                    probleme = r["statut"]
                    break
                resultats.append(r)

            if probleme:
                print(probleme)
                ecrivain.writerow([options.langage, texte_cas, probleme, "", "", "", "", "", "", 0])
                continue

            durees = [r["duree_ms"] for r in resultats]
            memoires = [r["memoire_ko"] for r in resultats if r["memoire_ko"] is not None]
            memoire = round(max(memoires)) if memoires else ""
            cles = sorted(set().union(*[r["temps"].keys() for r in resultats]))
            if not cles:
                cles = ["(aucun TEMPS_MS affiché)"]

            for cle in cles:
                valeurs = [r["temps"][cle] for r in resultats if cle in r["temps"]]
                if valeurs:
                    ligne = [f"{statistics.median(valeurs):.3f}", f"{min(valeurs):.3f}", f"{max(valeurs):.3f}"]
                else:
                    ligne = ["", "", ""]
                ecrivain.writerow([options.langage, texte_cas, "OK", cle] + ligne +
                                  [f"{statistics.median(durees):.3f}", memoire, len(resultats)])
            print("OK")

    print(f"Résultats ajoutés dans {options.sortie}")


main()
