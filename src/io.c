/* ============================================================================
 *  io.c : lecture et validation du fichier d'entree, affichage des resultats,
 *         auto-verification de la reponse.
 * ==========================================================================*/
#include "projet.h"

#include <ctype.h>
#include <errno.h>
#include <limits.h>
#include <stdlib.h>
#include <string.h>

#define TAILLE_LIGNE 4096

/* ---------------------------------------------------------------------------
 *  Petits utilitaires de lecture
 * ------------------------------------------------------------------------*/

static int ligne_ignorable(const char *s)
{
    while (*s) {
        if (!isspace((unsigned char)*s))
            return (*s == '#');   /* ligne de commentaire */
        s++;
    }
    return 1;                      /* ligne vide */
}

/* Decoupe la ligne en entiers. Renvoie 0 si tous les jetons sont des entiers
 * valides, -1 sinon. *nb recoit le nombre total de jetons rencontres (meme
 * au-dela de max, pour pouvoir detecter les colonnes en trop).            */
static int lire_entiers(const char *ligne, long long *vals, int max, int *nb)
{
    const char *p = ligne;
    char *fin;
    long long v;

    *nb = 0;
    for (;;) {
        while (*p && isspace((unsigned char)*p)) p++;
        if (*p == '\0' || *p == '#') break;

        errno = 0;
        v = strtoll(p, &fin, 10);
        if (fin == p)        return -1;   /* pas un nombre             */
        if (errno == ERANGE) return -1;   /* ne tient pas sur 64 bits  */
        /* le jeton doit se terminer sur un blanc ou la fin de ligne */
        if (*fin != '\0' && !isspace((unsigned char)*fin) && *fin != '#')
            return -1;

        if (*nb < max) vals[*nb] = v;
        (*nb)++;
        p = fin;
    }
    return 0;
}

/* Lit la prochaine ligne utile (ni vide, ni commentaire).
 * Renvoie 1 si une ligne a ete lue, 0 a la fin du fichier, -1 si erreur.  */
static int ligne_suivante(FILE *f, char *buf, size_t taille,
                          long *num_ligne, char *erreur, size_t te)
{
    while (fgets(buf, (int)taille, f)) {
        (*num_ligne)++;
        if (strchr(buf, '\n') == NULL && !feof(f)) {
            snprintf(erreur, te, "ligne %ld trop longue (max %d caracteres)",
                     *num_ligne, (int)taille - 1);
            return -1;
        }
        if (!ligne_ignorable(buf))
            return 1;
    }
    return 0;
}

static int comparer_par_id(const void *a, const void *b)
{
    const Projet *pa = (const Projet *)a, *pb = (const Projet *)b;
    if (pa->id < pb->id) return -1;
    if (pa->id > pb->id) return 1;
    return 0;
}

static int comparer_ll(const void *a, const void *b)
{
    long long x = *(const long long *)a, y = *(const long long *)b;
    if (x < y) return -1;
    if (x > y) return 1;
    return 0;
}

/* ---------------------------------------------------------------------------
 *  instance_lire : lecture complete + validation
 *
 *  Regles de validation (toute violation rend l'entree invalide) :
 *    - la premiere ligne utile contient exactement 2 entiers : n et enveloppe
 *    - n >= 0 et enveloppe >= 0
 *    - exactement n lignes de projets suivent
 *    - chaque ligne de projet contient 3 entiers (id cout votes) ou
 *      4 entiers (id cout votes quartier), de facon homogene sur tout le
 *      fichier
 *    - cout >= 0, votes >= 0, quartier >= 0
 *    - les identifiants sont uniques
 *  Les lignes vides et les lignes commencant par '#' sont ignorees.
 * ------------------------------------------------------------------------*/
