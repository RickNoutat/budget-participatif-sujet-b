#!/bin/bash
# ============================================================================
#  Verification croisee des DEUX implementations : C et Python.
#
#  Le sujet demande deux langages. La seule facon de savoir qu'ils
#  implementent bien le meme algorithme est de comparer leurs sorties sur
#  les memes entrees, octet pour octet, y compris la ligne OPERATIONS, les
#  messages d'erreur et le code de retour.
#
#  Les instances aleatoires utilisent volontairement de PETITS couts
#  (1 a 100) : les tableaux de la programmation dynamique restent minuscules,
#  donc la batterie tourne en une minute au lieu d'une heure, et surtout les
#  ex aequo deviennent frequents. Ce sont justement les ex aequo qui mettent
#  la regle de departage a l'epreuve : c'est la que deux implementations
#  divergent si elles ne la respectent pas a la lettre.
#
#  Usage : scripts/comparer.sh [nombre_d_instances]
#          PYTHON=/chemin/python3 scripts/comparer.sh
# ============================================================================
cd "$(dirname "$0")/.."
B=./budget
G=./generateur
PY=${PYTHON:-python3}
PB="$PY python/budget.py"
PG="$PY python/generateur.py"
N=${1:-100}
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# petites valeurs : tableaux de PD minuscules et beaucoup d'ex aequo
PETIT="--cout-min=1 --cout-max=60 --votes-min=1 --votes-max=40"

ok=0; ko=0; total=0
verifier() {   # verifier <nom> <attendu_C> <obtenu_Python>
    total=$((total + 1))
    if [ "$2" = "$3" ]; then
        ok=$((ok + 1))
    else
        ko=$((ko + 1))
        echo "ECHEC : $1"
        echo "   C      : $2"
        echo "   Python : $3"
    fi
}

echo "C      : $($B --aide | head -1)"
echo "Python : $($PY --version 2>&1)"
echo

echo "=== 1. Les deux generateurs produisent des fichiers identiques ==="
for args in "--n=50 --enveloppe=500000 --graine=101" \
            "--n=500 --enveloppe=2000000 --graine=102" \
            "--n=5000 --enveloppe=20000000 --graine=103" \
            "--n=20 --enveloppe=moitie --graine=7" \
            "--n=25 --enveloppe=totale --graine=601" \
            "--n=50 --quartiers=6 --enveloppe=1500000 --graine=701" \
            "--n=18 --quartiers=4 --enveloppe=moitie --graine=702" \
            "--n=200 --enveloppe=125000 --graine=500"; do
    $G  $args --sortie="$TMP/c.txt" 2>/dev/null
    $PG $args --sortie="$TMP/p.txt" 2>/dev/null
    total=$((total + 1))
    if cmp -s "$TMP/c.txt" "$TMP/p.txt"; then
        ok=$((ok + 1))
    else
        ko=$((ko + 1)); echo "ECHEC : generateur $args"
    fi
done

echo "=== 2. Exemples du sujet : sortie identique pour les 5 algorithmes ==="
for f in tests/exemple_sujet.txt tests/fiche_b1.txt; do
    c=$($B  --algo=tous "$f" 2>&1 | tr '\n' '/')
    p=$($PB --algo=tous "$f" 2>&1 | tr '\n' '/')
    verifier "$(basename "$f") / tous" "$c" "$p"
done

