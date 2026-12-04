"""
entree_sortie.py : lecture et validation du fichier d'entree, affichage des
resultats, auto-verification de la reponse.

Equivalent de src/io.c. Les messages d'erreur sont volontairement
identiques, caractere pour caractere, a ceux de la version C : un diff des
deux sorties d'erreur doit rester vide.
"""

import sys

from .modele import (ARRONDI_INF, ARRONDI_SUP, EntreeInvalide, Instance,
                     MAX_I64, MIN_I64, Projet)

TAILLE_LIGNE = 4096
_BLANCS = " \t\n\v\f\r"


def _est_blanc(c):
    return c in _BLANCS


def ligne_ignorable(s):
    """Vrai pour une ligne vide ou une ligne de commentaire."""
    for c in s:
        if not _est_blanc(c):
            return c == "#"
    return True


def lire_entiers(ligne, maxi=8):
    """Decoupe la ligne en entiers 64 bits.

    Renvoie (ok, vals, nb). ok est faux si un jeton n'est pas un entier
    64 bits valide. nb compte TOUS les jetons rencontres, meme au-dela de
    maxi, pour pouvoir detecter les colonnes en trop : c'est exactement le
    comportement de lire_entiers() en C.

    Reproduit strtoll : blancs en tete, signe facultatif, chiffres
    decimaux, et le jeton doit se terminer sur un blanc, un '#' ou la fin
    de ligne. Un jeton hors de l'intervalle 64 bits est refuse, comme
    l'ERANGE du C.
    """
    vals = []
    nb = 0
    i = 0
    n = len(ligne)
    while True:
        while i < n and _est_blanc(ligne[i]):
            i += 1
        if i >= n or ligne[i] == "#":
            break
        debut = i
        if ligne[i] in "+-":
            i += 1
        premier_chiffre = i
        while i < n and "0" <= ligne[i] <= "9":
            i += 1
        if i == premier_chiffre:
            return False, vals, nb          # pas un nombre
        if i < n and not _est_blanc(ligne[i]) and ligne[i] != "#":
            return False, vals, nb          # le jeton ne finit pas proprement
        v = int(ligne[debut:i])
        if v < MIN_I64 or v > MAX_I64:
            return False, vals, nb          # ne tient pas sur 64 bits
        if nb < maxi:
            vals.append(v)
        nb += 1
    return True, vals, nb


def _lignes_utiles(flux):
    """Genere (numero_de_ligne, contenu) pour les lignes ni vides ni
    commentaires. Leve EntreeInvalide si une ligne depasse la taille du
    tampon du C, pour refuser les memes fichiers."""
    num = 0
    for brute in flux:
        num += 1
        sans_fin = brute.rstrip("\n")
        if len(sans_fin) >= TAILLE_LIGNE - 1:
            raise EntreeInvalide(
                "ligne %d trop longue (max %d caracteres)"
                % (num, TAILLE_LIGNE - 1))
        if not ligne_ignorable(brute):
            yield num, brute