int instance_lire(const char *chemin, Instance *inst, char *erreur, size_t te)
{
    FILE *f;
    char buf[TAILLE_LIGNE];
    long long vals[8];
    long num_ligne = 0;
    int nb, r, i, colonnes = 0;

    memset(inst, 0, sizeof(*inst));
    inst->pas = 1;
    erreur[0] = '\0';

    if (strcmp(chemin, "-") == 0) {
        f = stdin;
    } else {
        f = fopen(chemin, "r");
        if (!f) {
            snprintf(erreur, te, "impossible d'ouvrir %s", chemin);
            return -1;
        }
    }

    /* ---- en-tete ---- */
    r = ligne_suivante(f, buf, sizeof(buf), &num_ligne, erreur, te);
    if (r < 0)  { if (f != stdin) fclose(f); return -1; }
    if (r == 0) {
        snprintf(erreur, te, "fichier vide : l'en-tete 'n enveloppe' manque");
        if (f != stdin) fclose(f);
        return -1;
    }
    if (lire_entiers(buf, vals, 8, &nb) != 0) {
        snprintf(erreur, te, "ligne %ld : l'en-tete contient un jeton qui "
                 "n'est pas un entier 64 bits", num_ligne);
        if (f != stdin) fclose(f);
        return -1;
    }
    if (nb != 2) {
        snprintf(erreur, te, "ligne %ld : l'en-tete doit contenir 2 entiers "
                 "(nombre de projets, enveloppe), %d trouve(s)", num_ligne, nb);
        if (f != stdin) fclose(f);
        return -1;
    }
    if (vals[0] < 0) {
        snprintf(erreur, te, "ligne %ld : nombre de projets negatif (%lld)",
                 num_ligne, vals[0]);
        if (f != stdin) fclose(f);
        return -1;
    }
    if (vals[0] > INT_MAX) {
        snprintf(erreur, te, "ligne %ld : nombre de projets trop grand (%lld)",
                 num_ligne, vals[0]);
        if (f != stdin) fclose(f);
        return -1;
    }
    if (vals[1] < 0) {
        snprintf(erreur, te, "ligne %ld : enveloppe negative (%lld)",
                 num_ligne, vals[1]);
        if (f != stdin) fclose(f);
        return -1;
    }
    inst->n              = (int)vals[0];
    inst->enveloppe      = vals[1];
    inst->enveloppe_calc = vals[1];

    inst->projets = NULL;
    if (inst->n > 0) {
        inst->projets = (Projet *)calloc((size_t)inst->n, sizeof(Projet));
        if (!inst->projets) {
            snprintf(erreur, te, "memoire insuffisante pour %d projets", inst->n);
            if (f != stdin) fclose(f);
            return -1;
        }
    }

    /* ---- lignes de projets ---- */
    for (i = 0; i < inst->n; i++) {
        r = ligne_suivante(f, buf, sizeof(buf), &num_ligne, erreur, te);
        if (r < 0) { instance_liberer(inst); if (f != stdin) fclose(f); return -1; }
        if (r == 0) {
            snprintf(erreur, te, "l'en-tete annonce %d projets mais le fichier "
                     "n'en contient que %d", inst->n, i);
            instance_liberer(inst);
            if (f != stdin) fclose(f);
            return -1;
        }
        if (lire_entiers(buf, vals, 8, &nb) != 0) {
            snprintf(erreur, te, "ligne %ld : jeton qui n'est pas un entier "
                     "64 bits", num_ligne);
            instance_liberer(inst);
            if (f != stdin) fclose(f);
            return -1;
        }
        if (nb != 3 && nb != 4) {
            snprintf(erreur, te, "ligne %ld : un projet s'ecrit "
                     "'id cout votes' ou 'id cout votes quartier', "
                     "%d valeur(s) trouvee(s)", num_ligne, nb);
            instance_liberer(inst);
            if (f != stdin) fclose(f);
            return -1;
        }
        if (colonnes == 0) colonnes = nb;
        if (nb != colonnes) {
            snprintf(erreur, te, "ligne %ld : %d colonnes alors que les lignes "
                     "precedentes en ont %d", num_ligne, nb, colonnes);
            instance_liberer(inst);
            if (f != stdin) fclose(f);
            return -1;
        }
        if (vals[1] < 0) {
            snprintf(erreur, te, "ligne %ld : cout negatif (%lld)",
                     num_ligne, vals[1]);
            instance_liberer(inst);
            if (f != stdin) fclose(f);
            return -1;
        }
        if (vals[2] < 0) {
            snprintf(erreur, te, "ligne %ld : nombre de votes negatif (%lld)",
                     num_ligne, vals[2]);
            instance_liberer(inst);
            if (f != stdin) fclose(f);
            return -1;
        }
        if (nb == 4 && vals[3] < 0) {
            snprintf(erreur, te, "ligne %ld : numero de quartier negatif (%lld)",
                     num_ligne, vals[3]);
            instance_liberer(inst);
            if (f != stdin) fclose(f);
            return -1;
        }
        inst->projets[i].id        = vals[0];
        inst->projets[i].cout      = vals[1];
        inst->projets[i].cout_calc = vals[1];
        inst->projets[i].votes     = vals[2];
        inst->projets[i].quartier  = (nb == 4) ? vals[3] : -1;
        inst->projets[i].q_idx     = 0;
    }

    /* ---- une ligne de donnees en trop ? ---- */
    r = ligne_suivante(f, buf, sizeof(buf), &num_ligne, erreur, te);
    if (r < 0) { instance_liberer(inst); if (f != stdin) fclose(f); return -1; }
    if (r > 0) {
        snprintf(erreur, te, "ligne %ld : l'en-tete annonce %d projets mais le "
                 "fichier contient au moins une ligne de plus",
                 num_ligne, inst->n);
        instance_liberer(inst);
        if (f != stdin) fclose(f);
        return -1;
    }
    if (f != stdin) fclose(f);

    inst->avec_quartiers = (colonnes == 4);

    /* ---- ordre canonique : identifiants croissants ---- */
    if (inst->n > 1)
        qsort(inst->projets, (size_t)inst->n, sizeof(Projet), comparer_par_id);

    for (i = 1; i < inst->n; i++) {
        if (inst->projets[i].id == inst->projets[i - 1].id) {
            snprintf(erreur, te, "l'identifiant %lld apparait deux fois : "
                     "un projet ne peut pas etre finance deux fois",
                     inst->projets[i].id);
            instance_liberer(inst);
            return -1;
        }
    }

    /* ---- indices compacts de quartiers ---- */
    if (inst->avec_quartiers && inst->n > 0) {
        long long *q = (long long *)malloc((size_t)inst->n * sizeof(long long));
        int k = 0, j;
        if (!q) {
            snprintf(erreur, te, "memoire insuffisante");
            instance_liberer(inst);
            return -1;
        }
        for (i = 0; i < inst->n; i++) q[i] = inst->projets[i].quartier;
        qsort(q, (size_t)inst->n, sizeof(long long), comparer_ll);
        for (i = 0; i < inst->n; i++)
            if (i == 0 || q[i] != q[i - 1]) q[k++] = q[i];
        inst->nb_quartiers = k;
        for (i = 0; i < inst->n; i++) {
            for (j = 0; j < k; j++)
                if (q[j] == inst->projets[i].quartier) {
                    inst->projets[i].q_idx = j;
                    break;
                }
        }
        free(q);
    }
    return 0;
}

