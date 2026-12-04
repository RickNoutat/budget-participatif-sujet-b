/* ============================================================================
 *  quartiers.c - BONUS : contrainte "chaque quartier obtient au moins un
 *  projet", resolue exactement par programmation dynamique.
 *
 *  Principe
 *  --------
 *  On traite les quartiers l'un apres l'autre. Pendant le traitement du
 *  quartier q on manipule deux couches, indexees par le montant m :
 *      P[m] : tous les quartiers precedents sont servis, aucun projet du
 *             quartier q n'est encore pris ;
 *      A[m] : tous les quartiers precedents sont servis ET au moins un
 *             projet du quartier q est pris.
 *  Pour un projet p du quartier q :
 *      A'[m] = max( A[m],                 ... on ne prend pas p
 *                   A[m - cout] + votes,  ... p s'ajoute au quartier deja servi
 *                   P[m - cout] + votes ) ... p est le premier du quartier
 *  A la fin du quartier, A devient le P du quartier suivant.
 *
 *  Complexite : O(n * M), exactement comme le sac a dos sans contrainte.
 *  On memorise 2 bits par case (quel choix a gagne) pour retrouver la liste
 *  des projets.
 *
 *  Note sur la regle de departage : l'ordre de traitement est
 *  (quartier croissant, puis identifiant croissant), pas l'ordre global des
 *  identifiants. A votes ET cout egaux, la combinaison rendue peut donc
 *  differer de celle de la recherche exhaustive ; VOTES et COUT, eux, sont
 *  toujours identiques.
 * ==========================================================================*/
#include "projet.h"

#include <stdlib.h>
#include <string.h>

#define INACCESSIBLE (-1LL)

typedef struct { int q; long long id; int idx; } Cle;

static int comparer_cle(const void *a, const void *b)
{
    const Cle *x = (const Cle *)a, *y = (const Cle *)b;
    if (x->q != y->q) return (x->q < y->q) ? -1 : 1;
    if (x->id < y->id) return -1;
    if (x->id > y->id) return 1;
    return 0;
}

static void code_ecrire(unsigned char *codes, size_t pos, unsigned char val)
{
    size_t o = pos >> 2;
    int d = (int)((pos & 3) * 2);
    codes[o] = (unsigned char)((codes[o] & ~(3u << d)) | ((val & 3u) << d));
}

static unsigned char code_lire(const unsigned char *codes, size_t pos)
{
    return (unsigned char)((codes[pos >> 2] >> ((pos & 3) * 2)) & 3u);
}