def instance_lire(chemin):
    """Lecture complete et validation. Leve EntreeInvalide (code 2) si le
    fichier ne respecte pas le format.

    Regles de validation (identiques au C) :
      - la premiere ligne utile contient exactement 2 entiers : n, enveloppe
      - n >= 0 et enveloppe >= 0
      - exactement n lignes de projets suivent
      - chaque ligne de projet contient 3 entiers (id cout votes) ou
        4 entiers (id cout votes quartier), de facon homogene sur tout le
        fichier
      - cout >= 0, votes >= 0, quartier >= 0
      - les identifiants sont uniques
    Les lignes vides et les lignes commencant par '#' sont ignorees.
    """
    inst = Instance()

    if chemin == "-":
        flux = sys.stdin
        fermer = False
    else:
        try:
            flux = open(chemin, "r")
        except OSError:
            raise EntreeInvalide("impossible d'ouvrir %s" % chemin)
        fermer = True

    try:
        lignes = _lignes_utiles(flux)

        # ---- en-tete ----
        try:
            num, ligne = next(lignes)
        except StopIteration:
            raise EntreeInvalide(
                "fichier vide : l'en-tete 'n enveloppe' manque")
        ok, vals, nb = lire_entiers(ligne)
        if not ok:
            raise EntreeInvalide(
                "ligne %d : l'en-tete contient un jeton qui n'est pas un "
                "entier 64 bits" % num)
        if nb != 2:
            raise EntreeInvalide(
                "ligne %d : l'en-tete doit contenir 2 entiers (nombre de "
                "projets, enveloppe), %d trouve(s)" % (num, nb))
        if vals[0] < 0:
            raise EntreeInvalide(
                "ligne %d : nombre de projets negatif (%d)" % (num, vals[0]))
        if vals[0] > 2147483647:
            raise EntreeInvalide(
                "ligne %d : nombre de projets trop grand (%d)"
                % (num, vals[0]))
        if vals[1] < 0:
            raise EntreeInvalide(
                "ligne %d : enveloppe negative (%d)" % (num, vals[1]))

        inst.n = int(vals[0])
        inst.enveloppe = vals[1]
        inst.enveloppe_calc = vals[1]

        # ---- lignes de projets ----
        colonnes = 0
        projets = []
        for i in range(inst.n):
            try:
                num, ligne = next(lignes)
            except StopIteration:
                raise EntreeInvalide(
                    "l'en-tete annonce %d projets mais le fichier n'en "
                    "contient que %d" % (inst.n, i))
            ok, vals, nb = lire_entiers(ligne)
            if not ok:
                raise EntreeInvalide(
                    "ligne %d : jeton qui n'est pas un entier 64 bits" % num)
            if nb != 3 and nb != 4:
                raise EntreeInvalide(
                    "ligne %d : un projet s'ecrit 'id cout votes' ou "
                    "'id cout votes quartier', %d valeur(s) trouvee(s)"
                    % (num, nb))
            if colonnes == 0:
                colonnes = nb
            if nb != colonnes:
                raise EntreeInvalide(
                    "ligne %d : %d colonnes alors que les lignes precedentes "
                    "en ont %d" % (num, nb, colonnes))
            if vals[1] < 0:
                raise EntreeInvalide(
                    "ligne %d : cout negatif (%d)" % (num, vals[1]))
            if vals[2] < 0:
                raise EntreeInvalide(
                    "ligne %d : nombre de votes negatif (%d)" % (num, vals[2]))
            if nb == 4 and vals[3] < 0:
                raise EntreeInvalide(
                    "ligne %d : numero de quartier negatif (%d)"
                    % (num, vals[3]))
            projets.append(Projet(vals[0], vals[1], vals[2],
                                  vals[3] if nb == 4 else -1))

        # ---- une ligne de donnees en trop ? ----
        for num, _ligne in lignes:
            raise EntreeInvalide(
                "ligne %d : l'en-tete annonce %d projets mais le fichier "
                "contient au moins une ligne de plus" % (num, inst.n))
    finally:
        if fermer:
            flux.close()

    inst.avec_quartiers = (colonnes == 4)

    # ---- ordre canonique : identifiants croissants ----
    projets.sort(key=lambda p: p.id)
    for i in range(1, len(projets)):
        if projets[i].id == projets[i - 1].id:
            raise EntreeInvalide(
                "l'identifiant %d apparait deux fois : un projet ne peut pas "
                "etre finance deux fois" % projets[i].id)
    inst.projets = projets

    # ---- indices compacts de quartiers ----
    if inst.avec_quartiers and inst.n > 0:
        distincts = sorted({p.quartier for p in projets})
        inst.nb_quartiers = len(distincts)
        rang = {q: j for j, q in enumerate(distincts)}
        for p in projets:
            p.q_idx = rang[p.quartier]
    return inst


