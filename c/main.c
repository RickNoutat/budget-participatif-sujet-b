/* ============================================================================
 *  main.c - interface en ligne de commande
 *
 *  Utilisation : budget <algorithme> <fichier> [options]
 *
 *  L'interface, le format de sortie et les codes de retour sont ceux
 *  imposes par la partie commune du sujet :
 *      - les resultats vont sur la sortie standard ;
 *      - la duree du calcul va sur la sortie d'erreur (TEMPS_MS) ;
 *      - toute erreur affiche "ERREUR <explication>" sur la sortie d'erreur
 *        et le programme se termine avec le code 1.
 * ==========================================================================*/
#include "projet.h"

#include <stdlib.h>
#include <string.h>

typedef struct {
    const char *algo;
    const char *fichier;
    int    format_csv;
    int    entete_csv;
    long long pas;
    int    mode_arrondi;
    int    max_exhaustif;
    size_t memoire_max;
    int    elagage_rapide;
    unsigned long long limite_noeuds;
    int    quartiers;
    int    force;
    int    details;
} Options;

/* Liste des algorithmes acceptes, et cle du temps associee pour "tous". */
static const char *ALGOS[]     = { "glouton", "exhaustif", "pd",
                                   "pd-eco", "backtracking", "mitm" };
static const char *CLES_TEMPS[] = { "TEMPS_GLOUTON_MS", "TEMPS_EXHAUSTIF_MS",
                                    "TEMPS_PD_MS", "TEMPS_PD_ECO_MS",
                                    "TEMPS_BACKTRACKING_MS", "TEMPS_MITM_MS" };
#define NB_ALGOS ((int)(sizeof(ALGOS) / sizeof(ALGOS[0])))

static void aide(FILE *f)
{
    fprintf(f,
"Sujet B - Allocation de budget participatif (version " VERSION_PROJET ")\n"
"\n"
"Utilisation : budget <algorithme> <fichier> [options]\n"
"              budget <algorithme> -  [options]   (lit l'entree standard)\n"
"\n"
"Algorithmes : glouton, exhaustif, pd, pd-eco, backtracking, mitm, tous\n"
"\n"
"  mitm est le COMPLEMENT : rencontre au milieu (Horowitz-Sahni 1974).\n"
"  Exact, hors sujet : il coupe les projets en deux moities.\n"
"\n"
"Options :\n"
"  --format=texte|csv    format de sortie (defaut texte)\n"
"  --entete-csv          ecrit la ligne d'en-tete du CSV\n"
"  --arrondi=N           arrondit les couts a un multiple de N euros et\n"
"                        calcule en unites de N (0 ou 1 = pas d'arrondi)\n"
"  --arrondi-mode=M      proche (defaut), inf ou sup\n"
"  --max-exhaustif=N     refuse la recherche exhaustive au-dela de N\n"
"                        projets (defaut 30)\n"
"  --memoire-max=Mo      plafond memoire des tableaux de la PD et de la\n"
"                        moitie stockee par mitm (defaut 1024)\n"
"  --elagage=strict|rapide   mode d'elagage du backtracking (defaut strict)\n"
"  --limite-noeuds=N     garde-fou du backtracking (defaut 200000000)\n"
"  --quartiers           BONUS : impose au moins un projet par quartier\n"
"                        (le fichier doit avoir une 4e colonne)\n"
"  --force               passe outre les refus de la recherche exhaustive\n"
"  --details             ajoute memoire et detail sur la sortie d'erreur\n"
"  --aide                affiche ce message\n"
"\n"
"Sortie standard :\n"
"  VOTES <total de votes>\n"
"  COUT <total des couts>\n"
"  PROJETS <identifiants par ordre croissant>\n"
"  OPERATIONS <travail effectue>\n"
"\n"
"Sortie d'erreur :\n"
"  TEMPS_MS <duree du calcul>      (une cle par algorithme avec \"tous\")\n"
"\n"
"Codes de retour : 0 si tout va bien, 1 en cas d'erreur.\n");
}

static int vaut(const char *arg, const char *cle, const char **valeur)
{
    size_t l = strlen(cle);
    if (strncmp(arg, cle, l) == 0 && arg[l] == '=') {
        *valeur = arg + l + 1;
        return 1;
    }
    return 0;
}