echo "=== 3. Cas limites : meme sortie, meme message, meme code de retour ==="
for f in tests/cas_limites/*.txt; do
    c=$($B  --algo=pd "$f" 2>&1; echo "code=$?")
    p=$($PB --algo=pd "$f" 2>&1; echo "code=$?")
    verifier "$(basename "$f")" "$(echo "$c" | tr '\n' '/')" \
                                "$(echo "$p" | tr '\n' '/')"
done

echo "=== 4. $N instances aleatoires x 5 algorithmes, sortie complete ==="
desaccords=0
for i in $(seq 1 "$N"); do
    n=$(( (i % 13) + 2 ))
    graine=$((9000 + i))
    $G --n=$n --enveloppe=moitie --graine=$graine $PETIT \
       --sortie="$TMP/r.txt" 2>/dev/null
    for a in glouton exhaustif pd pd-eco backtracking; do
        c=$($B  --algo=$a "$TMP/r.txt" 2>&1; echo "code=$?")
        p=$($PB --algo=$a "$TMP/r.txt" 2>&1; echo "code=$?")
        total=$((total + 1))
        if [ "$c" != "$p" ]; then
            desaccords=$((desaccords + 1))
            echo "   desaccord graine $graine (n=$n) / $a"
            echo "     C      : $(echo "$c" | tr '\n' '/')"
            echo "     Python : $(echo "$p" | tr '\n' '/')"
        fi
    done
done
verifier "$N instances x 5 algorithmes : C = Python" 0 $desaccords

echo "=== 5. Avec arrondi (les trois modes) ==="
arr_ko=0
for i in $(seq 1 25); do
    graine=$((8100 + i))
    $G --n=12 --enveloppe=moitie --graine=$graine --sortie="$TMP/r.txt" 2>/dev/null
    for mode in proche inf sup; do
        for a in glouton exhaustif pd pd-eco backtracking; do
            c=$($B  --algo=$a --arrondi=1000 --arrondi-mode=$mode "$TMP/r.txt" 2>&1)
            p=$($PB --algo=$a --arrondi=1000 --arrondi-mode=$mode "$TMP/r.txt" 2>&1)
            total=$((total + 1))
            [ "$c" = "$p" ] || { arr_ko=$((arr_ko + 1));
                echo "   arrondi $mode / $a / graine $graine"
                echo "     C      : $(echo "$c" | tr '\n' '/')"
                echo "     Python : $(echo "$p" | tr '\n' '/')"; }
        done
    done
done
verifier "arrondi : C = Python" 0 $arr_ko

echo "=== 6. Bonus quartiers : glouton, exhaustif et pd ==="
q_ko=0
for i in $(seq 1 40); do
    graine=$((5000 + i))
    $G --n=$(( (i % 10) + 6 )) --quartiers=3 --enveloppe=moitie \
       --graine=$graine $PETIT --sortie="$TMP/q.txt" 2>/dev/null
    for a in glouton exhaustif pd; do
        c=$($B  --quartiers --algo=$a "$TMP/q.txt" 2>&1; echo "code=$?")
        p=$($PB --quartiers --algo=$a "$TMP/q.txt" 2>&1; echo "code=$?")
        total=$((total + 1))
        [ "$c" = "$p" ] || { q_ko=$((q_ko + 1));
            echo "   quartiers / $a / graine $graine"
            echo "     C      : $(echo "$c" | tr '\n' '/')"
            echo "     Python : $(echo "$p" | tr '\n' '/')"; }
    done
done
verifier "quartiers : C = Python" 0 $q_ko

echo "=== 7. Elagage rapide du backtracking ==="
r_ko=0
for i in $(seq 1 40); do
    graine=$((7000 + i))
    $G --n=$(( (i % 16) + 4 )) --enveloppe=moitie --graine=$graine $PETIT \
       --sortie="$TMP/r.txt" 2>/dev/null
    c=$($B  --algo=backtracking --elagage=rapide "$TMP/r.txt" 2>&1)
    p=$($PB --algo=backtracking --elagage=rapide "$TMP/r.txt" 2>&1)
    total=$((total + 1))
    [ "$c" = "$p" ] || { r_ko=$((r_ko + 1)); echo "   elagage rapide / graine $graine"; }
done
verifier "elagage rapide : C = Python" 0 $r_ko

echo "=== 8. Variante Python pd-vectorise = pd-eco ==="
v_ko=0
for i in $(seq 1 60); do
    graine=$((6100 + i))
    $G --n=$(( (i % 12) + 3 )) --enveloppe=moitie --graine=$graine $PETIT \
       --sortie="$TMP/r.txt" 2>/dev/null
    a=$($PB --algo=pd-eco       "$TMP/r.txt" 2>&1)
    b=$($PB --algo=pd-vectorise "$TMP/r.txt" 2>&1)
    total=$((total + 1))
    [ "$a" = "$b" ] || { v_ko=$((v_ko + 1)); echo "   pd-vectorise / graine $graine"
        echo "     pd-eco       : $(echo "$a" | tr '\n' '/')"
        echo "     pd-vectorise : $(echo "$b" | tr '\n' '/')"; }
done
verifier "pd-vectorise = pd-eco" 0 $v_ko

echo "=== 9. Jeux de donnees reels du sujet ==="
# glouton : instantane dans les deux langages, y compris sur la metropole
for f in data/petite_commune.txt data/ville_moyenne.txt data/metropole.txt \
         data/quartiers_50.txt data/pire_cas_60.txt data/tout_rentre_25.txt; do
    [ -f "$f" ] || continue
    c=$($B  --algo=glouton "$f" 2>&1; echo "code=$?")
    p=$($PB --algo=glouton "$f" 2>&1; echo "code=$?")
    verifier "$(basename "$f") / glouton" "$(echo "$c" | md5)" "$(echo "$p" | md5)"
done
# backtracking : c'est le resultat marquant du sujet (optimum sur 5 000
# projets). Les deux langages doivent rendre la meme liste et le meme
# nombre de noeuds.
for f in data/petite_commune.txt data/ville_moyenne.txt data/metropole.txt; do
    [ -f "$f" ] || continue
    echo "    (backtracking $(basename "$f") : quelques minutes en Python)"
    c=$($B  --algo=backtracking "$f" 2>&1; echo "code=$?")
    p=$($PB --algo=backtracking "$f" 2>&1; echo "code=$?")
    verifier "$(basename "$f") / backtracking" "$(echo "$c" | md5)" \
                                               "$(echo "$p" | md5)"
done
# instance degeneree : meme limite de noeuds des deux cotes, pour que les
# deux implementations s'arretent au meme endroit
if [ -f data/pire_cas_60.txt ]; then
    c=$($B  --algo=backtracking --limite-noeuds=200000 data/pire_cas_60.txt 2>&1; echo "code=$?")
    p=$($PB --algo=backtracking --limite-noeuds=200000 data/pire_cas_60.txt 2>&1; echo "code=$?")
    verifier "pire_cas_60 / backtracking (limite 200 000 noeuds)" \
             "$(echo "$c" | tr '\n' '/')" "$(echo "$p" | tr '\n' '/')"
fi
# PD exacte sur la petite commune : 25 millions de cases, lent en Python
# mais c'est le coeur de l'approfondissement
echo "    (pd-eco petite_commune : environ 20 s en Python)"
c=$($B  --algo=pd-eco --memoire-max=4096 data/petite_commune.txt 2>&1)
p=$($PB --algo=pd-eco --memoire-max=4096 data/petite_commune.txt 2>&1)
verifier "petite_commune / pd-eco" "$(echo "$c" | md5)" "$(echo "$p" | md5)"
# PD arrondie au millier : rapide des deux cotes, sur les trois communes
for f in data/petite_commune.txt data/ville_moyenne.txt data/metropole.txt; do
    [ -f "$f" ] || continue
    for a in pd-eco pd; do
        c=$($B  --algo=$a --arrondi=1000 --memoire-max=4096 "$f" 2>&1; echo "code=$?")
        p=$($PB --algo=$a --arrondi=1000 --memoire-max=4096 "$f" 2>&1; echo "code=$?")
        verifier "$(basename "$f") / $a --arrondi=1000" "$(echo "$c" | md5)" \
                                                        "$(echo "$p" | md5)"
    done
done

echo
echo "================================================"
printf "  %d sorties comparees, %d echecs\n" "$total" "$ko"
echo "================================================"
[ "$ko" -eq 0 ]
