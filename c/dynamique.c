/* ============================================================================
 *  dynamique.c - Approche 3 (fiche B3), approfondissement
 *
 *  meilleur[i][m] = meilleur total de votes atteignable avec les i premiers
 *  projets et une enveloppe de m. Deux choix pour le projet i :
 *      - on ne le prend pas  : meilleur[i-1][m]
 *      - on le prend s'il rentre : meilleur[i-1][m - cout] + votes
 *
 *  Deux details par rapport a la fiche :
 *
 *  1. On remplit le tableau en traitant les projets du PLUS GRAND au plus
 *     petit identifiant. La remontee parcourt donc les projets du plus petit
 *     au plus grand identifiant, ce qui permet d'appliquer directement la
 *     regle de departage n.3 (voir README) : a votes et cout egaux, on
 *     prefere la combinaison qui contient le plus petit identifiant.
 *
 *  2. On stocke en parallele le cout minimal cout[i][m] qui atteint
 *     meilleur[i][m], pour appliquer la regle n.2 (a votes egaux, le moins
 *     cher gagne).
 *
 *  Complexite : O(n * M) en temps comme en memoire, avec M l'enveloppe.
 *  C'est pseudo-polynomial : le cout depend de la VALEUR de l'enveloppe,
 *  pas seulement du nombre de projets.
 *
 *  OPERATIONS : nombre de cases calculees par la recurrence, soit n*(M+1).
 * ==========================================================================*/
#include "projet.h"

#include <stdlib.h>
#include <string.h>

/* ---------------------------------------------------------------------------
 *  Version "fiche" : tableau complet, lisible, remontee explicite.
 * ------------------------------------------------------------------------*/
int algo_pd(const Instance *inst, Solution *sol, size_t memoire_max)
{
    long long M = inst->enveloppe_calc;
    long long *V = NULL, *C = NULL;
    size_t largeur, i, m;
    int n = inst->n, p;
    double besoin, t0;

    sol->operations = 0;
    sol->complet = 1;
    memset(sol->pris, 0, (size_t)(n > 0 ? n : 1));

    besoin = ((double)n + 1.0) * ((double)M + 1.0) * (double)(2 * sizeof(long long));
    if (besoin > (double)memoire_max) {
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "refus : le tableau fait %d x %lld cases, soit %.1f Mo "
                 "(limite %.1f Mo ; essayez l'algorithme pd-eco "
                 "ou l'option --arrondi=1000)",
                 n + 1, M + 1, besoin / 1048576.0,
                 (double)memoire_max / 1048576.0);
        return -1;
    }

    largeur = (size_t)M + 1;
    V = (long long *)malloc(((size_t)n + 1) * largeur * sizeof(long long));
    C = (long long *)malloc(((size_t)n + 1) * largeur * sizeof(long long));
    if (!V || !C) {
        free(V); free(C);
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "memoire insuffisante pour le tableau (%.1f Mo)",
                 besoin / 1048576.0);
        return -1;
    }

    t0 = chrono_ms();

    /* ligne 0 : aucun projet traite */
    for (m = 0; m < largeur; m++) { V[m] = 0; C[m] = 0; }

    for (i = 1; i <= (size_t)n; i++) {
        long long c, v;
        const long long *Vp = V + (i - 1) * largeur;
        const long long *Cp = C + (i - 1) * largeur;
        long long *Vi = V + i * largeur;
        long long *Ci = C + i * largeur;

        p = n - (int)i;                     /* identifiants decroissants */
        c = inst->projets[p].cout_calc;
        v = inst->projets[p].votes;

        for (m = 0; m < largeur; m++) {
            long long vs = Vp[m], cs = Cp[m];
            if (c <= (long long)m) {
                long long vt = Vp[m - c] + v;
                long long ct = Cp[m - c] + c;
                if (vt > vs || (vt == vs && ct < cs)) { vs = vt; cs = ct; }
            }
            Vi[m] = vs;
            Ci[m] = cs;
            sol->operations++;
        }
    }

    /* remontee : du plus petit au plus grand identifiant */
    {
        long long reste = M;
        for (i = (size_t)n; i >= 1; i--) {
            long long c, v;
            const long long *Vp = V + (i - 1) * largeur;
            const long long *Cp = C + (i - 1) * largeur;
            const long long *Vi = V + i * largeur;
            const long long *Ci = C + i * largeur;

            p = n - (int)i;
            c = inst->projets[p].cout_calc;
            v = inst->projets[p].votes;

            if (c <= reste
                && Vp[reste - c] + v == Vi[reste]
                && Cp[reste - c] + c == Ci[reste]) {
                sol->pris[p] = 1;
                reste -= c;
            }
        }
    }

    sol->temps_ms = chrono_ms() - t0;
    sol->memoire_octets = ((size_t)n + 1) * largeur * 2 * sizeof(long long);
    solution_recalculer(inst, sol);
    free(V);
    free(C);
    return 0;
}

