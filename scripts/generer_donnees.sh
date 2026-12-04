#!/bin/sh
# ============================================================================
#  Genere tous les jeux de donnees du sujet dans data/.
#  Les graines sont fixees : les fichiers sont reproductibles a l'identique.
# ============================================================================
set -e
cd "$(dirname "$0")/.."
G=./generateur
mkdir -p data

echo "--- les trois communes du sujet"
$G --n=50   --enveloppe=500000   --graine=101 --sortie=data/petite_commune.txt
$G --n=500  --enveloppe=2000000  --graine=102 --sortie=data/ville_moyenne.txt
$G --n=5000 --enveloppe=20000000 --graine=103 --sortie=data/metropole.txt

echo "--- series pour la recherche exhaustive (enveloppe = moitie du total)"
for k in 10 15 20 22 24 25 26 28 30; do
    $G --n=$k --enveloppe=moitie --graine=$((300 + k)) \
       --sortie=data/exhaustif_$k.txt
done

echo "--- serie a nombre de projets variable (enveloppe fixe 500 000)"
for k in 50 100 200 400 800 1600 3200; do
    $G --n=$k --enveloppe=500000 --graine=$((400 + k)) \
       --sortie=data/n_$k.txt
done

echo "--- serie a enveloppe variable (200 projets)"
for m in 125000 250000 500000 1000000 2000000 4000000; do
    $G --n=200 --enveloppe=$m --graine=500 --sortie=data/env_$m.txt
done

echo "--- cas particuliers"
$G --n=25 --enveloppe=totale --graine=601 --sortie=data/tout_rentre_25.txt
$G --n=50 --quartiers=6 --enveloppe=1500000 --graine=701 \
   --sortie=data/quartiers_50.txt
$G --n=18 --quartiers=4 --enveloppe=moitie --graine=702 \
   --sortie=data/quartiers_18.txt

echo "--- instance degeneree : votes proportionnels aux couts"
# tous les rapports votes/cout sont egaux : la borne du backtracking ne
# distingue plus rien, et une foule de combinaisons donnent le meme total.
$G --n=60 --enveloppe=moitie --graine=4242 --sortie=data/_tmp.txt
awk 'NR==1 {print; next} {printf "%d %d %d\n", $1, $2, int($2 / 100)}' \
    data/_tmp.txt > data/pire_cas_60.txt
rm -f data/_tmp.txt

echo "--- fichiers crees :"
ls -1 data | sed 's/^/    /'
