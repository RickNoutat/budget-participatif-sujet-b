/* ============================================================================
 *  outils.c : chronometre, mesure memoire, tri par rapport votes/cout.
 * ==========================================================================*/
#include "projet.h"

#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/resource.h>

/* Horloge monotone, en millisecondes. */
double chrono_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec * 1000.0 + (double)ts.tv_nsec / 1.0e6;
}

/* Pic de memoire resident du processus, en octets.
 * macOS compte en octets, Linux en kilo-octets.                           */
size_t memoire_pic_octets(void)
{
    struct rusage ru;
    if (getrusage(RUSAGE_SELF, &ru) != 0) return 0;
#if defined(__APPLE__)
    return (size_t)ru.ru_maxrss;
#else
    return (size_t)ru.ru_maxrss * 1024u;
#endif
}

/* ---------------------------------------------------------------------------
 *  Tri du glouton.
 *
 *  Le projet a passe avant le projet b si  a.votes * b.cout > b.votes * a.cout
 *  (produit en croix : aucune division, aucun flottant).
 *  A rapport egal, le plus petit identifiant passe en premier.
 *
 *  Les produits valent au plus 5 000 * 500 000 = 2,5e9 : ils depassent un
 *  entier 32 bits, d'ou l'usage de long long impose par le sujet.
 * ------------------------------------------------------------------------*/
typedef struct {
    long long cout;
    long long votes;
    long long id;
    int       idx;
} LigneTri;

/* Les projets de cout nul sont classes a part, sinon le produit en croix
 * vaut 0 des deux cotes et la comparaison n'est plus transitive : l'ordre
 * obtenu dependrait alors de l'algorithme de tri, donc du langage.
 *     classe 0 : cout nul et des votes  -> rapport infini, en premier
 *     classe 1 : cout non nul           -> produit en croix
 *     classe 2 : cout nul et zero vote  -> projet sans effet, en dernier
 * Avec ces trois classes la comparaison est un ordre TOTAL (les
 * identifiants sont uniques) : le qsort du C et le tri de Python donnent
 * forcement le meme resultat.                                            */
static int classe_rentabilite(long long cout, long long votes)
{
    if (cout == 0) return (votes > 0) ? 0 : 2;
    return 1;
}

static int comparer_ratio(const void *pa, const void *pb)
{
    const LigneTri *a = (const LigneTri *)pa;
    const LigneTri *b = (const LigneTri *)pb;
    int ca = classe_rentabilite(a->cout, a->votes);
    int cb = classe_rentabilite(b->cout, b->votes);

    if (ca != cb) return (ca < cb) ? -1 : 1;
    if (ca == 1) {
        long long ga = a->votes * b->cout;
        long long gb = b->votes * a->cout;
        if (ga > gb) return -1;      /* a est plus rentable */
        if (ga < gb) return 1;
    }
    if (a->id < b->id) return -1;    /* egalite : plus petit identifiant */
    if (a->id > b->id) return 1;
    return 0;
}

/* Remplit ordre[] avec les indices des projets, du plus rentable au moins
 * rentable. ordre doit contenir au moins inst->n entrees.                 */
void trier_par_ratio(const Instance *inst, int *ordre)
{
    LigneTri *t;
    int i;

    if (inst->n <= 0) return;
    t = (LigneTri *)malloc((size_t)inst->n * sizeof(LigneTri));
    if (!t) {                        /* repli : ordre des identifiants */
        for (i = 0; i < inst->n; i++) ordre[i] = i;
        return;
    }
    for (i = 0; i < inst->n; i++) {
        t[i].cout  = inst->projets[i].cout_calc;
        t[i].votes = inst->projets[i].votes;
        t[i].id    = inst->projets[i].id;
        t[i].idx   = i;
    }
    qsort(t, (size_t)inst->n, sizeof(LigneTri), comparer_ratio);
    for (i = 0; i < inst->n; i++) ordre[i] = t[i].idx;
    free(t);
}

long long cout_total_reel(const Instance *inst, const unsigned char *pris)
{
    long long c = 0;
    int i;
    for (i = 0; i < inst->n; i++) if (pris[i]) c += inst->projets[i].cout;
    return c;
}

long long votes_total(const Instance *inst, const unsigned char *pris)
{
    long long v = 0;
    int i;
    for (i = 0; i < inst->n; i++) if (pris[i]) v += inst->projets[i].votes;
    return v;
}
