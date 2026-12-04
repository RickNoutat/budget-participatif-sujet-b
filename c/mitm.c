/* ============================================================================
 *  mitm.c - COMPLEMENT : recherche par rencontre au milieu
 *           (meet-in-the-middle, Horowitz & Sahni, 1974)
 *
 *  Cet algorithme ne figure ni dans les fiches B1-B3, ni dans le defi, ni
 *  dans les bonus du sujet B. Il est EXACT : il rend exactement la meme
 *  reponse que la recherche exhaustive, regle de departage comprise.
 *
 *  Le principe
 *  -----------
 *  La recherche exhaustive essaie les 2^n combinaisons. On coupe plutot les
 *  projets en deux moities et on enumere les 2^(n/2) sous-ensembles de
 *  chacune : deux listes bien plus courtes, dont le produit couvre pourtant
 *  toutes les combinaisons. Il reste a marier chaque sous-ensemble de la
 *  premiere moitie avec le MEILLEUR complement possible de la seconde, ce
 *  qu'une liste triee et une recherche dichotomique donnent en log.
 *
 *      2^50 = 1 125 899 906 842 624      combinaisons (exhaustif)
 *      2^25 = 33 554 432 deux fois       sous-ensembles (ici)
 *
 *  Pourquoi la reponse reste exactement la meme
 *  --------------------------------------------
 *  C'est le point delicat. La regle de departage n.3 dit : a votes et cout
 *  egaux, gagne la solution qui contient le plus petit identifiant parmi
 *  ceux ou les deux solutions different. Telle quelle, cette regle n'est pas
 *  monotone dans la valeur du masque : on ne peut donc pas comparer deux
 *  masques en comparant deux entiers, et on ne peut pas la decouper en deux.
 *
 *  Mais si on RENVERSE l'ordre des bits (le projet d'indice 0 devient le bit
 *  de poids fort), elle devient une simple comparaison d'entiers :
 *
 *      a bat b par la regle n.3   <=>   renverser(a) > renverser(b)
 *
 *  Preuve : soit i le plus petit indice ou a et b different. Dans les
 *  nombres renverses, i devient la position n-1-i, qui est la PLUS HAUTE
 *  position ou ils different. L'ordre des entiers est donc decide par ce
 *  bit-la, et renverser(a) > renverser(b) exactement quand a possede le
 *  projet i. CQFD.
 *
 *  Et le renversement se decoupe sur les deux moities :
 *
 *      renverser_n(A | B << h) = renverser_h(A) << (n-h) | renverser_(n-h)(B)
 *
 *  La regle n.3 devient donc lexicographique : d'abord la moitie A, puis la
 *  moitie B. C'est ce qui autorise a chercher, pour une moitie A fixee, le
 *  meilleur complement B sans jamais se tromper de departage.
 *
 *  Complexite
 *  ----------
 *  Temps   : O(2^(n/2) * n)   -- enumeration, tri, puis une dichotomie par
 *                                sous-ensemble de la premiere moitie.
 *  Memoire : O(2^(n/2))       -- seule la seconde moitie est stockee.
 *
 *  A comparer a O(2^n * n) et O(n) pour la recherche exhaustive : on echange
 *  de la memoire contre un exposant divise par deux.
 *
 *  OPERATIONS : nombre de sous-ensembles enumeres dans les deux moities,
 *               plus le nombre d'etapes de recherche dichotomique. Le cout
 *               du tri n'est pas compte, par coherence avec le glouton, ou
 *               le pseudo-code du sujet ne compte pas non plus son tri.
 *
 *  Source : Ellis Horowitz et Sartaj Sahni, "Computing Partitions with
 *  Applications to the Knapsack Problem", Journal of the ACM, volume 21,
 *  numero 2, avril 1974, pages 277-292.
 * ==========================================================================*/
#include "projet.h"

#include <stdlib.h>
#include <string.h>

/* Un sous-ensemble de la moitie stockee.
 * cle est le masque a bits renverses : la comparer suffit a appliquer la
 * regle de departage n.3 (voir l'en-tete). */
typedef struct {
    long long          cout;
    long long          votes;
    unsigned long long cle;
} Bout;

/* Renverse les "largeur" bits de poids faible de m. */
static unsigned long long renverser(unsigned long long m, int largeur)
{
    unsigned long long r = 0ULL;
    int i;
    for (i = 0; i < largeur; i++)
        if ((m >> i) & 1ULL)
            r |= 1ULL << (largeur - 1 - i);
    return r;
}

