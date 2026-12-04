/* ============================================================================
 *  Projet final - Algorithmie comparative
 *  Sujet B - Allocation de budget participatif
 *
 *  projet.h : types communs et prototypes partages par tous les modules.
 *
 *  Tous les calculs se font sur des entiers 64 bits (long long), comme
 *  l'impose le sujet.
 * ==========================================================================*/
#ifndef PROJET_H
#define PROJET_H

#include <stddef.h>
#include <stdio.h>

#define VERSION_PROJET "1.0"

/* Codes de retour du programme. */
#define SORTIE_OK            0
#define SORTIE_USAGE         1
#define SORTIE_ENTREE        2   /* fichier d'entree invalide                */
#define SORTIE_REFUS         3   /* calcul refuse (trop long / trop de RAM)  */
#define SORTIE_VERIF         4   /* l'auto-verification a echoue             */

/* --------------------------------------------------------------------------
 *  Un projet du budget participatif.
 *  quartier vaut -1 quand le fichier ne contient pas la 4e colonne.
 *  q_idx est l'indice compact du quartier (0 .. nb_quartiers-1).
 * ------------------------------------------------------------------------*/
typedef struct {
    long long id;
    long long cout;       /* cout reel, en euros                            */
    long long votes;
    long long cout_calc;  /* cout utilise par l'algorithme (apres arrondi)  */
    long long quartier;
    int       q_idx;
} Projet;

/* --------------------------------------------------------------------------
 *  Une instance du probleme.
 *  Les projets sont tries par identifiant croissant des la lecture : c'est
 *  l'ordre canonique utilise par la regle de departage (voir README).
 * ------------------------------------------------------------------------*/
typedef struct {
    Projet    *projets;
    int        n;
    long long  enveloppe;        /* enveloppe reelle, en euros              */
    long long  enveloppe_calc;   /* enveloppe utilisee par l'algorithme     */
    long long  pas;              /* 1 si pas d'arrondi, sinon le pas        */
    int        avec_quartiers;   /* 1 si la 4e colonne est presente         */
    int        nb_quartiers;
    int        contrainte_quartiers; /* bonus : >= 1 projet par quartier    */
} Instance;

/* --------------------------------------------------------------------------
 *  Une solution produite par un algorithme.
 *  pris[i] vaut 1 si le projet d'indice i (ordre des identifiants croissants)
 *  est finance.
 * ------------------------------------------------------------------------*/
typedef struct {
    long long          votes;
    long long          cout;          /* cout reel des projets retenus      */
    unsigned char     *pris;
    int                nb_pris;
    int                n;
    unsigned long long operations;
    double             temps_ms;
    size_t             memoire_octets;  /* memoire allouee par l'algorithme */
    int                complet;         /* 0 = calcul refuse / impossible   */
    char               message[256];
} Solution;

/* ----------------------------- io.c -------------------------------------- */
int  instance_lire(const char *chemin, Instance *inst,
                   char *erreur, size_t taille_erreur);
void instance_liberer(Instance *inst);
void instance_appliquer_arrondi(Instance *inst, long long pas, int mode);
/* modes d'arrondi */
#define ARRONDI_PROCHE 0
#define ARRONDI_INF    1
#define ARRONDI_SUP    2

void solution_init(Solution *sol, int n);
void solution_liberer(Solution *sol);
void solution_copier(Solution *dst, const Solution *src);
void solution_recalculer(const Instance *inst, Solution *sol);
int  solution_mieux(const Solution *a, const Solution *b, int n);
int  solution_verifier(const Instance *inst, const Solution *sol,
                       char *erreur, size_t taille_erreur);
void solution_afficher(const Instance *inst, const Solution *sol, FILE *f);
void solution_afficher_csv(const Instance *inst, const Solution *sol,
                           const char *algo, const char *fichier,
                           const char *statut, FILE *f);
void csv_entete(FILE *f);

/* ----------------------------- outils.c ---------------------------------- */
double     chrono_ms(void);
size_t     memoire_pic_octets(void);
void       trier_par_ratio(const Instance *inst, int *ordre);
long long  cout_total_reel(const Instance *inst, const unsigned char *pris);
long long  votes_total(const Instance *inst, const unsigned char *pris);

/* ----------------------------- algorithmes ------------------------------- */
void algo_glouton(const Instance *inst, Solution *sol);
int  algo_exhaustif(const Instance *inst, Solution *sol, int n_max, int force);
int  algo_pd(const Instance *inst, Solution *sol, size_t memoire_max);
int  algo_pd_eco(const Instance *inst, Solution *sol, size_t memoire_max);
void algo_backtracking(const Instance *inst, Solution *sol,
                       int elagage_rapide, unsigned long long limite_noeuds);

/* bonus : contrainte "au moins un projet par quartier" */
void algo_glouton_quartiers(const Instance *inst, Solution *sol);
int  algo_exhaustif_quartiers(const Instance *inst, Solution *sol,
                              int n_max, int force);
int  algo_pd_quartiers(const Instance *inst, Solution *sol, size_t memoire_max);

#endif /* PROJET_H */