/* Lance l'algorithme demande. Renvoie 0 si le calcul a abouti, -1 sinon. */
static int lancer(const char *algo, const Instance *inst, Solution *sol,
                  const Options *o)
{
    snprintf(sol->message, sizeof(sol->message), "%s", "");

    if (strcmp(algo, "glouton") == 0) {
        if (inst->contrainte_quartiers) algo_glouton_quartiers(inst, sol);
        else                            algo_glouton(inst, sol);
        return sol->complet ? 0 : -1;
    }
    if (strcmp(algo, "exhaustif") == 0) {
        if (inst->contrainte_quartiers)
            return algo_exhaustif_quartiers(inst, sol, o->max_exhaustif, o->force);
        return algo_exhaustif(inst, sol, o->max_exhaustif, o->force);
    }
    if (strcmp(algo, "pd") == 0) {
        if (inst->contrainte_quartiers)
            return algo_pd_quartiers(inst, sol, o->memoire_max);
        return algo_pd(inst, sol, o->memoire_max);
    }
    if (strcmp(algo, "pd-eco") == 0) {
        if (inst->contrainte_quartiers)
            return algo_pd_quartiers(inst, sol, o->memoire_max);
        return algo_pd_eco(inst, sol, o->memoire_max);
    }
    if (strcmp(algo, "backtracking") == 0) {
        if (inst->contrainte_quartiers) {
            sol->complet = 0;
            snprintf(sol->message, sizeof(sol->message),
                     "la contrainte de quartiers n'est pas implementee pour "
                     "le backtracking (utilisez pd ou exhaustif)");
            return -1;
        }
        algo_backtracking(inst, sol, o->elagage_rapide, o->limite_noeuds);
        return sol->complet ? 0 : -1;
    }
    if (strcmp(algo, "mitm") == 0) {
        if (inst->contrainte_quartiers) {
            sol->complet = 0;
            snprintf(sol->message, sizeof(sol->message),
                     "la contrainte de quartiers n'est pas implementee pour "
                     "mitm (utilisez pd ou exhaustif)");
            return -1;
        }
        return algo_mitm(inst, sol, o->memoire_max);
    }
    sol->complet = 0;
    snprintf(sol->message, sizeof(sol->message), "algorithme inconnu : %s", algo);
    return -1;
}

/* Execute un algorithme et affiche son resultat.
 * cle_temps est la cle a utiliser sur la sortie d'erreur ; plusieurs vaut 1
 * quand on enchaine tous les algorithmes. */
static void executer(const char *algo, Instance *inst, const Options *o,
                     const char *cle_temps, int plusieurs)
{
    Solution sol;
    char message[256];
    const char *statut = "ok";

    solution_init(&sol, inst->n);

    if (lancer(algo, inst, &sol, o) != 0) {
        /* Un calcul refuse (trop de projets, trop de memoire, garde-fou
         * atteint) est une erreur comme une autre : on le dit et on sort. */
        erreur("[%s] %s", algo,
               sol.message[0] ? sol.message : "calcul impossible");
    }

    /* ---- le programme verifie sa propre reponse ---- */
    if (solution_verifier(inst, &sol, message, sizeof(message)) != 0) {
        if (inst->pas > 1 && sol.cout > inst->enveloppe) {
            /* Consequence connue de l'arrondi, pas un bug : on le signale
             * sans arreter le programme. */
            statut = "arrondi_depasse";
            fprintf(stderr, "ATTENTION [%s] : l'arrondi au multiple de %lld "
                    "fait depasser l'enveloppe de %lld euros\n",
                    algo, inst->pas, sol.cout - inst->enveloppe);
        } else {
            erreur("[%s] auto-verification en echec : %s", algo, message);
        }
    }

    if (o->format_csv) {
        solution_afficher_csv(inst, &sol, algo, o->fichier, statut, stdout);
    } else {
        if (plusieurs) printf("# %s\n", algo);
        solution_afficher(inst, &sol, stdout);
        if (plusieurs) printf("\n");
    }

    afficher_temps(cle_temps, sol.temps_ms);
    if (o->details)
        fprintf(stderr, "[%s] memoire des tableaux %.1f Ko, "
                "pic du processus %.1f Mo\n", algo,
                (double)sol.memoire_octets / 1024.0,
                (double)memoire_pic_octets() / 1048576.0);

    solution_liberer(&sol);
}

