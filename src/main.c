/* ============================================================================
 *  main.c - interface en ligne de commande
 *
 *  Usage : budget [options] fichier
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

static void aide(FILE *f)
{
    fprintf(f,
"Sujet B - Allocation de budget participatif (version " VERSION_PROJET ")\n"
"\n"
"Usage : budget [options] fichier\n"
"        budget [options] -            (lit l'entree standard)\n"
"\n"
"Options :\n"
"  --algo=NOM            glouton (defaut), exhaustif, pd, pd-eco,\n"
"                        backtracking, ou tous\n"
"  --format=texte|csv    format de sortie (defaut texte)\n"
"  --entete-csv          ecrit la ligne d'en-tete du CSV\n"
"  --arrondi=N           arrondit les couts a un multiple de N euros et\n"
"                        calcule en unites de N (0 ou 1 = pas d'arrondi)\n"
"  --arrondi-mode=M      proche (defaut), inf ou sup\n"
"  --max-exhaustif=N     refuse la recherche exhaustive au-dela de N\n"
"                        projets (defaut 30)\n"
"  --memoire-max=Mo      plafond memoire des tableaux de la PD (defaut 1024)\n"
"  --elagage=strict|rapide   mode d'elagage du backtracking (defaut strict)\n"
"  --limite-noeuds=N     garde-fou du backtracking (defaut 200000000)\n"
"  --quartiers           BONUS : impose au moins un projet par quartier\n"
"                        (le fichier doit avoir une 4e colonne)\n"
"  --force               passe outre les refus de la recherche exhaustive\n"
"  --details             ajoute temps et memoire sur la sortie d'erreur\n"
"  --aide                affiche ce message\n"
"\n"
"Sortie texte :\n"
"  VOTES <total de votes>\n"
"  COUT <total des couts>\n"
"  PROJETS <identifiants par ordre croissant>\n"
"  OPERATIONS <travail effectue>\n"
"\n"
"Codes de retour : 0 ok, 1 usage, 2 entree invalide, 3 calcul refuse,\n"
"                  4 auto-verification en echec.\n");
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
    sol->complet = 0;
    snprintf(sol->message, sizeof(sol->message), "algorithme inconnu : %s", algo);
    return -1;
}

static int executer(const char *algo, Instance *inst, const Options *o,
                    int plusieurs)
{
    Solution sol;
    char erreur[256];
    const char *statut = "ok";
    int rc, code = SORTIE_OK;

    solution_init(&sol, inst->n);
    rc = lancer(algo, inst, &sol, o);

    if (rc != 0) {
        statut = "refuse";
        fprintf(stderr, "[%s] %s\n", algo,
                sol.message[0] ? sol.message : "calcul impossible");
        code = SORTIE_REFUS;
        if (o->format_csv)
            solution_afficher_csv(inst, &sol, algo, o->fichier, statut, stdout);
        solution_liberer(&sol);
        return code;
    }

    /* ---- auto-verification ---- */
    if (solution_verifier(inst, &sol, erreur, sizeof(erreur)) != 0) {
        if (inst->pas > 1 && sol.cout > inst->enveloppe) {
            /* consequence connue de l'arrondi, pas un bug : on le signale */
            statut = "depassement";
            fprintf(stderr, "[%s] ATTENTION : l'arrondi au multiple de %lld "
                    "fait depasser l'enveloppe de %lld euros\n",
                    algo, inst->pas, sol.cout - inst->enveloppe);
        } else {
            fprintf(stderr, "[%s] ECHEC DE L'AUTO-VERIFICATION : %s\n",
                    algo, erreur);
            if (o->format_csv)
                solution_afficher_csv(inst, &sol, algo, o->fichier,
                                      "invalide", stdout);
            solution_liberer(&sol);
            return SORTIE_VERIF;
        }
    }

    if (o->format_csv) {
        solution_afficher_csv(inst, &sol, algo, o->fichier, statut, stdout);
    } else {
        if (plusieurs) printf("# %s\n", algo);
        solution_afficher(inst, &sol, stdout);
        if (plusieurs) printf("\n");
    }
    if (o->details)
        fprintf(stderr, "[%s] temps %.3f ms, memoire %.1f Ko, "
                "pic du processus %.1f Mo\n",
                algo, sol.temps_ms, (double)sol.memoire_octets / 1024.0,
                (double)memoire_pic_octets() / 1048576.0);

    solution_liberer(&sol);
    return code;
}

