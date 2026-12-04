# ============================================================================
#  Makefile de l'implementation C - Sujet B, allocation de budget participatif
#
#      make                 -> c/budget, c/vide et c/lanceur_memoire
#      make budget          -> seulement le programme
#      make lanceur_memoire -> seulement le lanceur de mesure memoire
#      make debug           -> binaire instrumente (ASan + UBSan)
#      make clean           -> supprime les objets et les binaires
#
#  -O2 est impose par la partie commune du sujet.
# ============================================================================
CC      ?= gcc
CFLAGS  ?= -std=c11 -O2 -Wall -Wextra -Wpedantic
LDLIBS  := -lm

SOURCES := io.c outils.c glouton.c exhaustif.c dynamique.c \
           backtracking.c quartiers.c mitm.c main.c commun.c
OBJETS  := $(patsubst %.c,obj/%.o,$(SOURCES))

.PHONY: tout debug clean
tout: budget vide lanceur_memoire

budget: $(OBJETS)
	$(CC) $(CFLAGS) -o $@ $^ $(LDLIBS)

# Programme qui ne fait rien : donne la memoire de base du langage.
vide: vide.c commun.c commun.h
	$(CC) $(CFLAGS) -o $@ vide.c commun.c

# Lanceur utilise par scripts/mesurer.py pour mesurer le pic de memoire
# (Linux, macOS et WSL ; inutile sous Windows).
lanceur_memoire: lanceur_memoire.c
	$(CC) $(CFLAGS) -o $@ $<

obj/%.o: %.c projet.h commun.h | obj
	$(CC) $(CFLAGS) -c -o $@ $<

obj:
	mkdir -p obj

debug:
	$(MAKE) clean
	$(MAKE) CFLAGS="-std=c11 -O1 -g -Wall -Wextra -Wpedantic \
	-fsanitize=address,undefined -fno-omit-frame-pointer" budget

clean:
	rm -rf obj
	rm -f budget vide lanceur_memoire
	rm -f budget.exe vide.exe lanceur_memoire.exe