void instance_liberer(Instance *inst)
{
    if (!inst) return;
    free(inst->projets);
    inst->projets = NULL;
    inst->n = 0;
}

/* ---------------------------------------------------------------------------
 *  Arrondi des couts : utile pour rendre la programmation dynamique
 *  utilisable sur les grandes enveloppes (question du rapport).
 *  L'enveloppe est toujours arrondie vers le bas : on ne s'autorise jamais a
 *  depenser plus que ce que la mairie possede dans l'unite choisie.
 * ------------------------------------------------------------------------*/
void instance_appliquer_arrondi(Instance *inst, long long pas, int mode)
{
    int i;
    if (pas <= 1) {
        inst->pas            = 1;
        inst->enveloppe_calc = inst->enveloppe;
        for (i = 0; i < inst->n; i++)
            inst->projets[i].cout_calc = inst->projets[i].cout;
        return;
    }
    inst->pas = pas;
    inst->enveloppe_calc = inst->enveloppe / pas;      /* arrondi vers le bas */
    for (i = 0; i < inst->n; i++) {
        long long c = inst->projets[i].cout;
        long long u;
        switch (mode) {
            case ARRONDI_INF: u = c / pas;                   break;
            case ARRONDI_SUP: u = (c + pas - 1) / pas;       break;
            default:          u = (c + pas / 2) / pas;       break;
        }
        inst->projets[i].cout_calc = u;
    }
}

/* ---------------------------------------------------------------------------
 *  Solutions
 * ------------------------------------------------------------------------*/
void solution_init(Solution *sol, int n)
{
    memset(sol, 0, sizeof(*sol));
    sol->n = n;
    sol->pris = (unsigned char *)calloc((size_t)(n > 0 ? n : 1), 1);
    sol->complet = 1;
}

void solution_liberer(Solution *sol)
{
    if (!sol) return;
    free(sol->pris);
    sol->pris = NULL;
}

void solution_copier(Solution *dst, const Solution *src)
{
    unsigned char *garde = dst->pris;
    int n = src->n;
    memcpy(dst, src, sizeof(Solution));
    dst->pris = garde;
    if (n > 0) memcpy(dst->pris, src->pris, (size_t)n);
}

void solution_recalculer(const Instance *inst, Solution *sol)
{
    int i;
    sol->votes = 0;
    sol->cout = 0;
    sol->nb_pris = 0;
    for (i = 0; i < inst->n; i++) {
        if (sol->pris[i]) {
            sol->votes += inst->projets[i].votes;
            sol->cout  += inst->projets[i].cout;
            sol->nb_pris++;
        }
    }
}

