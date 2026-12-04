#!/bin/bash
# ============================================================================
#  Mesures de l'implementation Python. Produit resultats/mesures_python.csv,
#  au meme format que resultats/mesures.csv (version C), de facon que
#  scripts/comparer_mesures.py puisse joindre les deux et calculer les
#  rapports de vitesse.
#
#  Le perimetre est volontairement plus petit que celui du C : certaines
#  mesures qui prennent une seconde en C prendraient un quart d'heure en
#  Python. Les cas ecartes sont indiques dans resultats/journal_python.txt
#  et le rapport extrapole a partir du debit mesure.
#
#  Duree : environ 5 minutes et demie.
#  Usage : PYTHON=/chemin/python3 scripts/benchmark_python.sh
# ============================================================================
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
B="$PY python/budget.py"
R=resultats
mkdir -p "$R"

MEM=4096          # plafond memoire de la PD, en Mo
J="$R/journal_python.txt"
: > "$J"

echo "Interpreteur : $($PY --version 2>&1)" | tee -a "$J"

mesure() {        # mesure <algo> <fichier> [options...]
    algo=$1; fichier=$2; shift 2
    echo "  $algo $(basename "$fichier") $*"
    $B --algo="$algo" --format=csv --memoire-max=$MEM "$@" "$fichier" \
        >> "$R/mesures_python.csv" 2>>"$J"
}

echo "############ 1. les trois communes ############"
$B --entete-csv --format=csv > "$R/mesures_python.csv"
for f in data/petite_commune.txt data/ville_moyenne.txt data/metropole.txt; do
    mesure glouton      "$f"
    mesure backtracking "$f"
    mesure exhaustif    "$f"          # refus attendu, comme en C
    mesure pd           "$f"          # refus attendu sauf petite commune
done
# la PD exacte en euros : seule la petite commune est atteignable en Python
mesure pd-eco       data/petite_commune.txt
mesure pd-vectorise data/petite_commune.txt
mesure pd-vectorise data/ville_moyenne.txt
# la PD redevient possible partout en arrondissant au millier d'euros
for f in data/petite_commune.txt data/ville_moyenne.txt data/metropole.txt; do
    mesure pd-eco       "$f" --arrondi=1000
    mesure pd-vectorise "$f" --arrondi=1000
done

echo "############ 2. montee en charge de la recherche exhaustive ############"
for k in 10 15 20 22; do
    mesure exhaustif    "data/exhaustif_$k.txt" --max-exhaustif=40
    mesure backtracking "data/exhaustif_$k.txt"
    mesure pd-eco       "data/exhaustif_$k.txt"
    mesure glouton      "data/exhaustif_$k.txt"
done
echo "exhaustif : n>22 ecarte en Python (duree)" >> "$J"

echo "############ 3. PD : influence du nombre de projets (enveloppe fixe) ############"
for k in 50 100 200; do
    mesure pd-eco       "data/n_$k.txt"
    mesure pd-vectorise "data/n_$k.txt"
done
for k in 400 800; do
    mesure pd-vectorise "data/n_$k.txt"
done
echo "pd-eco : n>200 ecarte (duree) ; pd-vectorise : n>800 ecarte" >> "$J"

echo "############ 4. PD : influence de l'enveloppe (200 projets) ############"
for m in 125000 250000; do
    mesure pd-eco       "data/env_$m.txt"
    mesure pd-vectorise "data/env_$m.txt"
done
for m in 500000 1000000; do
    mesure pd-vectorise "data/env_$m.txt"
done
echo "pd-eco : enveloppe>250000 ecartee (duree)" >> "$J"

echo "############ 5. effet de l'arrondi des couts ############"
echo "fichier,algo,pas,mode,votes,cout,enveloppe,depassement,temps_ms,memoire_ko,statut" \
     > "$R/arrondi_python.csv"
mesure_arrondi() {    # mesure_arrondi <fichier> <algo> <pas> <mode>
    f=$1; algo=$2; pas=$3; mode=$4
    if [ "$pas" = "1" ]; then
        l=$($B --algo=$algo --format=csv --memoire-max=$MEM "$f" 2>/dev/null)
    else
        l=$($B --algo=$algo --arrondi=$pas --arrondi-mode=$mode \
               --format=csv --memoire-max=$MEM "$f" 2>/dev/null)
    fi
    [ -z "$l" ] && return
    echo "$l" | awk -F, -v f="$(basename "$f")" -v a="$algo" -v p="$pas" -v m="$mode" \
        '{ d = $7 - $4; if (d < 0) d = 0;
           printf "%s,%s,%s,%s,%s,%s,%s,%d,%s,%s,%s\n",
                  f, a, p, m, $6, $7, $4, d, $10, $11, $12 }' \
        >> "$R/arrondi_python.csv"
}
for f in data/petite_commune.txt data/ville_moyenne.txt data/metropole.txt \
         data/n_400.txt data/env_2000000.txt; do
    echo "  $(basename $f)"
    mesure_arrondi "$f" backtracking 1 reference
    for mode in proche inf sup; do
        mesure_arrondi "$f" pd-vectorise 1000 $mode
    done
    mesure_arrondi "$f" pd-vectorise 10000 proche
done

echo "############ 6. bonus : contrainte de quartiers ############"
for f in data/quartiers_18.txt data/quartiers_50.txt; do
    for a in glouton pd; do
        echo "  $a $(basename "$f") --quartiers"
        $B --quartiers --algo=$a --format=csv --memoire-max=$MEM "$f" \
           >> "$R/mesures_python.csv" 2>>"$J"
    done
done

echo "############ 7. instance degeneree (tous les rapports egaux) ############"
if [ -f data/pire_cas_60.txt ]; then
    mesure glouton data/pire_cas_60.txt
    mesure pd-vectorise data/pire_cas_60.txt
    echo "  backtracking rapide pire_cas_60"
    $B --algo=backtracking --elagage=rapide --format=csv \
       data/pire_cas_60.txt >> "$R/mesures_python.csv" 2>>"$J"
    echo "backtracking strict sur pire_cas_60 : ecarte en Python (30 M noeuds)" >> "$J"
fi

echo
echo "############ 8. table de comparaison C / Python ############"
$PY scripts/comparer_mesures.py

echo
echo "Resultats ecrits dans $R/ :"
ls -1 "$R" | sed 's/^/    /'