int algo_pd_quartiers(const Instance *inst, Solution *sol, size_t memoire_max)
{
    long long M = inst->enveloppe_calc;
    long long *VP = NULL, *CP = NULL, *VA = NULL, *CA = NULL;
    unsigned char *codes = NULL;
    Cle *cles = NULL;
    size_t largeur, taille_codes, m;
    int n = inst->n, q, k, etape;
    double besoin, t0;

    sol->operations = 0;
    sol->complet = 1;
    memset(sol->pris, 0, (size_t)(n > 0 ? n : 1));

    if (inst->nb_quartiers == 0) {           /* rien a couvrir */
        solution_recalculer(inst, sol);
        return 0;
    }

    largeur = (size_t)M + 1;
    besoin = 4.0 * ((double)M + 1.0) * (double)sizeof(long long)
           + ((double)n * ((double)M + 1.0)) / 4.0;
    if (besoin > (double)memoire_max) {
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "refus : il faudrait %.1f Mo (limite %.1f Mo ; "
                 "essayez --arrondi=1000)",
                 besoin / 1048576.0, (double)memoire_max / 1048576.0);
        return -1;
    }

    taille_codes = ((size_t)n * largeur + 3) / 4;
    VP    = (long long *)malloc(largeur * sizeof(long long));
    CP    = (long long *)malloc(largeur * sizeof(long long));
    VA    = (long long *)malloc(largeur * sizeof(long long));
    CA    = (long long *)malloc(largeur * sizeof(long long));
    codes = (unsigned char *)calloc(taille_codes > 0 ? taille_codes : 1, 1);
    cles  = (Cle *)malloc((size_t)(n > 0 ? n : 1) * sizeof(Cle));
    if (!VP || !CP || !VA || !CA || !codes || !cles) {
        free(VP); free(CP); free(VA); free(CA); free(codes); free(cles);
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message), "memoire insuffisante");
        return -1;
    }

    for (k = 0; k < n; k++) {
        cles[k].q   = inst->projets[k].q_idx;
        cles[k].id  = inst->projets[k].id;
        cles[k].idx = k;
    }
    if (n > 1) qsort(cles, (size_t)n, sizeof(Cle), comparer_cle);

    t0 = chrono_ms();

    /* cles est trie par (quartier, identifiant) : les projets d'un meme
     * quartier occupent donc une plage continue, et l'etape de la
     * programmation dynamique porte le meme numero que la position dans
     * cles. */
    for (m = 0; m < largeur; m++) { VP[m] = 0; CP[m] = 0; }

    etape = 0;
    for (q = 0; q < inst->nb_quartiers; q++) {
        int debut_q = etape;
        for (m = 0; m < largeur; m++) { VA[m] = INACCESSIBLE; CA[m] = 0; }

        while (etape < n && cles[etape].q == q) {
            int p = cles[etape].idx;
            long long c = inst->projets[p].cout_calc;
            long long v = inst->projets[p].votes;
            size_t base = (size_t)etape * largeur;

            /* m decroissant : chaque projet n'est utilise qu'une fois */
            for (m = largeur; m-- > 0; ) {
                long long mv = VA[m], mc = CA[m];
                unsigned char choix = 0;
                sol->operations++;
                if (c <= (long long)m) {
                    size_t mp = m - (size_t)c;
                    if (VA[mp] != INACCESSIBLE) {
                        long long vt = VA[mp] + v, ct = CA[mp] + c;
                        if (mv == INACCESSIBLE || vt > mv
                            || (vt == mv && ct <= mc)) {
                            mv = vt; mc = ct; choix = 1;
                        }
                    }
                    if (VP[mp] != INACCESSIBLE) {
                        long long vt = VP[mp] + v, ct = CP[mp] + c;
                        if (mv == INACCESSIBLE || vt > mv
                            || (vt == mv && ct <= mc)) {
                            mv = vt; mc = ct; choix = 2;
                        }
                    }
                }
                VA[m] = mv; CA[m] = mc;
                code_ecrire(codes, base + m, choix);
            }
            etape++;
        }
        (void)debut_q;
        memcpy(VP, VA, largeur * sizeof(long long));
        memcpy(CP, CA, largeur * sizeof(long long));
    }

    sol->temps_ms = chrono_ms() - t0;
    sol->memoire_octets = 4 * largeur * sizeof(long long) + taille_codes;

    if (VP[M] == INACCESSIBLE) {
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "aucune selection ne finance au moins un projet par quartier "
                 "sans depasser l'enveloppe");
        solution_recalculer(inst, sol);
        free(VP); free(CP); free(VA); free(CA); free(codes); free(cles);
        return -1;
    }

    /* Remontee : quartiers du dernier au premier. Dans un quartier on
     * parcourt ses etapes a l'envers jusqu'au code 2, qui signale le premier
     * projet pris du quartier et fait basculer sur le quartier precedent. */
    {
        long long reste = M;
        int k2 = n - 1;
        for (q = inst->nb_quartiers - 1; q >= 0; q--) {
            int saute = 0;
            while (k2 >= 0 && cles[k2].q == q) {
                int p = cles[k2].idx;
                unsigned char choix =
                    code_lire(codes, (size_t)k2 * largeur + (size_t)reste);
                k2--;
                if (choix == 0) continue;
                sol->pris[p] = 1;
                reste -= inst->projets[p].cout_calc;
                if (choix == 2) { saute = 1; break; }
            }
            if (!saute) {
                sol->complet = 0;
                snprintf(sol->message, sizeof(sol->message),
                         "erreur interne : remontee incoherente (quartier %d)", q);
                break;
            }
            /* on saute les etapes restantes du quartier q */
            while (k2 >= 0 && cles[k2].q == q) k2--;
        }
    }

    solution_recalculer(inst, sol);
    free(VP); free(CP); free(VA); free(CA); free(codes); free(cles);
    return 0;
}
