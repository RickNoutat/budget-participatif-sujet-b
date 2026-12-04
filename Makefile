# ============================================================================
#  Projet final - Algorithmie comparative / Sujet B - Allocation de budget
#
#  Ce Makefile ne compile rien lui-meme : il enchaine les commandes de la
#  partie commune du sujet. La compilation du C est dans c/Makefile.
#
#      make              -> compile c/budget, c/vide, c/lanceur_memoire
#                           et data/generateur
#      make donnees      -> (re)genere les jeux de donnees dans data/donnees
#      make tests        -> batterie de tests de l'implementation C
#      make tests-py     -> la meme batterie sur l'implementation Python
#      make comparer     -> verifie que C et Python rendent exactement la
#                           meme chose sur tests/cas_tests.txt
#      make mesures      -> mesures des deux langages dans results/mesures.csv
#      make graphiques   -> graphiques de results/ a partir du CSV
#      make ecart        -> ecart entre le glouton et l'optimum
#      make arrondi      -> ce que coute et ce que rapporte --arrondi
#      make clean        -> supprime les binaires et les objets
#
#  README.md detaille chaque commande et son resultat attendu.
# ============================================================================
CC      ?= cc
CFLAGS  ?= -std=c11 -O2 -Wall -Wextra -Wpedantic
LDLIBS  := -lm
PYTHON  ?= python3

BUDGET_PY := $(PYTHON) python/budget.py
MESURES   := results/mesures.csv

.PHONY: tout all donnees tests tests-py comparer mesures graphiques \
        ecart arrondi clean
tout: c/budget data/generateur
all: tout

c/budget c/vide c/lanceur_memoire:
	$(MAKE) -C c

data/generateur: data/generateur.c
	$(CC) $(CFLAGS) -o $@ $< $(LDLIBS)

donnees: data/generateur
	sh scripts/generer_donnees.sh

tests: tout
	sh scripts/tests.sh

# La meme batterie, mais pointee sur l'implementation Python : c'est le test
# de non-regression entre les deux langages.
# EXTRA_GEN reduit les couts dans les sections aleatoires, donc la taille des
# tableaux de la programmation dynamique : la batterie passe de plusieurs
# heures a quelques minutes, et les ex aequo deviennent plus frequents, ce qui
# eprouve davantage la regle de departage.
tests-py: tout
	BUDGET="$(BUDGET_PY)" GENERATEUR="$(PYTHON) data/generateur.py" \
	EXTRA_GEN="--cout-min=1 --cout-max=60 --votes-min=1 --votes-max=40" \
	sh scripts/tests.sh

comparer: tout
	$(PYTHON) scripts/comparer.py \
	    --cmd1 "c/budget" \
	    --cmd2 "$(BUDGET_PY)" \
	    --cas tests/cas_tests.txt

# Les mesures s'ajoutent au CSV : on le repart de zero pour que le fichier
# corresponde exactement a une seule campagne.
mesures: tout
	rm -f $(MESURES)
	$(PYTHON) scripts/mesurer.py --langage "C" \
	    --cmd "c/budget" --cas bench/cas_mesures.txt --sortie $(MESURES)
	$(PYTHON) scripts/mesurer.py --langage "Python" \
	    --cmd "$(BUDGET_PY)" --cas bench/cas_mesures.txt --sortie $(MESURES)
	$(PYTHON) scripts/mesurer.py --langage "C (programme vide)" \
	    --cmd "c/vide" --cas bench/cas_vide.txt --sortie $(MESURES)
	$(PYTHON) scripts/mesurer.py --langage "Python (programme vide)" \
	    --cmd "$(PYTHON) python/vide.py" --cas bench/cas_vide.txt \
	    --sortie $(MESURES)

graphiques: $(MESURES)
	$(PYTHON) scripts/tracer.py --mesures $(MESURES) --sortie results

# Les deux analyses chiffrees que citent les parties 5 et 6 du rapport.
ecart: tout
	$(PYTHON) scripts/ecart_glouton.py --sortie results/ecart_glouton.csv

arrondi: tout
	$(PYTHON) scripts/arrondi.py --sortie results/arrondi.csv

clean:
	$(MAKE) -C c clean
	rm -f data/generateur
	rm -rf python/__pycache__ python/sujetb/__pycache__