int main(int argc, char **argv)
{
    Options o;
    Instance inst;
    char erreur[256];
    const char *v;
    int i, code = SORTIE_OK;

    o.algo = "glouton";
    o.fichier = NULL;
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

    for (i = 1; i < argc; i++) {
        const char *a = argv[i];
        if (strcmp(a, "--aide") == 0 || strcmp(a, "-h") == 0
            || strcmp(a, "--help") == 0) {
            aide(stdout);
            return SORTIE_OK;
        } else if (vaut(a, "--algo", &v)) {
            o.algo = v;
        } else if (vaut(a, "--format", &v)) {
            if (strcmp(v, "csv") == 0) o.format_csv = 1;
            else if (strcmp(v, "texte") == 0) o.format_csv = 0;
            else { fprintf(stderr, "format inconnu : %s\n", v); return SORTIE_USAGE; }
        } else if (strcmp(a, "--entete-csv") == 0) {
            o.entete_csv = 1;
        } else if (vaut(a, "--arrondi", &v)) {
            o.pas = strtoll(v, NULL, 10);
            if (o.pas < 0) { fprintf(stderr, "--arrondi doit etre positif\n");
                             return SORTIE_USAGE; }
        } else if (vaut(a, "--arrondi-mode", &v)) {
            if      (strcmp(v, "proche") == 0) o.mode_arrondi = ARRONDI_PROCHE;
            else if (strcmp(v, "inf") == 0)    o.mode_arrondi = ARRONDI_INF;
            else if (strcmp(v, "sup") == 0)    o.mode_arrondi = ARRONDI_SUP;
            else { fprintf(stderr, "mode d'arrondi inconnu : %s\n", v);
                   return SORTIE_USAGE; }
        } else if (vaut(a, "--max-exhaustif", &v)) {
            o.max_exhaustif = (int)strtol(v, NULL, 10);
        } else if (vaut(a, "--memoire-max", &v)) {
            double mo = strtod(v, NULL);
            if (mo <= 0) { fprintf(stderr, "--memoire-max doit etre positif\n");
                           return SORTIE_USAGE; }
            o.memoire_max = (size_t)(mo * 1048576.0);
        } else if (vaut(a, "--elagage", &v)) {
            if      (strcmp(v, "strict") == 0) o.elagage_rapide = 0;
            else if (strcmp(v, "rapide") == 0) o.elagage_rapide = 1;
            else { fprintf(stderr, "elagage inconnu : %s\n", v);
                   return SORTIE_USAGE; }
        } else if (vaut(a, "--limite-noeuds", &v)) {
            o.limite_noeuds = strtoull(v, NULL, 10);
        } else if (strcmp(a, "--quartiers") == 0) {
            o.quartiers = 1;
        } else if (strcmp(a, "--force") == 0) {
            o.force = 1;
        } else if (strcmp(a, "--details") == 0) {
            o.details = 1;
        } else if (a[0] == '-' && a[1] == '-') {
            fprintf(stderr, "option inconnue : %s (--aide pour la liste)\n", a);
            return SORTIE_USAGE;
        } else {
            if (o.fichier) {
                fprintf(stderr, "un seul fichier attendu\n");
                return SORTIE_USAGE;
            }
            o.fichier = a;
        }
    }

    if (o.entete_csv) csv_entete(stdout);

    if (!o.fichier) {
        if (o.entete_csv) return SORTIE_OK;
        aide(stderr);
        return SORTIE_USAGE;
    }

    if (instance_lire(o.fichier, &inst, erreur, sizeof(erreur)) != 0) {
        fprintf(stderr, "ENTREE INVALIDE : %s\n", erreur);
        return SORTIE_ENTREE;
    }

    if (o.quartiers) {
        if (!inst.avec_quartiers) {
            fprintf(stderr, "ENTREE INVALIDE : --quartiers demande une 4e "
                    "colonne 'quartier' sur chaque ligne de projet\n");
            instance_liberer(&inst);
            return SORTIE_ENTREE;
        }
        inst.contrainte_quartiers = 1;
    }

    instance_appliquer_arrondi(&inst, o.pas, o.mode_arrondi);

    if (strcmp(o.algo, "tous") == 0) {
        static const char *liste[] = { "glouton", "exhaustif", "pd",
                                       "pd-eco", "backtracking" };
        size_t k;
        for (k = 0; k < sizeof(liste) / sizeof(liste[0]); k++) {
            int r = executer(liste[k], &inst, &o, 1);
            if (r == SORTIE_VERIF) code = SORTIE_VERIF;
        }
    } else {
        code = executer(o.algo, &inst, &o, 0);
    }

    instance_liberer(&inst);
    return code;
}