/* ---------------------------------------------------------------------------
 *  REGLE DE DEPARTAGE (identique dans tous les algorithmes et dans les deux
 *  langages) : a est strictement meilleure que b si
 *    1. a rapporte plus de votes ;
 *    2. a votes egaux, a coute moins cher ;
 *    3. a cout egal, a contient le projet de plus petit identifiant parmi
 *       ceux sur lesquels les deux solutions different.
 *  Renvoie 1 si a est meilleure, -1 si b est meilleure, 0 si identiques.
 * ------------------------------------------------------------------------*/
int solution_mieux(const Solution *a, const Solution *b, int n)
{
    int i;
    if (a->votes != b->votes) return (a->votes > b->votes) ? 1 : -1;
    if (a->cout  != b->cout)  return (a->cout  < b->cout)  ? 1 : -1;
    for (i = 0; i < n; i++)
        if (a->pris[i] != b->pris[i]) return a->pris[i] ? 1 : -1;
    return 0;
}

/* ---------------------------------------------------------------------------
 *  Auto-verification demandee par le sujet.
 * ------------------------------------------------------------------------*/
int solution_verifier(const Instance *inst, const Solution *sol,
                      char *erreur, size_t te)
{
    long long v = 0, c = 0;
    int i, nb = 0;

    erreur[0] = '\0';
    for (i = 0; i < inst->n; i++) {
        if (sol->pris[i]) {
            v += inst->projets[i].votes;
            c += inst->projets[i].cout;
            nb++;
        }
    }
    if (c > inst->enveloppe) {
        snprintf(erreur, te, "le cout total %lld depasse l'enveloppe %lld",
                 c, inst->enveloppe);
        return -1;
    }
    if (v != sol->votes) {
        snprintf(erreur, te, "total de votes annonce %lld, recalcule %lld",
                 sol->votes, v);
        return -1;
    }
    if (c != sol->cout) {
        snprintf(erreur, te, "cout annonce %lld, recalcule %lld", sol->cout, c);
        return -1;
    }
    if (nb != sol->nb_pris) {
        snprintf(erreur, te, "nombre de projets annonce %d, recalcule %d",
                 sol->nb_pris, nb);
        return -1;
    }
    if (inst->contrainte_quartiers && inst->nb_quartiers > 0 && sol->complet) {
        unsigned char *vu = (unsigned char *)calloc((size_t)inst->nb_quartiers, 1);
        int q;
        if (!vu) return 0;
        for (i = 0; i < inst->n; i++)
            if (sol->pris[i]) vu[inst->projets[i].q_idx] = 1;
        for (q = 0; q < inst->nb_quartiers; q++) {
            if (!vu[q]) {
                snprintf(erreur, te, "le quartier d'indice %d n'a aucun projet "
                         "finance alors que la contrainte est active", q);
                free(vu);
                return -1;
            }
        }
        free(vu);
    }
    return 0;
}

/* ---------------------------------------------------------------------------
 *  Affichage
 * ------------------------------------------------------------------------*/
void solution_afficher(const Instance *inst, const Solution *sol, FILE *f)
{
    int i, premier = 1;

    fprintf(f, "VOTES %lld\n", sol->votes);
    fprintf(f, "COUT %lld\n", sol->cout);
    fprintf(f, "PROJETS");
    for (i = 0; i < inst->n; i++) {
        if (sol->pris[i]) {
            fprintf(f, "%s%lld", premier ? " " : " ", inst->projets[i].id);
            premier = 0;
        }
    }
    fprintf(f, "\n");
    fprintf(f, "OPERATIONS %llu\n", sol->operations);
}

void csv_entete(FILE *f)
{
    fprintf(f, "algo,fichier,n,enveloppe,pas,votes,cout,nb_projets,"
               "operations,temps_ms,memoire_ko,statut\n");
}

void solution_afficher_csv(const Instance *inst, const Solution *sol,
                           const char *algo, const char *fichier,
                           const char *statut, FILE *f)
{
    fprintf(f, "%s,%s,%d,%lld,%lld,%lld,%lld,%d,%llu,%.3f,%.1f,%s\n",
            algo,
            fichier,
            inst->n,
            inst->enveloppe,
            inst->pas,
            sol->votes,
            sol->cout,
            sol->nb_pris,
            sol->operations,
            sol->temps_ms,
            (double)sol->memoire_octets / 1024.0,
            statut);
}
