/* ============================================================================
 *  glouton.c - Approche 1 (fiche B1)
 *
 *  On trie les projets du plus rentable au moins rentable (votes par euro,
 *  compare par produit en croix), puis on les prend dans cet ordre tant
 *  qu'ils rentrent dans l'enveloppe. On ne revient jamais en arriere.
 *
 *  Complexite : O(n log n) pour le tri, O(n) pour le parcours.
 *  OPERATIONS  : nombre de projets examines (comme dans le pseudo-code du
 *                sujet ; le cout du tri n'y est pas compte).
 * ==========================================================================*/
#include "projet.h"

#include <stdlib.h>
#include <string.h>

void algo_glouton(const Instance *inst, Solution *sol)
{
    int *ordre;
    long long reste;
    int k, i;
    double t0;

    sol->operations = 0;
    sol->votes = 0;
    sol->cout = 0;
    sol->nb_pris = 0;
    sol->complet = 1;
    memset(sol->pris, 0, (size_t)(inst->n > 0 ? inst->n : 1));

    if (inst->n == 0) {
        sol->memoire_octets = 0;
        sol->temps_ms = 0.0;
        return;
    }

    ordre = (int *)malloc((size_t)inst->n * sizeof(int));
    if (!ordre) {
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message), "memoire insuffisante");
        return;
    }

    t0 = chrono_ms();

    trier_par_ratio(inst, ordre);

    reste = inst->enveloppe_calc;
    for (k = 0; k < inst->n; k++) {
        i = ordre[k];
        sol->operations++;                       /* un projet examine */
        if (inst->projets[i].cout_calc <= reste) {
            sol->pris[i] = 1;
            reste -= inst->projets[i].cout_calc;
        }
    }

    sol->temps_ms = chrono_ms() - t0;
    /* tableau d'ordre + tableau temporaire du tri */
    sol->memoire_octets = (size_t)inst->n * (sizeof(int) + 32);

    solution_recalculer(inst, sol);
    free(ordre);
}

/* ---------------------------------------------------------------------------
 *  BONUS : glouton sous contrainte "au moins un projet par quartier".
 *
 *  Passe 1 : on reserve le projet LE MOINS CHER de chaque quartier (a cout
 *            egal, le plus petit identifiant). La somme de ces couts est un
 *            minorant du cout de toute solution valide : si elle depasse
 *            l'enveloppe, c'est qu'aucune solution n'existe, et le glouton
 *            peut le dire avec certitude.
 *  Passe 2 : glouton habituel sur les projets restants.
 *
 *  Reste une heuristique : le total de votes n'est pas garanti optimal
 *  (voir README).
 * ------------------------------------------------------------------------*/
void algo_glouton_quartiers(const Instance *inst, Solution *sol)
{
    int *ordre;
    int *choix_q;            /* projet reserve pour chaque quartier */
    long long reste;
    int k, i, q;
    double t0;

    sol->operations = 0;
    sol->complet = 1;
    memset(sol->pris, 0, (size_t)(inst->n > 0 ? inst->n : 1));

    if (inst->n == 0) {
        if (inst->nb_quartiers > 0) {
            sol->complet = 0;
            snprintf(sol->message, sizeof(sol->message),
                     "aucun projet : la contrainte de quartiers est "
                     "impossible a satisfaire");
        }
        solution_recalculer(inst, sol);
        return;
    }

    ordre   = (int *)malloc((size_t)inst->n * sizeof(int));
    choix_q = (int *)malloc((size_t)(inst->nb_quartiers > 0 ?
                                     inst->nb_quartiers : 1) * sizeof(int));
    if (!ordre || !choix_q) {
        free(ordre); free(choix_q);
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message), "memoire insuffisante");
        return;
    }

    t0 = chrono_ms();
    trier_par_ratio(inst, ordre);
    reste = inst->enveloppe_calc;

    /* passe 1 : le projet le moins cher de chaque quartier */
    for (q = 0; q < inst->nb_quartiers; q++) choix_q[q] = -1;
    for (i = 0; i < inst->n; i++) {
        sol->operations++;
        q = inst->projets[i].q_idx;
        if (choix_q[q] < 0
            || inst->projets[i].cout_calc < inst->projets[choix_q[q]].cout_calc)
            choix_q[q] = i;          /* projets deja tries par identifiant */
    }
    for (q = 0; q < inst->nb_quartiers; q++) {
        if (choix_q[q] < 0) continue;
        reste -= inst->projets[choix_q[q]].cout_calc;
        sol->pris[choix_q[q]] = 1;
    }
    if (reste < 0) {
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "impossible : financer le projet le moins cher de chaque "
                 "quartier coute deja plus que l'enveloppe");
        memset(sol->pris, 0, (size_t)inst->n);
        sol->temps_ms = chrono_ms() - t0;
        solution_recalculer(inst, sol);
        free(ordre); free(choix_q);
        return;
    }

    /* passe 2 : glouton classique sur le reste */
    for (k = 0; k < inst->n; k++) {
        i = ordre[k];
        sol->operations++;
        if (!sol->pris[i] && inst->projets[i].cout_calc <= reste) {
            sol->pris[i] = 1;
            reste -= inst->projets[i].cout_calc;
        }
    }

    sol->temps_ms = chrono_ms() - t0;
    sol->memoire_octets = (size_t)inst->n * (sizeof(int) + 32)
                        + (size_t)inst->nb_quartiers * sizeof(int);
    solution_recalculer(inst, sol);
    free(ordre);
    free(choix_q);
}
