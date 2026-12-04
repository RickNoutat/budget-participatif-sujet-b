/* ============================================================================
 *  exhaustif.c - Approche 2 (fiche B2)
 *
 *  On enumere les 2^n combinaisons. Chaque combinaison est un masque binaire :
 *  le bit i vaut 1 quand le projet d'indice i est finance.
 *
 *  Complexite : O(2^n * n) en temps, O(n) en memoire.
 *  OPERATIONS  : nombre de combinaisons testees (2^n).
 *
 *  Au-dela de n_max projets (30 par defaut) le calcul est refuse : le
 *  programme affiche a la place une estimation du temps necessaire, mesuree
 *  sur la machine courante. L'option --force passe outre.
 * ==========================================================================*/
#include "projet.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>

/* Depart entre deux masques a votes et cout egaux : gagne celui qui contient
 * le projet de plus petit indice parmi ceux ou les deux different.
 * (indice 0 = plus petit identifiant, voir README)                        */
static int masque_mieux(unsigned long long a, unsigned long long b)
{
    unsigned long long d = a ^ b;
    if (d == 0ULL) return 0;
    d &= (~d + 1ULL);                 /* bit de poids le plus faible */
    return (a & d) != 0ULL;
}

/* Logarithme decimal de la duree estimee de l'enumeration complete, mesure
 * a partir d'un echantillon reellement execute sur les donnees. On raisonne
 * en logarithme parce que 2^5000 ne tient dans aucun type flottant.      */
static double estimer_log10_secondes(const Instance *inst,
                                     unsigned long long echantillon)
{
    unsigned long long masque;
    double t0, dt;
    int i, n = inst->n;
    volatile long long puits = 0;

    t0 = chrono_ms();
    for (masque = 0; masque < echantillon; masque++) {
        long long cout = 0, votes = 0;
        for (i = 0; i < n && i < 63; i++) {
            if ((masque >> i) & 1ULL) {
                cout  += inst->projets[i].cout_calc;
                votes += inst->projets[i].votes;
            }
        }
        if (cout <= inst->enveloppe_calc) puits += votes;
    }
    dt = (chrono_ms() - t0) / 1000.0;
    (void)puits;
    if (dt <= 0.0) dt = 1e-6;
    return log10(dt / (double)echantillon) + (double)n * log10(2.0);
}

static void formater_duree(double log10_s, char *buf, size_t taille)
{
    double annees_log = log10_s - 7.4989;      /* log10(31 557 600 s) */
    if (log10_s < 14.0) {
        double s = pow(10.0, log10_s);
        if      (s < 60.0)        snprintf(buf, taille, "%.1f s", s);
        else if (s < 3600.0)      snprintf(buf, taille, "%.1f min", s / 60.0);
        else if (s < 86400.0)     snprintf(buf, taille, "%.1f h", s / 3600.0);
        else if (s < 31557600.0)  snprintf(buf, taille, "%.1f jours", s / 86400.0);
        else                      snprintf(buf, taille, "%.3g ans", s / 31557600.0);
    } else {
        snprintf(buf, taille, "10^%.0f ans", annees_log);
    }
}

/* Nombre de combinaisons, ecrit sans deborder (2^5000 n'est pas affichable). */
static void formater_combinaisons(int n, char *buf, size_t taille)
{
    if (n < 63) snprintf(buf, taille, "%llu combinaisons", 1ULL << n);
    else        snprintf(buf, taille, "2^%d combinaisons", n);
}

