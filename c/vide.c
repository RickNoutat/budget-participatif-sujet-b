/* ============================================================================
 *  vide.c - programme qui ne fait rien.
 *
 *  La partie commune du sujet demande de mesurer un programme vide pour
 *  connaitre la memoire de base du langage : c'est cette base qu'il faut
 *  retrancher des mesures pour comparer honnetement C et Python.
 *
 *  Il accepte et ignore ses arguments, pour etre lance par
 *  scripts/mesurer.py exactement comme le vrai programme.
 * ==========================================================================*/
#include "commun.h"

int main(int argc, char *argv[])
{
    (void)argc;
    (void)argv;
    afficher_temps("TEMPS_MS", 0.0);
    return 0;
}
