/*
 * lanceur_memoire.c - Petit programme utilisé par scripts/mesurer.py
 *
 * Utile uniquement sous Linux, macOS et WSL. Inutile sous Windows.
 *
 * Pourquoi ce programme ?
 * Quand Python lance un programme, le système compte parfois la mémoire
 * de Python dans celle du programme lancé. La mesure est alors fausse.
 * Ce petit lanceur, écrit en C, lance votre programme à la place de Python :
 * la mémoire mesurée est alors uniquement celle de votre programme.
 *
 * Fonctionnement :
 *     ./lanceur_memoire <programme> [arguments...]
 * lance le programme, attend sa fin, puis écrit sur stderr :
 *     MEMOIRE_PIC_KO <pic de mémoire en kilo-octets>
 * et se termine avec le même code de sortie que le programme.
 *
 * Compilation (depuis le dossier c/) :
 *     gcc -std=c11 -O2 -Wall -Wextra -o lanceur_memoire lanceur_memoire.c
 *
 * Vous n'avez pas besoin de modifier ce fichier.
 */

#define _DEFAULT_SOURCE
#define _DARWIN_C_SOURCE

#include <stdio.h>
#include <stdlib.h>
#include <sys/resource.h>
#include <sys/time.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

int main(int argc, char *argv[])
{
    pid_t enfant;
    int statut;
    struct rusage usage;
    long pic_ko;

    if (argc < 2) {
        fprintf(stderr, "ERREUR utilisation : %s <programme> [arguments...]\n", argv[0]);
        return 1;
    }

    /* fork crée une copie de ce petit programme (peu de mémoire). */
    enfant = fork();
    if (enfant < 0) {
        perror("fork");
        return 1;
    }

    if (enfant == 0) {
        /* Dans la copie : on remplace ce programme par le vôtre. */
        execvp(argv[1], &argv[1]);
        fprintf(stderr, "ERREUR impossible de lancer %s\n", argv[1]);
        _exit(127);
    }

    /* On attend la fin de votre programme et on récupère ses statistiques. */
    if (wait4(enfant, &statut, 0, &usage) < 0) {
        perror("wait4");
        return 1;
    }

#ifdef __APPLE__
    pic_ko = (long)(usage.ru_maxrss / 1024);   /* macOS : en octets */
#else
    pic_ko = (long)usage.ru_maxrss;            /* Linux : déjà en Ko */
#endif
    fprintf(stderr, "MEMOIRE_PIC_KO %ld\n", pic_ko);

    if (WIFEXITED(statut)) {
        return WEXITSTATUS(statut);
    }
    return 128 + WTERMSIG(statut);
}
