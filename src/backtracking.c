/* ============================================================================
 *  backtracking.c - Approche 4 (defi facultatif)
 *
 *  Exploration en profondeur de l'arbre des decisions (prendre / ne pas
 *  prendre), avec elagage.
 *
 *  Comment savoir qu'une branche est perdue ?
 *  ------------------------------------------
 *  On calcule une BORNE SUPERIEURE des votes encore atteignables dans la
 *  branche : on relache la contrainte "entier ou rien" et on autorise des
 *  fractions de projet. Les projets restants etant tries du meilleur au
 *  moins bon rapport votes/cout, le meilleur remplissage fractionnaire
 *  consiste a prendre les projets entiers tant qu'ils rentrent, puis une
 *  fraction du premier qui ne rentre plus. Aucune solution entiere de la
 *  branche ne peut faire mieux que cette borne.
 *
 *  Si borne < meilleur deja connu, la branche est perdue : on l'abandonne.
 *
 *  Deux modes d'elagage :
 *    - strict (defaut) : on coupe seulement si borne < meilleur. Les
 *      branches qui egalent le record sont explorees, ce qui garantit que la
 *      regle de departage est respectee a l'identique par tous les
 *      algorithmes ;
 *    - rapide (--elagage=rapide) : on coupe aussi quand borne == meilleur.
 *      C'est nettement plus rapide, le total de votes reste optimal, mais la
 *      liste de projets rendue peut etre une autre combinaison de meme
 *      valeur.
 *
 *  OPERATIONS : nombre de noeuds explores.
 * ==========================================================================*/
#include "projet.h"

#include <stdlib.h>
#include <string.h>

typedef struct {
    const Instance *inst;
    int            *ordre;        /* indices tries par rapport decroissant */
    unsigned char  *pris;         /* selection en cours                    */
    unsigned char  *meilleur_pris;
    long long       meilleur_votes;
    long long       meilleur_cout;    /* en unites de calcul               */
    int             trouve;
    unsigned long long noeuds;
    unsigned long long limite;
    int             rapide;
    int             stop;
} Ctx;

/* Regle de departage, appliquee sur les couts utilises par le calcul. */
static int courante_meilleure(const Ctx *ctx, long long votes, long long cout)
{
    int i, n = ctx->inst->n;
    if (!ctx->trouve) return 1;
    if (votes != ctx->meilleur_votes) return votes > ctx->meilleur_votes;
    if (cout  != ctx->meilleur_cout)  return cout  < ctx->meilleur_cout;
    for (i = 0; i < n; i++)
        if (ctx->pris[i] != ctx->meilleur_pris[i]) return ctx->pris[i] != 0;
    return 0;
}

/* Borne superieure : remplissage fractionnaire des projets restants. */
static long long borne_superieure(const Ctx *ctx, int k, long long reste,
                                  long long votes)
{
    const Instance *inst = ctx->inst;
    int j;
    for (j = k; j < inst->n; j++) {
        int p = ctx->ordre[j];
        long long c = inst->projets[p].cout_calc;
        long long v = inst->projets[p].votes;
        if (c <= reste) {
            reste -= c;
            votes += v;
        } else {
            if (c > 0) votes += (reste * v) / c;   /* fraction du projet */
            return votes;
        }
    }
    return votes;
}

static void explorer(Ctx *ctx, int k, long long cout, long long votes)
{
    long long reste, borne;
    int p;

    if (ctx->stop) return;
    ctx->noeuds++;
    if (ctx->noeuds >= ctx->limite) { ctx->stop = 1; return; }

    /* toute selection en cours est deja une solution valide */
    if (courante_meilleure(ctx, votes, cout)) {
        memcpy(ctx->meilleur_pris, ctx->pris, (size_t)ctx->inst->n);
        ctx->meilleur_votes = votes;
        ctx->meilleur_cout  = cout;
        ctx->trouve = 1;
    }
    if (k >= ctx->inst->n) return;

    reste = ctx->inst->enveloppe_calc - cout;
    borne = borne_superieure(ctx, k, reste, votes);
    if (ctx->rapide) {
        if (borne <= ctx->meilleur_votes) return;     /* branche perdue */
    } else {
        if (borne <  ctx->meilleur_votes) return;
    }

    p = ctx->ordre[k];
    if (ctx->inst->projets[p].cout_calc <= reste) {   /* on le prend */
        ctx->pris[p] = 1;
        explorer(ctx, k + 1, cout + ctx->inst->projets[p].cout_calc,
                 votes + ctx->inst->projets[p].votes);
        ctx->pris[p] = 0;
    }
    explorer(ctx, k + 1, cout, votes);                /* on ne le prend pas */
}

void algo_backtracking(const Instance *inst, Solution *sol,
                       int elagage_rapide, unsigned long long limite_noeuds)
{
    Ctx ctx;
    Solution depart;
    double t0;
    int i;

    sol->operations = 0;
    sol->complet = 1;
    memset(sol->pris, 0, (size_t)(inst->n > 0 ? inst->n : 1));

    if (inst->n == 0) { solution_recalculer(inst, sol); return; }

    ctx.inst = inst;
    ctx.ordre         = (int *)malloc((size_t)inst->n * sizeof(int));
    ctx.pris          = (unsigned char *)calloc((size_t)inst->n, 1);
    ctx.meilleur_pris = (unsigned char *)calloc((size_t)inst->n, 1);
    if (!ctx.ordre || !ctx.pris || !ctx.meilleur_pris) {
        free(ctx.ordre); free(ctx.pris); free(ctx.meilleur_pris);
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message), "memoire insuffisante");
        return;
    }
    ctx.meilleur_votes = 0;
    ctx.meilleur_cout  = 0;
    ctx.trouve  = 0;
    ctx.noeuds  = 0;
    ctx.limite  = limite_noeuds;
    ctx.rapide  = elagage_rapide;
    ctx.stop    = 0;

    t0 = chrono_ms();
    trier_par_ratio(inst, ctx.ordre);

    /* on part de la solution du glouton : un bon record des le depart rend
     * l'elagage beaucoup plus efficace */
    solution_init(&depart, inst->n);
    algo_glouton(inst, &depart);
    {
        long long cc = 0;
        for (i = 0; i < inst->n; i++)
            if (depart.pris[i]) cc += inst->projets[i].cout_calc;
        memcpy(ctx.meilleur_pris, depart.pris, (size_t)inst->n);
        ctx.meilleur_votes = depart.votes;
        ctx.meilleur_cout  = cc;
        ctx.trouve = 1;
    }
    solution_liberer(&depart);

    explorer(&ctx, 0, 0, 0);

    memcpy(sol->pris, ctx.meilleur_pris, (size_t)inst->n);
    sol->operations = ctx.noeuds;
    sol->temps_ms = chrono_ms() - t0;
    sol->memoire_octets = (size_t)inst->n * (sizeof(int) + 2 + 32);
    if (ctx.stop) {
        sol->complet = 0;
        snprintf(sol->message, sizeof(sol->message),
                 "limite de %llu noeuds atteinte : resultat non garanti "
                 "optimal (--limite-noeuds pour l'augmenter)", ctx.limite);
    }
    solution_recalculer(inst, sol);
    free(ctx.ordre);
    free(ctx.pris);
    free(ctx.meilleur_pris);
}
