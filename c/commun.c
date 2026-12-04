/*
 * commun.c - Code des fonctions utilitaires du kit
 *
 * Vous n'avez pas besoin de modifier ce fichier.
 * Les explications d'utilisation se trouvent dans commun.h.
 */

/* Cette ligne active clock_gettime sous Linux et macOS.
   Elle doit rester AVANT tous les #include. */
#define _POSIX_C_SOURCE 200809L

#include "commun.h"

#include <errno.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <windows.h>
#else
#include <time.h>
#endif

/* ------------------------------------------------------------------ */
/* 1. Mesure du temps                                                  */
/* ------------------------------------------------------------------ */

double chrono_ms(void)
{
#ifdef _WIN32
    /* Sous Windows : compteur haute précision du système. */
    LARGE_INTEGER frequence, compteur;
    QueryPerformanceFrequency(&frequence);
    QueryPerformanceCounter(&compteur);
    return (double)compteur.QuadPart * 1000.0 / (double)frequence.QuadPart;
#else
    /* Sous Linux et macOS : horloge "monotone", qui ne recule jamais,
       même si l'heure de l'ordinateur change. */
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec * 1000.0 + (double)t.tv_nsec / 1000000.0;
#endif
}

void afficher_temps(const char *cle, double duree_ms)
{
    fprintf(stderr, "%s %.3f\n", cle, duree_ms);
}

/* ------------------------------------------------------------------ */
/* 2. Erreurs                                                          */
/* ------------------------------------------------------------------ */

void erreur(const char *format, ...)
{
    va_list arguments;

    fprintf(stderr, "ERREUR ");
    va_start(arguments, format);
    vfprintf(stderr, format, arguments);
    va_end(arguments);
    fprintf(stderr, "\n");

    exit(1);
}

/* ------------------------------------------------------------------ */
/* 3. Lecture de fichier                                               */
/* ------------------------------------------------------------------ */

FILE *ouvrir_fichier(const char *chemin)
{
    FILE *fichier = fopen(chemin, "r");
    if (fichier == NULL) {
        erreur("impossible d'ouvrir le fichier %s", chemin);
    }
    return fichier;
}

int lire_ligne(FILE *fichier, char *tampon, size_t taille)
{
    size_t longueur;

    /* fgets lit au plus taille-1 caractères et ajoute '\0' à la fin.
       Il renvoie NULL quand il n'y a plus rien à lire. */
    if (fgets(tampon, (int)taille, fichier) == NULL) {
        return 0;
    }

    longueur = strlen(tampon);

    /* Si la ligne ne se termine pas par '\n' et que le fichier n'est pas
       fini, c'est que la ligne était trop longue pour le tampon. */
    if (longueur > 0 && tampon[longueur - 1] != '\n' && !feof(fichier)) {
        erreur("ligne trop longue (plus de %zu caracteres)", taille - 2);
    }

    /* On retire '\n' puis '\r' (fichiers créés sous Windows). */
    if (longueur > 0 && tampon[longueur - 1] == '\n') {
        tampon[--longueur] = '\0';
    }
    if (longueur > 0 && tampon[longueur - 1] == '\r') {
        tampon[--longueur] = '\0';
    }
    return 1;
}

int decouper(char *ligne, char *mots[], int maximum)
{
    int nombre = 0;
    char *p = ligne;

    while (*p != '\0') {
        /* On saute les espaces et tabulations. */
        while (*p == ' ' || *p == '\t') {
            p++;
        }
        if (*p == '\0') {
            break;
        }

        /* Début d'un mot : on le range s'il reste de la place. */
        if (nombre < maximum) {
            mots[nombre] = p;
        }
        nombre++;

        /* On avance jusqu'à la fin du mot. */
        while (*p != '\0' && *p != ' ' && *p != '\t') {
            p++;
        }
        /* On termine le mot par '\0' pour en faire une chaîne séparée. */
        if (*p != '\0') {
            *p = '\0';
            p++;
        }
    }
    return nombre;
}

int texte_vers_entier(const char *texte, long long *resultat)
{
    char *fin;
    long long valeur;

    if (texte == NULL || *texte == '\0') {
        return 0;
    }

    errno = 0;
    valeur = strtoll(texte, &fin, 10);

    /* errno != 0 : nombre trop grand.
       *fin != '\0' : il reste des caractères qui ne sont pas des chiffres. */
    if (errno != 0 || *fin != '\0') {
        return 0;
    }

    *resultat = valeur;
    return 1;
}

/* ------------------------------------------------------------------ */
/* 4. Mémoire                                                          */
/* ------------------------------------------------------------------ */

void *allouer(size_t nombre, size_t taille)
{
    void *memoire;

    /* On vérifie que nombre * taille ne dépasse pas la plus grande
       taille possible, sinon la multiplication donnerait un résultat faux. */
    if (taille != 0 && nombre > SIZE_MAX / taille) {
        erreur("memoire insuffisante : demande trop grande");
    }

    /* calloc réserve la mémoire ET la remplit de zéros. */
    memoire = calloc(nombre, taille);
    if (memoire == NULL && nombre > 0 && taille > 0) {
        erreur("memoire insuffisante : impossible de reserver %zu octets",
               nombre * taille);
    }
    return memoire;
}