/* Indice du bit de poids le plus faible d'une valeur non nulle. */
static int indice_bit_bas(unsigned long long v)
{
    int j = 0;
    while (((v >> j) & 1ULL) == 0ULL) j++;
    return j;
}

/* La regle de departage complete, sur un triplet (votes, cout, cle).
 * Renvoie 1 si le premier triplet est strictement meilleur. */
static int triplet_mieux(long long v1, long long c1, unsigned long long k1,
                         long long v2, long long c2, unsigned long long k2)
{
    if (v1 != v2) return v1 > v2;
    if (c1 != c2) return c1 < c2;
    return k1 > k2;
}

/* Tri de la moitie stockee : cout croissant, puis la regle de departage
 * elle-meme (votes decroissants, puis masque renverse decroissant).
 *
 * Pourquoi un ordre TOTAL, alors que le cout seul suffirait a trouver la
 * bonne reponse ? Parce que deux sous-ensembles de meme cout sortiraient
 * sinon dans un ordre laisse au tri, donc different en C et en Python. Le
 * nombre de records changerait, et avec lui le nombre d'etapes de
 * dichotomie : les deux langages n'afficheraient plus le meme OPERATIONS,
 * et on perdrait le seul outil qui prouve qu'ils font le meme travail. */
static int comparer_bouts(const void *a, const void *b)
{
    const Bout *x = (const Bout *)a;
    const Bout *y = (const Bout *)b;
    if (x->cout  != y->cout)  return x->cout  < y->cout  ? -1 : 1;
    if (x->votes != y->votes) return x->votes > y->votes ? -1 : 1;
    if (x->cle   != y->cle)   return x->cle   > y->cle   ? -1 : 1;
    return 0;
}