int algo_exhaustif(const Instance *inst, Solution *sol, int n_max, int force)
{
    unsigned long long masque, total, meilleur_masque = 0ULL;
    long long meilleurs_votes = -1, meilleur_cout = 0;
    int i, n = inst->n;
    double t0;

    sol->operations = 0;
    sol->complet = 1;
    memset(sol->pris, 0, (size_t)(n > 0 ? n : 1));

    if (n >= 64 || (n > n_max && !force)) {
        char duree[64], comb[64];
        formater_duree(estimer_log10_secondes(inst, 1ULL << 20),
                       duree, sizeof(duree));
        formater_combinaisons(n, comb, sizeof(comb));
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "refus : %d projets = %s, environ %s de calcul "
                 "(limite --max-exhaustif=%d, --force pour passer outre)",
                 n, comb, duree, n_max);
        return -1;
    }

    t0 = chrono_ms();
    total = 1ULL << n;

    for (masque = 0; masque < total; masque++) {
        long long cout = 0, votes = 0;
        sol->operations++;                        /* une combinaison testee */
        for (i = 0; i < n; i++) {
            if ((masque >> i) & 1ULL) {
                cout  += inst->projets[i].cout_calc;
                votes += inst->projets[i].votes;
            }
        }
        if (cout > inst->enveloppe_calc) continue;

        if (votes > meilleurs_votes
            || (votes == meilleurs_votes
                && (cout < meilleur_cout
                    || (cout == meilleur_cout
                        && masque_mieux(masque, meilleur_masque))))) {
            meilleurs_votes = votes;
            meilleur_cout   = cout;
            meilleur_masque = masque;
        }
    }

    for (i = 0; i < n; i++)
        sol->pris[i] = (unsigned char)((meilleur_masque >> i) & 1ULL);

    sol->temps_ms = chrono_ms() - t0;
    sol->memoire_octets = (size_t)(n > 0 ? n : 1);   /* le masque suffit */
    solution_recalculer(inst, sol);
    return 0;
}

/* ---------------------------------------------------------------------------
 *  BONUS : recherche exhaustive avec la contrainte "au moins un projet par
 *  quartier". On rejette simplement les combinaisons qui laissent un
 *  quartier sans projet.
 * ------------------------------------------------------------------------*/
int algo_exhaustif_quartiers(const Instance *inst, Solution *sol,
                             int n_max, int force)
{
    unsigned long long masque, total, meilleur_masque = 0ULL, cible;
    long long meilleurs_votes = -1, meilleur_cout = 0;
    int i, n = inst->n, trouve = 0;
    double t0;

    sol->operations = 0;
    sol->complet = 1;
    memset(sol->pris, 0, (size_t)(n > 0 ? n : 1));

    if (inst->nb_quartiers > 63) {
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "trop de quartiers pour la recherche exhaustive");
        return -1;
    }
    if (n >= 64 || (n > n_max && !force)) {
        char duree[64], comb[64];
        formater_duree(estimer_log10_secondes(inst, 1ULL << 20),
                       duree, sizeof(duree));
        formater_combinaisons(n, comb, sizeof(comb));
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "refus : %d projets = %s, environ %s de calcul", n, comb, duree);
        return -1;
    }

    cible = (inst->nb_quartiers >= 64)
              ? ~0ULL : ((1ULL << inst->nb_quartiers) - 1ULL);
    t0 = chrono_ms();
    total = 1ULL << n;

    for (masque = 0; masque < total; masque++) {
        long long cout = 0, votes = 0;
        unsigned long long couvert = 0ULL;
        sol->operations++;
        for (i = 0; i < n; i++) {
            if ((masque >> i) & 1ULL) {
                cout    += inst->projets[i].cout_calc;
                votes   += inst->projets[i].votes;
                couvert |= 1ULL << inst->projets[i].q_idx;
            }
        }
        if (cout > inst->enveloppe_calc) continue;
        if (couvert != cible) continue;

        if (!trouve
            || votes > meilleurs_votes
            || (votes == meilleurs_votes
                && (cout < meilleur_cout
                    || (cout == meilleur_cout
                        && masque_mieux(masque, meilleur_masque))))) {
            meilleurs_votes = votes;
            meilleur_cout   = cout;
            meilleur_masque = masque;
            trouve = 1;
        }
    }

    sol->temps_ms = chrono_ms() - t0;
    sol->memoire_octets = (size_t)(n > 0 ? n : 1);

    if (!trouve) {
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "aucune combinaison ne finance au moins un projet par "
                 "quartier sans depasser l'enveloppe");
        solution_recalculer(inst, sol);
        return -1;
    }
    for (i = 0; i < n; i++)
        sol->pris[i] = (unsigned char)((meilleur_masque >> i) & 1ULL);
    solution_recalculer(inst, sol);
    return 0;
}
