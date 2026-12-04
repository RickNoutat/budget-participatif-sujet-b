/* ============================================================================
 *  generateur.c - fabrique les jeux de donnees du sujet B.
 *
 *  Le tirage utilise un generateur pseudo-aleatoire ecrit a la main
 *  (xorshift64*) : pour une meme graine, le fichier produit est identique
 *  sur toutes les machines et dans tous les langages, ce qui rend les
 *  mesures reproductibles.
 *
 *  Usage :
 *    generateur --n=50 --enveloppe=500000 [--graine=1] [--quartiers=5]
 *               [--cout-min=5000] [--cout-max=500000]
 *               [--votes-min=10] [--votes-max=5000] [--sortie=fichier]
 *
 *    --enveloppe=moitie   met l'enveloppe a la moitie du cout total
 *    --enveloppe=totale   met l'enveloppe au cout total (tout rentre)
 * ==========================================================================*/
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned long long etat = 88172645463325252ULL;

static unsigned long long suivant(void)
{
    etat ^= etat >> 12;
    etat ^= etat << 25;
    etat ^= etat >> 27;
    return etat * 2685821657736338717ULL;
}

/* entier uniforme dans [a, b] */
static long long tirage(long long a, long long b)
{
    unsigned long long etendue = (unsigned long long)(b - a) + 1ULL;
    return a + (long long)(suivant() % etendue);
}

static int vaut(const char *arg, const char *cle, const char **valeur)
{
    size_t l = strlen(cle);
    if (strncmp(arg, cle, l) == 0 && arg[l] == '=') { *valeur = arg + l + 1; return 1; }
    return 0;
}

int main(int argc, char **argv)
{
    long long n = 50, cout_min = 5000, cout_max = 500000;
    long long votes_min = 10, votes_max = 5000;
    long long enveloppe = -1, total = 0;
    int quartiers = 0, moitie = 0, totale = 0, i;
    unsigned long long graine = 1;
    const char *sortie = NULL, *v;
    long long *couts, *votes;
    int *quart;
    FILE *f = stdout;

    for (i = 1; i < argc; i++) {
        const char *a = argv[i];
        if      (vaut(a, "--n", &v))          n = strtoll(v, NULL, 10);
        else if (vaut(a, "--graine", &v))     graine = strtoull(v, NULL, 10);
        else if (vaut(a, "--quartiers", &v))  quartiers = (int)strtol(v, NULL, 10);
        else if (vaut(a, "--cout-min", &v))   cout_min = strtoll(v, NULL, 10);
        else if (vaut(a, "--cout-max", &v))   cout_max = strtoll(v, NULL, 10);
        else if (vaut(a, "--votes-min", &v))  votes_min = strtoll(v, NULL, 10);
        else if (vaut(a, "--votes-max", &v))  votes_max = strtoll(v, NULL, 10);
        else if (vaut(a, "--sortie", &v))     sortie = v;
        else if (vaut(a, "--enveloppe", &v)) {
            if      (strcmp(v, "moitie") == 0) moitie = 1;
            else if (strcmp(v, "totale") == 0) totale = 1;
            else enveloppe = strtoll(v, NULL, 10);
        } else {
            fprintf(stderr, "option inconnue : %s\n", a);
            return 1;
        }
    }
    if (n < 0 || cout_min > cout_max || votes_min > votes_max) {
        fprintf(stderr, "parametres incoherents\n");
        return 1;
    }

    etat = graine ? graine * 6364136223846793005ULL + 1442695040888963407ULL
                  : 88172645463325252ULL;
    for (i = 0; i < 10; i++) suivant();        /* chauffe du generateur */

    couts = (long long *)malloc((size_t)(n > 0 ? n : 1) * sizeof(long long));
    votes = (long long *)malloc((size_t)(n > 0 ? n : 1) * sizeof(long long));
    quart = (int *)malloc((size_t)(n > 0 ? n : 1) * sizeof(int));
    if (!couts || !votes || !quart) { fprintf(stderr, "memoire\n"); return 1; }

    for (i = 0; i < n; i++) {
        couts[i] = tirage(cout_min, cout_max);
        votes[i] = tirage(votes_min, votes_max);
        quart[i] = quartiers > 0 ? (int)tirage(1, quartiers) : 0;
        total += couts[i];
    }
    /* chaque quartier recoit au moins un projet (utile pour le bonus) */
    if (quartiers > 0 && n >= quartiers)
        for (i = 0; i < quartiers; i++) quart[i] = i + 1;

    if (moitie)      enveloppe = total / 2;
    else if (totale) enveloppe = total;
    else if (enveloppe < 0) enveloppe = total / 2;

    if (!totale && enveloppe >= total && n > 0)
        fprintf(stderr, "attention : l'enveloppe (%lld) couvre le cout total "
                "(%lld), le probleme perd son interet\n", enveloppe, total);

    if (sortie) {
        f = fopen(sortie, "w");
        if (!f) { fprintf(stderr, "ecriture impossible : %s\n", sortie); return 1; }
    }
    fprintf(f, "%lld %lld\n", n, enveloppe);
    for (i = 0; i < n; i++) {
        if (quartiers > 0)
            fprintf(f, "%d %lld %lld %d\n", i + 1, couts[i], votes[i], quart[i]);
        else
            fprintf(f, "%d %lld %lld\n", i + 1, couts[i], votes[i]);
    }
    if (sortie) fclose(f);
    fprintf(stderr, "%lld projets, cout total %lld, enveloppe %lld (%.1f %%)\n",
            n, total, enveloppe,
            total > 0 ? 100.0 * (double)enveloppe / (double)total : 0.0);
    free(couts); free(votes); free(quart);
    return 0;
}
