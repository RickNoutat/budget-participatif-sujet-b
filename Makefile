# ============================================================================
#  Projet final - Algorithmie comparative / Sujet B - Allocation de budget
#  Compilation :  make            -> ./budget et ./generateur
#                 make debug      -> binaires instrumentes (sanitizers)
#                 make donnees    -> genere les jeux de donnees dans data/
#                 make tests      -> batterie de tests de l'implementation C
#                 make tests-py   -> la meme batterie sur l'implementation Python
#                 make comparer   -> verifie que C et Python rendent la meme chose
#                 make bench      -> mesures du C dans resultats/
#                 make bench-py   -> mesures du Python dans resultats/
#                 make clean      -> supprime les objets
# ============================================================================
CC      ?= cc
CFLAGS  ?= -std=c11 -O2 -Wall -Wextra -Wpedantic
LDLIBS  := -lm
PYTHON  ?= python3

SRC_BUDGET := src/io.c src/outils.c src/glouton.c src/exhaustif.c \
              src/dynamique.c src/backtracking.c src/quartiers.c src/main.c
OBJ_BUDGET := $(patsubst src/%.c,obj/%.o,$(SRC_BUDGET))

.PHONY: all debug donnees tests tests-py comparer bench bench-py clean mrproper

all: budget generateur

budget: $(OBJ_BUDGET)
	$(CC) $(CFLAGS) -o $@ $^ $(LDLIBS)

generateur: tools/generateur.c
	$(CC) $(CFLAGS) -o $@ $< $(LDLIBS)

obj/%.o: src/%.c src/projet.h | obj
	$(CC) $(CFLAGS) -c -o $@ $<

obj:
	mkdir -p obj

debug:
	$(MAKE) clean
	$(MAKE) CFLAGS="-std=c11 -O1 -g -Wall -Wextra -Wpedantic \
	-fsanitize=address,undefined -fno-omit-frame-pointer" all

donnees: all
	./scripts/generer_donnees.sh

tests: all
	./scripts/tests.sh

# La meme batterie de tests, mais en pointant les scripts sur l'implementation
# Python : c'est le test de non-regression entre les deux langages.
tests-py: all
	BUDGET="$(PYTHON) python/budget.py" GENERATEUR="$(PYTHON) python/generateur.py" \
	EXTRA_GEN="--cout-min=1 --cout-max=60 --votes-min=1 --votes-max=40" \
	./scripts/tests.sh

comparer: all
	PYTHON="$(PYTHON)" ./scripts/comparer.sh

bench: all donnees
	./scripts/benchmark.sh

bench-py: all donnees
	PYTHON="$(PYTHON)" ./scripts/benchmark_python.sh

clean:
	rm -rf obj
	rm -rf python/sujetb/__pycache__

mrproper: clean
	rm -f budget generateur