int main(int argc, char **argv)
{
    Options o;
    Instance inst;
    char message[256];
    const char *v;
    int i, k, connu;

    /* --aide est accepte n'importe ou, et avant tout le reste. */
    for (i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--aide") == 0 || strcmp(argv[i], "-h") == 0
            || strcmp(argv[i], "--help") == 0) {
            aide(stdout);
            return 0;
        }
    }

    if (argc < 3)
        erreur("utilisation : %s <algorithme> <fichier> [options] "
               "(--aide pour la liste)", argv[0]);

    o.algo = argv[1];
    o.fichier = argv[2];
    o.format_csv = 0;
    o.entete_csv = 0;
    o.pas = 1;
    o.mode_arrondi = ARRONDI_PROCHE;
    o.max_exhaustif = 30;
    o.memoire_max = (size_t)1024 * 1024 * 1024;
    o.elagage_rapide = 0;
    o.limite_noeuds = 200000000ULL;
    o.quartiers = 0;
    o.force = 0;
    o.details = 0;

    for (i = 3; i < argc; i++) {
        const char *a = argv[i];
        if (vaut(a, "--format", &v)) {
            if      (strcmp(v, "csv") == 0)   o.format_csv = 1;
            else if (strcmp(v, "texte") == 0) o.format_csv = 0;
            else erreur("format inconnu : %s (texte ou csv)", v);
        } else if (strcmp(a, "--entete-csv") == 0) {
            o.entete_csv = 1;
        } else if (vaut(a, "--arrondi", &v)) {
            if (!texte_vers_entier(v, &o.pas) || o.pas < 0)
                erreur("--arrondi attend un entier positif, recu : %s", v);
        } else if (vaut(a, "--arrondi-mode", &v)) {
            if      (strcmp(v, "proche") == 0) o.mode_arrondi = ARRONDI_PROCHE;
            else if (strcmp(v, "inf") == 0)    o.mode_arrondi = ARRONDI_INF;
            else if (strcmp(v, "sup") == 0)    o.mode_arrondi = ARRONDI_SUP;
            else erreur("mode d'arrondi inconnu : %s (proche, inf ou sup)", v);
        } else if (vaut(a, "--max-exhaustif", &v)) {
            long long n;
            if (!texte_vers_entier(v, &n) || n < 0 || n > 64)
                erreur("--max-exhaustif attend un entier de 0 a 64, "
                       "recu : %s", v);
            o.max_exhaustif = (int)n;
        } else if (vaut(a, "--memoire-max", &v)) {
            double mo = strtod(v, NULL);
            if (!(mo > 0)) erreur("--memoire-max attend un nombre de "
                                  "megaoctets positif, recu : %s", v);
            o.memoire_max = (size_t)(mo * 1048576.0);
        } else if (vaut(a, "--elagage", &v)) {
            if      (strcmp(v, "strict") == 0) o.elagage_rapide = 0;
            else if (strcmp(v, "rapide") == 0) o.elagage_rapide = 1;
            else erreur("mode d'elagage inconnu : %s (strict ou rapide)", v);
        } else if (vaut(a, "--limite-noeuds", &v)) {
            long long n;
            if (!texte_vers_entier(v, &n) || n <= 0)
                erreur("--limite-noeuds attend un entier positif, "
                       "recu : %s", v);
            o.limite_noeuds = (unsigned long long)n;
        } else if (strcmp(a, "--quartiers") == 0) {
            o.quartiers = 1;
        } else if (strcmp(a, "--force") == 0) {
            o.force = 1;
        } else if (strcmp(a, "--details") == 0) {
            o.details = 1;
        } else {
            erreur("option inconnue : %s (--aide pour la liste)", a);
        }
    }

    /* On refuse un algorithme inconnu avant de lire le fichier : le message
     * est plus clair, et le comportement est le meme dans les deux langages. */
    connu = (strcmp(o.algo, "tous") == 0);
    for (k = 0; k < NB_ALGOS; k++)
        if (strcmp(o.algo, ALGOS[k]) == 0) connu = 1;
    if (!connu)
        erreur("algorithme inconnu : %s (glouton, exhaustif, pd, pd-eco, "
               "backtracking, mitm ou tous)", o.algo);

    if (instance_lire(o.fichier, &inst, message, sizeof(message)) != 0)
        erreur("%s", message);

    if (o.quartiers) {
        if (!inst.avec_quartiers) {
            instance_liberer(&inst);
            erreur("--quartiers demande une 4e colonne 'quartier' sur chaque "
                   "ligne de projet");
        }
        inst.contrainte_quartiers = 1;
    }

    instance_appliquer_arrondi(&inst, o.pas, o.mode_arrondi);

    if (o.entete_csv) csv_entete(stdout);

    if (strcmp(o.algo, "tous") == 0) {
        for (k = 0; k < NB_ALGOS; k++)
            executer(ALGOS[k], &inst, &o, CLES_TEMPS[k], 1);
    } else {
        executer(o.algo, &inst, &o, "TEMPS_MS", 0);
    }

    instance_liberer(&inst);
    return 0;
}