int algo_mitm(const Instance *inst, Solution *sol, size_t memoire_max)
{
    Bout *bouts = NULL;
    unsigned long long taille_b, m, i_a, taille_a;
    unsigned long long meilleur_masque = 0ULL, meilleure_cle = 0ULL;
    long long meilleurs_votes = -1, meilleur_cout = 0;
    size_t besoin, nb_records;
    int n = inst->n, h, hb, i, j;
    long long cout_a, votes_a;
    unsigned long long masque_a, rev_a;
    double t0;

    sol->operations = 0;
    sol->complet = 1;
    memset(sol->pris, 0, (size_t)(n > 0 ? n : 1));

    /* La moitie A est parcourue en flux, la moitie B est stockee : on range
     * donc la PLUS PETITE moitie en memoire. */
    h  = (n + 1) / 2;        /* moitie A : indices 0 .. h-1      */
    hb = n - h;              /* moitie B : indices h .. n-1      */

    if (n > 63) {
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "refus : au-dela de 63 projets le masque ne tient plus dans "
                 "un entier 64 bits (essayez backtracking ou pd-eco)");
        return -1;
    }

    taille_a = 1ULL << h;
    taille_b = 1ULL << hb;
    besoin = (size_t)taille_b * sizeof(Bout);
    if (besoin > memoire_max) {
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "refus : la moitie stockee compte 2^%d = %llu sous-ensembles, "
                 "soit %.1f Mo (limite %.1f Mo ; essayez backtracking ou "
                 "pd-eco)", hb, taille_b,
                 (double)besoin / 1048576.0,
                 (double)memoire_max / 1048576.0);
        return -1;
    }

    bouts = (Bout *)malloc(besoin);
    if (bouts == NULL) {
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "memoire insuffisante (%.1f Mo demandes)",
                 (double)besoin / 1048576.0);
        return -1;
    }

    t0 = chrono_ms();

    /* ---- 1. enumerer la moitie B -------------------------------------
     * Le cout et les votes du masque m se deduisent de ceux de m prive de
     * son bit le plus bas, deja calcule : une addition par sous-ensemble.
     * Le masque renverse se deduit de la meme facon, le renversement etant
     * lineaire bit par bit. */
    bouts[0].cout = 0;
    bouts[0].votes = 0;
    bouts[0].cle = 0ULL;
    sol->operations++;
    for (m = 1; m < taille_b; m++) {
        unsigned long long bas = m & (~m + 1ULL);
        j = indice_bit_bas(bas);
        bouts[m].cout  = bouts[m ^ bas].cout  + inst->projets[h + j].cout_calc;
        bouts[m].votes = bouts[m ^ bas].votes + inst->projets[h + j].votes;
        bouts[m].cle   = bouts[m ^ bas].cle | (1ULL << (hb - 1 - j));
        sol->operations++;
    }

    /* ---- 2. trier par cout, puis ne garder que les records -----------
     * Apres le tri, on balaie une fois en gardant la meilleure valeur vue
     * jusqu'ici. On ne conserve que les sous-ensembles qui AMELIORENT ce
     * record : entre deux records, la reponse ne change pas. Le tableau
     * compacte est la frontiere des meilleurs complements, et il est en
     * general bien plus court que 2^(n/2).
     *
     * Le cout d'un record joue deux roles a la fois : c'est le cout de la
     * solution, et c'est le seuil a partir duquel elle devient accessible. */
    qsort(bouts, (size_t)taille_b, sizeof(Bout), comparer_bouts);

    nb_records = 0;
    for (m = 0; m < taille_b; m++) {
        if (nb_records == 0
            || triplet_mieux(bouts[m].votes, bouts[m].cout, bouts[m].cle,
                             bouts[nb_records - 1].votes,
                             bouts[nb_records - 1].cout,
                             bouts[nb_records - 1].cle)) {
            bouts[nb_records] = bouts[m];      /* ecriture <= lecture */
            nb_records++;
        }
    }

    /* ---- 3. parcourir la moitie A et marier --------------------------
     * On enumere les sous-ensembles de A en code de Gray : deux masques
     * consecutifs ne different que d'un bit, donc le cout et les votes se
     * mettent a jour en une addition. L'ordre d'enumeration n'a aucune
     * importance : la comparaison finale est un ordre TOTAL, donc le
     * resultat ne depend pas de l'ordre ou on rencontre les candidats. */
    masque_a = 0ULL;
    rev_a = 0ULL;
    cout_a = 0;
    votes_a = 0;

    for (i_a = 0; i_a < taille_a; i_a++) {
        sol->operations++;                   /* un sous-ensemble de A */

        if (i_a > 0) {
            j = indice_bit_bas(i_a);         /* le bit qui bascule */
            masque_a ^= 1ULL << j;
            if ((masque_a >> j) & 1ULL) {
                cout_a  += inst->projets[j].cout_calc;
                votes_a += inst->projets[j].votes;
                rev_a   |= 1ULL << (h - 1 - j);
            } else {
                cout_a  -= inst->projets[j].cout_calc;
                votes_a -= inst->projets[j].votes;
                rev_a   &= ~(1ULL << (h - 1 - j));
            }
        }

        if (cout_a > inst->enveloppe_calc) continue;

        {
            /* Dernier record dont le cout tient dans ce qui reste. Le record
             * 0 est le sous-ensemble vide, de cout nul : la recherche trouve
             * donc toujours au moins lui. */
            long long reste = inst->enveloppe_calc - cout_a;
            size_t bas = 0, haut = nb_records - 1, trouve = 0;

            while (bas <= haut) {
                size_t milieu = bas + (haut - bas) / 2;
                sol->operations++;           /* une etape de dichotomie */
                if (bouts[milieu].cout <= reste) {
                    trouve = milieu;
                    bas = milieu + 1;
                } else {
                    if (milieu == 0) break;
                    haut = milieu - 1;
                }
            }

            {
                long long votes = votes_a + bouts[trouve].votes;
                long long cout  = cout_a  + bouts[trouve].cout;
                unsigned long long cle = (rev_a << hb) | bouts[trouve].cle;

                if (meilleurs_votes < 0
                    || triplet_mieux(votes, cout, cle,
                                     meilleurs_votes, meilleur_cout,
                                     meilleure_cle)) {
                    meilleurs_votes = votes;
                    meilleur_cout   = cout;
                    meilleure_cle   = cle;
                    meilleur_masque = masque_a
                        | (renverser(bouts[trouve].cle, hb) << h);
                }
            }
        }
    }

    for (i = 0; i < n; i++)
        sol->pris[i] = (unsigned char)((meilleur_masque >> i) & 1ULL);

    sol->temps_ms = chrono_ms() - t0;
    sol->memoire_octets = besoin;
    free(bouts);
    solution_recalculer(inst, sol);
    return 0;
}
