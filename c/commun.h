/*
 * commun.h - Fonctions utilitaires du kit
 *
 * Ce fichier déclare des fonctions qui ne sont PAS des algorithmes.
 * Elles servent à :
 *   - mesurer le temps de calcul ;
 *   - afficher une erreur et arrêter le programme proprement ;
 *   - lire un fichier ligne par ligne ;
 *   - découper une ligne en mots ;
 *   - convertir un texte en nombre entier, en vérifiant qu'il est valide ;
 *   - réserver de la mémoire, en vérifiant que la réservation a réussi.
 *
 * Utilisation : ajoutez  #include "commun.h"  en haut de votre fichier .c,
 * puis compilez votre fichier AVEC commun.c :
 *
 *     gcc -std=c11 -O2 -Wall -Wextra -o programme mon_fichier.c commun.c
 */

#ifndef COMMUN_H
#define COMMUN_H

#include <stdio.h>
#include <stddef.h>

/* ------------------------------------------------------------------ */
/* 1. Mesure du temps                                                  */
/* ------------------------------------------------------------------ */

/*
 * Renvoie l'heure actuelle en millisecondes.
 * La valeur seule n'a pas de sens : on fait toujours la différence
 * entre deux appels.
 *
 * Exemple :
 *     double debut = chrono_ms();
 *     ... votre algorithme ...
 *     double duree = chrono_ms() - debut;
 */
double chrono_ms(void);

/*
 * Affiche une durée sur la sortie d'erreur (stderr), au format attendu
 * par le script de mesure. Exemple : afficher_temps("TEMPS_MS", duree);
 * affiche la ligne :   TEMPS_MS 12.345
 */
void afficher_temps(const char *cle, double duree_ms);

/* ------------------------------------------------------------------ */
/* 2. Erreurs                                                          */
/* ------------------------------------------------------------------ */

/*
 * Affiche "ERREUR " suivi de votre message sur stderr,
 * puis arrête le programme avec le code 1.
 * S'utilise comme printf :
 *     erreur("la ligne %d est invalide", numero_ligne);
 */
void erreur(const char *format, ...);

/* ------------------------------------------------------------------ */
/* 3. Lecture de fichier                                               */
/* ------------------------------------------------------------------ */

/*
 * Ouvre un fichier en lecture.
 * Si le fichier n'existe pas, le programme s'arrête avec une erreur.
 * Pensez à appeler fclose(fichier) quand vous avez fini.
 */
FILE *ouvrir_fichier(const char *chemin);

/*
 * Lit la ligne suivante du fichier et la range dans "tampon".
 * Le retour à la ligne final (\n ou \r\n sous Windows) est supprimé.
 *
 * Renvoie 1 si une ligne a été lue, 0 si le fichier est terminé.
 * Si la ligne est plus longue que le tampon, le programme s'arrête
 * avec une erreur.
 *
 * Exemple :
 *     char ligne[256];
 *     while (lire_ligne(fichier, ligne, sizeof ligne)) {
 *         ... traiter ligne ...
 *     }
 */
int lire_ligne(FILE *fichier, char *tampon, size_t taille);

/*
 * Découpe une ligne en mots séparés par des espaces ou des tabulations.
 * ATTENTION : la ligne est modifiée (les espaces sont remplacés par '\0').
 *
 * Les adresses des mots sont rangées dans le tableau "mots", qui peut
 * contenir au maximum "maximum" mots.
 * Renvoie le nombre TOTAL de mots trouvés. Si ce nombre est plus grand
 * que "maximum", seuls les premiers mots sont rangés : à vous de vérifier.
 *
 * Exemple : pour la ligne "4 5", mots[0] vaut "4" et mots[1] vaut "5",
 * et la fonction renvoie 2.
 */
int decouper(char *ligne, char *mots[], int maximum);

/*
 * Convertit un texte en entier.
 * Renvoie 1 si le texte est un entier valide (exemple : "42", "-7"),
 * et range la valeur dans *resultat.
 * Renvoie 0 sinon (exemple : "4a", "", "12.5", nombre trop grand).
 */
int texte_vers_entier(const char *texte, long long *resultat);

/* ------------------------------------------------------------------ */
/* 4. Mémoire                                                          */
/* ------------------------------------------------------------------ */

/*
 * Réserve un tableau de "nombre" éléments de "taille" octets chacun,
 * rempli de zéros. Si la mémoire manque, le programme s'arrête avec
 * une erreur claire au lieu de planter.
 *
 * Exemple : un tableau de 1000 entiers
 *     int *tableau = allouer(1000, sizeof(int));
 *     ...
 *     free(tableau);
 */
void *allouer(size_t nombre, size_t taille);

#endif