def instance_appliquer_arrondi(inst, pas, mode):
    """Arrondi des couts : rend la programmation dynamique utilisable sur
    les grandes enveloppes. L'enveloppe est toujours arrondie vers le bas :
    on ne s'autorise jamais a depenser plus que ce que la mairie possede
    dans l'unite choisie."""
    if pas <= 1:
        inst.pas = 1
        inst.enveloppe_calc = inst.enveloppe
        for p in inst.projets:
            p.cout_calc = p.cout
        return
    inst.pas = pas
    inst.enveloppe_calc = inst.enveloppe // pas       # arrondi vers le bas
    for p in inst.projets:
        c = p.cout
        if mode == ARRONDI_INF:
            p.cout_calc = c // pas
        elif mode == ARRONDI_SUP:
            p.cout_calc = (c + pas - 1) // pas
        else:
            p.cout_calc = (c + pas // 2) // pas


# ---------------------------------------------------------------------------
#  Solutions
# ---------------------------------------------------------------------------

def solution_recalculer(inst, sol):
    votes = 0
    cout = 0
    nb = 0
    pris = sol.pris
    for i, p in enumerate(inst.projets):
        if pris[i]:
            votes += p.votes
            cout += p.cout
            nb += 1
    sol.votes = votes
    sol.cout = cout
    sol.nb_pris = nb


def solution_mieux(a, b, n):
    """REGLE DE DEPARTAGE (identique dans tous les algorithmes et dans les
    deux langages) : a est strictement meilleure que b si
      1. a rapporte plus de votes ;
      2. a votes egaux, a coute moins cher ;
      3. a cout egal, a contient le projet de plus petit identifiant parmi
         ceux sur lesquels les deux solutions different.
    Renvoie 1 si a est meilleure, -1 si b est meilleure, 0 si identiques."""
    if a.votes != b.votes:
        return 1 if a.votes > b.votes else -1
    if a.cout != b.cout:
        return 1 if a.cout < b.cout else -1
    for i in range(n):
        if a.pris[i] != b.pris[i]:
            return 1 if a.pris[i] else -1
    return 0


def solution_verifier(inst, sol):
    """Auto-verification demandee par le sujet. Renvoie "" si tout va bien,
    sinon le message d'erreur."""
    votes = 0
    cout = 0
    nb = 0
    for i, p in enumerate(inst.projets):
        if sol.pris[i]:
            votes += p.votes
            cout += p.cout
            nb += 1
    if cout > inst.enveloppe:
        return ("le cout total %d depasse l'enveloppe %d"
                % (cout, inst.enveloppe))
    if votes != sol.votes:
        return ("total de votes annonce %d, recalcule %d"
                % (sol.votes, votes))
    if cout != sol.cout:
        return "cout annonce %d, recalcule %d" % (sol.cout, cout)
    if nb != sol.nb_pris:
        return ("nombre de projets annonce %d, recalcule %d"
                % (sol.nb_pris, nb))
    if inst.contrainte_quartiers and inst.nb_quartiers > 0 and sol.complet:
        vu = [False] * inst.nb_quartiers
        for i, p in enumerate(inst.projets):
            if sol.pris[i]:
                vu[p.q_idx] = True
        for q in range(inst.nb_quartiers):
            if not vu[q]:
                return ("le quartier d'indice %d n'a aucun projet finance "
                        "alors que la contrainte est active" % q)
    return ""


# ---------------------------------------------------------------------------
#  Affichage
# ---------------------------------------------------------------------------

def solution_afficher(inst, sol, flux=None):
    flux = flux or sys.stdout
    flux.write("VOTES %d\n" % sol.votes)
    flux.write("COUT %d\n" % sol.cout)
    ids = [str(p.id) for i, p in enumerate(inst.projets) if sol.pris[i]]
    flux.write("PROJETS" + "".join(" " + x for x in ids) + "\n")
    flux.write("OPERATIONS %d\n" % sol.operations)


def csv_entete(flux=None):
    flux = flux or sys.stdout
    flux.write("algo,fichier,n,enveloppe,pas,votes,cout,nb_projets,"
               "operations,temps_ms,memoire_ko,statut\n")


def solution_afficher_csv(inst, sol, algo, fichier, statut, flux=None):
    flux = flux or sys.stdout
    flux.write("%s,%s,%d,%d,%d,%d,%d,%d,%d,%.3f,%.1f,%s\n"
               % (algo, fichier, inst.n, inst.enveloppe, inst.pas,
                  sol.votes, sol.cout, sol.nb_pris, sol.operations,
                  sol.temps_ms, sol.memoire_octets / 1024.0, statut))
