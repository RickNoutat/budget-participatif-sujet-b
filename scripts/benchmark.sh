#!/bin/bash
# ============================================================================
#  Mesures completes. Produit les fichiers CSV de resultats/.
#  Duree : environ 3 a 5 minutes.
# ============================================================================
cd "$(dirname "$0")/.."
B=${BUDGET:-./budget}
G=${GENERATEUR:-./generateur}
R=resultats
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$R"

MEM=4096          # plafond memoire de la PD, en Mo

echo "############ 1. les trois communes ############"
$B --entete-csv --format=csv > "$R/mesures.csv"
for f in data/petite_commune.txt data/ville_moyenne.txt data/metropole.txt; do
    for a in glouton pd pd-eco backtracking exhaustif; do
        echo "  $(basename $f) / $a"
        $B --algo=$a --format=csv --memoire-max=$MEM "$f" >> "$R/mesures.csv" 2>>"$R/journal.txt"
    done
    # la PD redevient possible en arrondissant au millier d'euros
    $B --algo=pd-eco --arrondi=1000 --format=csv --memoire-max=$MEM "$f" \
       >> "$R/mesures.csv" 2>>"$R/journal.txt"
done

echo "############ 2. montee en charge de la recherche exhaustive ############"
for k in 10 15 20 22 24 25 26 28 30; do
    echo "  n=$k"
    $B --algo=exhaustif --max-exhaustif=40 --format=csv \
       "data/exhaustif_$k.txt" >> "$R/mesures.csv" 2>>"$R/journal.txt"
    $B --algo=backtracking --format=csv "data/exhaustif_$k.txt" \
       >> "$R/mesures.csv" 2>>"$R/journal.txt"
    $B --algo=pd-eco --format=csv --memoire-max=$MEM "data/exhaustif_$k.txt" \
       >> "$R/mesures.csv" 2>>"$R/journal.txt"
    $B --algo=glouton --format=csv "data/exhaustif_$k.txt" \
       >> "$R/mesures.csv" 2>>"$R/journal.txt"
done

echo "############ 3. PD : influence du nombre de projets (enveloppe fixe) ############"
for k in 50 100 200 400 800 1600 3200; do
    echo "  n=$k"
    $B --algo=pd     --format=csv --memoire-max=$MEM "data/n_$k.txt" \
       >> "$R/mesures.csv" 2>>"$R/journal.txt"
    $B --algo=pd-eco --format=csv --memoire-max=$MEM "data/n_$k.txt" \
       >> "$R/mesures.csv" 2>>"$R/journal.txt"
done

echo "############ 4. PD : influence de l'enveloppe (200 projets) ############"
for m in 125000 250000 500000 1000000 2000000 4000000; do
    echo "  enveloppe=$m"
    $B --algo=pd     --format=csv --memoire-max=$MEM "data/env_$m.txt" \
       >> "$R/mesures.csv" 2>>"$R/journal.txt"
    $B --algo=pd-eco --format=csv --memoire-max=$MEM "data/env_$m.txt" \
       >> "$R/mesures.csv" 2>>"$R/journal.txt"
done

echo "############ 5. ecart du glouton par rapport a l'optimum ############"
echo "ratio_pct,graine,n,votes_glouton,votes_optimum,ecart_pct" > "$R/ecart_glouton.csv"
for ratio in 1 5 25 50; do
    echo "  enveloppe = $ratio % du cout total"
    for i in $(seq 1 30); do
        graine=$((20000 + ratio * 100 + i))
        $G --n=50 --enveloppe=moitie --graine=$graine --sortie="$TMP/a.txt" 2>/dev/null
        total=$(awk 'NR>1 {s+=$2} END {print s}' "$TMP/a.txt")
        env=$((total * ratio / 100))
        awk -v e="$env" 'NR==1 {print $1, e; next} {print}' "$TMP/a.txt" > "$TMP/b.txt"
        vg=$($B --algo=glouton "$TMP/b.txt" | head -1 | cut -d' ' -f2)
        vo=$($B --algo=pd-eco --memoire-max=$MEM "$TMP/b.txt" | head -1 | cut -d' ' -f2)
        awk -v r="$ratio" -v g="$graine" -v vg="$vg" -v vo="$vo" \
            'BEGIN { e = (vo > 0) ? 100.0 * (vo - vg) / vo : 0;
                     printf "%d,%d,50,%s,%s,%.4f\n", r, g, vg, vo, e }' \
            >> "$R/ecart_glouton.csv"
    done
done
echo "  --- a l'echelle de la ville moyenne (500 projets, 1,6 % du total)"
for i in $(seq 1 10); do
    graine=$((30000 + i))
    $G --n=500 --enveloppe=2000000 --graine=$graine --sortie="$TMP/a.txt" 2>/dev/null
    vg=$($B --algo=glouton "$TMP/a.txt" | head -1 | cut -d' ' -f2)
    vo=$($B --algo=backtracking "$TMP/a.txt" | head -1 | cut -d' ' -f2)
    awk -v g="$graine" -v vg="$vg" -v vo="$vo" \
        'BEGIN { e = (vo > 0) ? 100.0 * (vo - vg) / vo : 0;
                 printf "500proj,%d,500,%s,%s,%.4f\n", g, vg, vo, e }' \
        >> "$R/ecart_glouton.csv"
done

echo "############ 6. effet de l'arrondi des couts ############"
echo "fichier,algo,pas,mode,votes,cout,enveloppe,depassement,temps_ms,memoire_ko,statut" \
     > "$R/arrondi.csv"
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
        >> "$R/arrondi.csv"
}
for f in data/petite_commune.txt data/ville_moyenne.txt data/metropole.txt \
         data/n_400.txt data/env_2000000.txt; do
    echo "  $(basename $f)"
    mesure_arrondi "$f" backtracking 1 reference
    mesure_arrondi "$f" pd-eco       1 exact
    for mode in proche inf sup; do
        mesure_arrondi "$f" pd-eco 1000 $mode
    done
    mesure_arrondi "$f" pd-eco 10000 proche
done

echo "############ 7. bonus : contrainte de quartiers ############"
for f in data/quartiers_18.txt data/quartiers_50.txt; do
    for a in glouton pd; do
        $B --quartiers --algo=$a --format=csv --memoire-max=$MEM "$f" \
           >> "$R/mesures.csv" 2>>"$R/journal.txt"
    done
done

echo "############ 8. instance degeneree (tous les rapports egaux) ############"
if [ -f data/pire_cas_60.txt ]; then
    $B --algo=glouton --format=csv data/pire_cas_60.txt \
       >> "$R/mesures.csv" 2>>"$R/journal.txt"
    $B --algo=pd-eco --format=csv --memoire-max=$MEM data/pire_cas_60.txt \
       >> "$R/mesures.csv" 2>>"$R/journal.txt"
    $B --algo=backtracking --elagage=strict --limite-noeuds=30000000 \
       --format=csv data/pire_cas_60.txt >> "$R/mesures.csv" 2>>"$R/journal.txt"
    $B --algo=backtracking --elagage=rapide --format=csv \
       data/pire_cas_60.txt >> "$R/mesures.csv" 2>>"$R/journal.txt"
fi

echo
echo "Resultats ecrits dans $R/ :"
ls -1 "$R" | sed 's/^/    /'
