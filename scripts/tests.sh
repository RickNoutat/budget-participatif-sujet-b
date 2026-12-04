#!/bin/bash
# ============================================================================
#  Batterie de tests : conformite au sujet, cas limites, et surtout
#  verification croisee entre les quatre algorithmes exacts.
# ============================================================================
cd "$(dirname "$0")/.."
# BUDGET et GENERATEUR permettent de pointer les memes tests sur
# l'implementation Python :
#   BUDGET="python3 python/budget.py" GENERATEUR="python3 python/generateur.py" \
#   scripts/tests.sh
B=${BUDGET:-./budget}
G=${GENERATEUR:-./generateur}
# EXTRA_GEN s'ajoute aux appels du generateur dans les sections aleatoires.
# L'implementation Python s'en sert pour reduire les couts, donc la taille des
# tableaux de la programmation dynamique : la meme batterie passe de plusieurs
# heures a quelques minutes, et les ex aequo deviennent plus frequents, ce qui
# eprouve davantage la regle de departage.
EXTRA_GEN=${EXTRA_GEN:-}
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

ok=0; ko=0
verifier() {   # verifier <nom> <attendu> <obtenu>
    if [ "$2" = "$3" ]; then
        ok=$((ok + 1))
    else
        ko=$((ko + 1))
        echo "ECHEC : $1"
        echo "   attendu : $2"
        echo "   obtenu  : $3"
    fi
}

echo "=== 1. Exemple du sujet (VOTES 80 / COUT 100 / PROJETS 1 4) ==="
printf '5 100\n1 40 30\n2 50 45\n3 30 20\n4 60 50\n5 20 10\n' > "$TMP/ex.txt"
for a in exhaustif pd pd-eco backtracking; do
    r=$($B --algo=$a "$TMP/ex.txt" | head -3 | tr '\n' '/')
    verifier "exemple sujet / $a" "VOTES 80/COUT 100/PROJETS 1 4/" "$r"
done
r=$($B --algo=glouton "$TMP/ex.txt" | head -3 | tr '\n' '/')
verifier "exemple sujet / glouton (sous-optimal attendu)" \
         "VOTES 75/COUT 90/PROJETS 1 2/" "$r"

echo "=== 2. Exemple de la fiche B1 (70 votes, cout 50) ==="
printf '3 50\n1 20 40\n2 30 30\n3 10 10\n' > "$TMP/b1.txt"
for a in glouton exhaustif pd pd-eco backtracking; do
    r=$($B --algo=$a "$TMP/b1.txt" | head -3 | tr '\n' '/')
    verifier "fiche B1 / $a" "VOTES 70/COUT 50/PROJETS 1 2/" "$r"
done

echo "=== 3. Cas limites : codes de retour ==="
attendu_code() {   # attendu_code <fichier> <code> <options...>
    f=$1; c=$2; shift 2
    $B "$@" "tests/cas_limites/$f" > /dev/null 2>&1
    verifier "code de retour $f" "$c" "$?"
}
attendu_code 01_aucun_projet.txt       0 --algo=pd
attendu_code 02_enveloppe_zero.txt     0 --algo=pd
attendu_code 03_tout_rentre.txt        0 --algo=pd
attendu_code 04_projet_trop_cher.txt   0 --algo=pd
attendu_code 05_votes_ex_aequo.txt     0 --algo=pd
attendu_code 06_cout_negatif.txt       2 --algo=pd
attendu_code 07_votes_negatifs.txt     2 --algo=pd
attendu_code 08_lignes_manquantes.txt  2 --algo=pd
attendu_code 09_lignes_en_trop.txt     2 --algo=pd
attendu_code 10_jeton_non_entier.txt   2 --algo=pd
attendu_code 11_identifiant_double.txt 2 --algo=pd
attendu_code 12_colonnes_incoherentes.txt 2 --algo=pd
attendu_code 15_grands_nombres.txt     3 --algo=pd
attendu_code 16_cout_nul.txt           0 --algo=pd
attendu_code 17_borne_64_bits.txt      2 --algo=pd

echo "=== 4. Cas limites : contenu ==="
r=$($B --algo=exhaustif tests/cas_limites/01_aucun_projet.txt | tr '\n' '/')
verifier "aucun projet" "VOTES 0/COUT 0/PROJETS/OPERATIONS 1/" "$r"
r=$($B --algo=pd tests/cas_limites/02_enveloppe_zero.txt | head -3 | tr '\n' '/')
verifier "enveloppe nulle" "VOTES 0/COUT 0/PROJETS/" "$r"
r=$($B --algo=pd tests/cas_limites/03_tout_rentre.txt | head -3 | tr '\n' '/')
verifier "tout rentre" "VOTES 65/COUT 650/PROJETS 1 2 3 4/" "$r"
r=$($B --algo=pd tests/cas_limites/05_votes_ex_aequo.txt | head -3 | tr '\n' '/')
verifier "regle de departage" "VOTES 60/COUT 100/PROJETS 1 2/" "$r"
r=$($B --algo=pd tests/cas_limites/16_cout_nul.txt | head -3 | tr '\n' '/')
verifier "couts nuls" "VOTES 80/COUT 100/PROJETS 1 3 5/" "$r"
r=$($B --algo=glouton tests/cas_limites/16_cout_nul.txt | head -3 | tr '\n' '/')
verifier "couts nuls / glouton" "VOTES 65/COUT 60/PROJETS 1 2 3/" "$r"

