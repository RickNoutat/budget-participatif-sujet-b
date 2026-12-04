"""
modele.py : types communs et constantes.

Equivalent de src/projet.h dans l'implementation C. Les deux versions
partagent exactement les memes structures de donnees et les memes
conventions, de facon que leurs sorties soient comparables ligne a ligne.

Tous les calculs se font sur des entiers. En C ce sont des `long long`
(64 bits) imposes par le sujet ; en Python les entiers sont de taille
arbitraire, donc la contrainte 64 bits est verifiee explicitement a la
lecture du fichier (voir entree_sortie.lire_entiers) pour que les deux
implementations refusent exactement les memes entrees.
"""

VERSION_PROJET = "1.0"

# Codes de retour du programme (identiques a ceux du C).
SORTIE_OK = 0
SORTIE_USAGE = 1
SORTIE_ENTREE = 2   # fichier d'entree invalide
SORTIE_REFUS = 3    # calcul refuse (trop long / trop de RAM)
SORTIE_VERIF = 4    # l'auto-verification a echoue

# Modes d'arrondi des couts.
ARRONDI_PROCHE = 0
ARRONDI_INF = 1
ARRONDI_SUP = 2

# Bornes de l'entier 64 bits signe du C.
MIN_I64 = -(1 << 63)
MAX_I64 = (1 << 63) - 1


class EntreeInvalide(Exception):
    """Fichier d'entree refuse : correspond au code de retour 2."""


class Projet:
    """Un projet du budget participatif.

    quartier vaut -1 quand le fichier ne contient pas la 4e colonne.
    q_idx est l'indice compact du quartier (0 .. nb_quartiers-1).
    cout_calc est le cout utilise par les algorithmes : il vaut cout sans
    arrondi, et le cout exprime en unites de `pas` avec --arrondi.
    """

    __slots__ = ("id", "cout", "votes", "cout_calc", "quartier", "q_idx")

    def __init__(self, ident, cout, votes, quartier=-1):
        self.id = ident
        self.cout = cout
        self.votes = votes
        self.cout_calc = cout
        self.quartier = quartier
        self.q_idx = 0


class Instance:
    """Une instance du probleme.

    Les projets sont tries par identifiant croissant des la lecture : c'est
    l'ordre canonique utilise par la regle de departage (voir README).
    """

    __slots__ = ("projets", "n", "enveloppe", "enveloppe_calc", "pas",
                 "avec_quartiers", "nb_quartiers", "contrainte_quartiers")

    def __init__(self):
        self.projets = []
        self.n = 0
        self.enveloppe = 0
        self.enveloppe_calc = 0
        self.pas = 1
        self.avec_quartiers = False
        self.nb_quartiers = 0
        self.contrainte_quartiers = False


class Solution:
    """Une solution produite par un algorithme.

    pris[i] vaut 1 si le projet d'indice i (ordre des identifiants
    croissants) est finance.

    memoire_octets est la memoire des tableaux de travail de l'algorithme.
    Elle est calculee avec la meme formule qu'en C : la version Python
    utilise `array('q')` et `bytearray`, dont l'occupation reelle est la
    meme qu'un tableau de `long long` ou d'octets en C, donc les deux
    chiffres sont directement comparables.
    """

    __slots__ = ("votes", "cout", "pris", "nb_pris", "n", "operations",
                 "temps_ms", "memoire_octets", "complet", "message")

    def __init__(self, n):
        self.votes = 0
        self.cout = 0
        self.pris = bytearray(n if n > 0 else 1)
        self.nb_pris = 0
        self.n = n
        self.operations = 0
        self.temps_ms = 0.0
        self.memoire_octets = 0
        self.complet = True
        self.message = ""

    def remettre_a_zero(self):
        """Remet la selection a vide, comme le memset du C."""
        for i in range(len(self.pris)):
            self.pris[i] = 0
        self.votes = 0
        self.cout = 0
        self.nb_pris = 0
        self.operations = 0
        self.complet = True
