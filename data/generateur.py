#!/usr/bin/env python3
"""
generateur.py - fabrique les jeux de donnees du sujet B.

Portage de tools/generateur.c. Le tirage utilise le meme generateur
pseudo-aleatoire ecrit a la main (xorshift64*) : pour une meme graine, le
fichier produit est identique a l'octet pres a celui du generateur C, sur
toutes les machines et dans les deux langages. C'est ce qui rend les
mesures des deux implementations comparables.

En C l'etat est un unsigned long long, donc toutes les operations sont
implicitement modulo 2^64. Python travaillant en precision arbitraire, le
masquage sur 64 bits est explicite (& MASQUE64).

Usage :
  generateur.py --n=50 --enveloppe=500000 [--graine=1] [--quartiers=5]
                [--cout-min=5000] [--cout-max=500000]
                [--votes-min=10] [--votes-max=5000] [--sortie=fichier]

  --enveloppe=moitie   met l'enveloppe a la moitie du cout total
  --enveloppe=totale   met l'enveloppe au cout total (tout rentre)
"""

import sys

MASQUE64 = (1 << 64) - 1
_etat = 88172645463325252


def suivant():
    """xorshift64*, strictement identique a la version C."""
    global _etat
    e = _etat
    e ^= (e >> 12)
    e ^= (e << 25) & MASQUE64
    e ^= (e >> 27)
    _etat = e
    return (e * 2685821657736338717) & MASQUE64


def tirage(a, b):
    """Entier uniforme dans [a, b]."""
    etendue = (b - a) + 1
    return a + (suivant() % etendue)


def _vaut(arg, cle):
    prefixe = cle + "="
    if arg.startswith(prefixe):
        return arg[len(prefixe):]
    return None


def main(argv):
    global _etat
    n = 50
    cout_min = 5000
    cout_max = 500000
    votes_min = 10
    votes_max = 5000
    enveloppe = -1
    quartiers = 0
    moitie = False
    totale = False
    graine = 1
    sortie = None

    for a in argv[1:]:
        for cle, nom in (("--n", "n"), ("--graine", "graine"),
                         ("--quartiers", "quartiers"),
                         ("--cout-min", "cout_min"),
                         ("--cout-max", "cout_max"),
                         ("--votes-min", "votes_min"),
                         ("--votes-max", "votes_max")):
            v = _vaut(a, cle)
            if v is not None:
                valeur = int(v)
                if nom == "n":
                    n = valeur
                elif nom == "graine":
                    graine = valeur
                elif nom == "quartiers":
                    quartiers = valeur
                elif nom == "cout_min":
                    cout_min = valeur
                elif nom == "cout_max":
                    cout_max = valeur
                elif nom == "votes_min":
                    votes_min = valeur
                else:
                    votes_max = valeur
                break
        else:
            v = _vaut(a, "--sortie")
            if v is not None:
                sortie = v
                continue
            v = _vaut(a, "--enveloppe")
            if v is not None:
                if v == "moitie":
                    moitie = True
                elif v == "totale":
                    totale = True
                else:
                    enveloppe = int(v)
                continue
            sys.stderr.write("option inconnue : %s\n" % a)
            return 1

    if n < 0 or cout_min > cout_max or votes_min > votes_max:
        sys.stderr.write("parametres incoherents\n")
        return 1

    if graine:
        _etat = (graine * 6364136223846793005 + 1442695040888963407) & MASQUE64
    else:
        _etat = 88172645463325252
    for _ in range(10):
        suivant()                               # chauffe du generateur

    couts = []
    votes = []
    quart = []
    total = 0
    for _i in range(n):
        c = tirage(cout_min, cout_max)
        v = tirage(votes_min, votes_max)
        q = tirage(1, quartiers) if quartiers > 0 else 0
        couts.append(c)
        votes.append(v)
        quart.append(q)
        total += c
    # chaque quartier recoit au moins un projet (utile pour le bonus)
    if quartiers > 0 and n >= quartiers:
        for i in range(quartiers):
            quart[i] = i + 1

    if moitie:
        enveloppe = total // 2
    elif totale:
        enveloppe = total
    elif enveloppe < 0:
        enveloppe = total // 2

    if not totale and enveloppe >= total and n > 0:
        sys.stderr.write("attention : l'enveloppe (%d) couvre le cout total "
                         "(%d), le probleme perd son interet\n"
                         % (enveloppe, total))

    lignes = ["%d %d\n" % (n, enveloppe)]
    for i in range(n):
        if quartiers > 0:
            lignes.append("%d %d %d %d\n"
                          % (i + 1, couts[i], votes[i], quart[i]))
        else:
            lignes.append("%d %d %d\n" % (i + 1, couts[i], votes[i]))
    texte = "".join(lignes)
    if sortie:
        try:
            with open(sortie, "w") as f:
                f.write(texte)
        except OSError:
            sys.stderr.write("ecriture impossible : %s\n" % sortie)
            return 1
    else:
        sys.stdout.write(texte)

    sys.stderr.write("%d projets, cout total %d, enveloppe %d (%.1f %%)\n"
                     % (n, total, enveloppe,
                        100.0 * enveloppe / total if total > 0 else 0.0))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