echo "=== 5. Verification croisee sur 300 instances aleatoires ==="
echo "    (exhaustif = pd = pd-eco = backtracking, sortie complete)"
croise_ko=0
for i in $(seq 1 300); do
    n=$(( (i % 13) + 2 ))
    $G --n=$n --enveloppe=moitie --graine=$((9000 + i)) $EXTRA_GEN \
       --sortie="$TMP/r.txt" 2>/dev/null
    e=$($B --algo=exhaustif    "$TMP/r.txt" | head -3)
    p=$($B --algo=pd           "$TMP/r.txt" | head -3)
    q=$($B --algo=pd-eco       "$TMP/r.txt" | head -3)
    t=$($B --algo=backtracking "$TMP/r.txt" | head -3)
    g=$($B --algo=glouton      "$TMP/r.txt" | head -1)
    if [ "$e" != "$p" ] || [ "$e" != "$q" ] || [ "$e" != "$t" ]; then
        croise_ko=$((croise_ko + 1))
        echo "   desaccord sur la graine $((9000 + i)) (n=$n)"
        echo "     exhaustif    : $(echo "$e" | tr '\n' '/')"
        echo "     pd           : $(echo "$p" | tr '\n' '/')"
        echo "     pd-eco       : $(echo "$q" | tr '\n' '/')"
        echo "     backtracking : $(echo "$t" | tr '\n' '/')"
    fi
    ve=$(echo "$e" | head -1 | cut -d' ' -f2)
    vg=$(echo "$g" | cut -d' ' -f2)
    if [ "$vg" -gt "$ve" ]; then
        croise_ko=$((croise_ko + 1))
        echo "   le glouton depasse l'optimum (graine $((9000 + i))) : $vg > $ve"
    fi
done
verifier "300 instances aleatoires : accord des algorithmes exacts" 0 $croise_ko

echo "=== 6. Elagage rapide : meme total de votes ==="
rapide_ko=0
for i in $(seq 1 100); do
    $G --n=$(( (i % 16) + 4 )) --enveloppe=moitie --graine=$((7000 + i)) \
       $EXTRA_GEN --sortie="$TMP/r.txt" 2>/dev/null
    a=$($B --algo=backtracking --elagage=strict "$TMP/r.txt" | head -1)
    b=$($B --algo=backtracking --elagage=rapide "$TMP/r.txt" | head -1)
    [ "$a" = "$b" ] || { rapide_ko=$((rapide_ko + 1)); echo "   $a vs $b"; }
done
verifier "elagage rapide : VOTES identiques" 0 $rapide_ko

echo "=== 7. Bonus quartiers : pd = exhaustif ==="
q_ko=0
for i in $(seq 1 60); do
    $G --n=$(( (i % 10) + 6 )) --quartiers=3 --enveloppe=moitie \
       --graine=$((5000 + i)) $EXTRA_GEN --sortie="$TMP/q.txt" 2>/dev/null
    a=$($B --quartiers --algo=exhaustif "$TMP/q.txt" 2>&1 | head -2)
    b=$($B --quartiers --algo=pd        "$TMP/q.txt" 2>&1 | head -2)
    [ "$a" = "$b" ] || { q_ko=$((q_ko + 1));
        echo "   graine $((5000 + i)) : $(echo "$a" | tr '\n' '/') vs $(echo "$b" | tr '\n' '/')"; }
done
verifier "quartiers : pd = exhaustif (votes et cout)" 0 $q_ko

echo "=== 8. Auto-verification : aucune alerte sur les jeux de donnees ==="
alertes=0
for f in data/petite_commune.txt data/ville_moyenne.txt; do
    [ -f "$f" ] || continue
    s=$($B --algo=glouton "$f" 2>&1 >/dev/null | grep -c ECHEC)
    alertes=$((alertes + s))
    s=$($B --algo=pd-eco --arrondi=1000 "$f" 2>&1 >/dev/null | grep -c ECHEC)
    alertes=$((alertes + s))
done
verifier "auto-verification silencieuse" 0 $alertes

echo
echo "================================================"
printf "  %d tests reussis, %d echecs\n" "$ok" "$ko"
echo "================================================"
[ "$ko" -eq 0 ]