/* ---------------------------------------------------------------------------
 *  BONUS memoire : on ne garde que deux lignes de valeurs, plus un bit par
 *  case pour savoir si le projet a ete pris. La memoire passe de
 *  16 * n * M octets a  32 * M + n * M / 8  octets, soit environ 128 fois
 *  moins quand n est grand, tout en retrouvant la liste des projets.
 *  Le resultat est rigoureusement identique a celui de algo_pd.
 * ------------------------------------------------------------------------*/
int algo_pd_eco(const Instance *inst, Solution *sol, size_t memoire_max)
{
    long long M = inst->enveloppe_calc;
    long long *Vp = NULL, *Cp = NULL, *Vi = NULL, *Ci = NULL;
    unsigned char *bits = NULL;
    size_t largeur, nb_bits, taille_bits, i, m;
    int n = inst->n, p;
    double besoin, t0;

    sol->operations = 0;
    sol->complet = 1;
    memset(sol->pris, 0, (size_t)(n > 0 ? n : 1));

    largeur = (size_t)M + 1;
    besoin = 4.0 * ((double)M + 1.0) * (double)sizeof(long long)
           + ((double)n * ((double)M + 1.0)) / 8.0;
    if (besoin > (double)memoire_max) {
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "refus : il faudrait %.1f Mo (limite %.1f Mo ; "
                 "essayez --arrondi=1000)",
                 besoin / 1048576.0, (double)memoire_max / 1048576.0);
        return -1;
    }

    nb_bits = (size_t)n * largeur;
    taille_bits = (nb_bits + 7) / 8;
    Vp = (long long *)calloc(largeur, sizeof(long long));
    Cp = (long long *)calloc(largeur, sizeof(long long));
    Vi = (long long *)calloc(largeur, sizeof(long long));
    Ci = (long long *)calloc(largeur, sizeof(long long));
    bits = (unsigned char *)calloc(taille_bits > 0 ? taille_bits : 1, 1);
    if (!Vp || !Cp || !Vi || !Ci || !bits) {
        free(Vp); free(Cp); free(Vi); free(Ci); free(bits);
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "memoire insuffisante (%.1f Mo demandes)", besoin / 1048576.0);
        return -1;
    }

    t0 = chrono_ms();

    for (i = 1; i <= (size_t)n; i++) {
        long long c, v;
        size_t base = (i - 1) * largeur;

        p = n - (int)i;
        c = inst->projets[p].cout_calc;
        v = inst->projets[p].votes;

        for (m = 0; m < largeur; m++) {
            long long vs = Vp[m], cs = Cp[m];
            if (c <= (long long)m) {
                long long vt = Vp[m - c] + v;
                long long ct = Cp[m - c] + c;
                /* a egalite parfaite on prefere prendre : regle n.3 */
                if (vt > vs || (vt == vs && ct <= cs)) {
                    vs = vt; cs = ct;
                    bits[(base + m) >> 3] |= (unsigned char)(1u << ((base + m) & 7));
                }
            }
            Vi[m] = vs;
            Ci[m] = cs;
            sol->operations++;
        }
        { long long *t;
          t = Vp; Vp = Vi; Vi = t;
          t = Cp; Cp = Ci; Ci = t; }
    }

    {
        long long reste = M;
        for (i = (size_t)n; i >= 1; i--) {
            size_t pos = (i - 1) * largeur + (size_t)reste;
            p = n - (int)i;
            if (bits[pos >> 3] & (unsigned char)(1u << (pos & 7))) {
                sol->pris[p] = 1;
                reste -= inst->projets[p].cout_calc;
            }
        }
    }

    sol->temps_ms = chrono_ms() - t0;
    sol->memoire_octets = 4 * largeur * sizeof(long long) + taille_bits;
    solution_recalculer(inst, sol);
    free(Vp); free(Cp); free(Vi); free(Ci); free(bits);
    return 0;
}
