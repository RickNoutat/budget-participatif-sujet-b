#!/bin/sh
# ============================================================================
#  Genere tous les jeux de donnees du sujet dans data/donnees/donnees/.
#  Les graines sont fixees : les fichiers sont reproductibles a l'identique.
# ============================================================================
set -e
cd "$(dirname "$0")/.."
G=data/generateur
mkdir -p data/donnees

echo "--- les trois communes du sujet"
$G --n=50   --enveloppe=500000   --graine=101 --sortie=data/donnees/petite_commune.txt
$G --n=500  --enveloppe=2000000  --graine=102 --sortie=data/donnees/ville_moyenne.txt
$G --n=5000 --enveloppe=20000000 --graine=103 --sortie=data/donnees/metropole.txt

echo "--- series pour la recherche exhaustive (enveloppe = moitie du total)"
for k in 10 15 20 22 24 25 26 28 30; do
    $G --n=$k --enveloppe=moitie --graine=$((300 + k)) \
       --sortie=data/donnees/exhaustif_$k.txt
done

echo "--- serie a nombre de projets variable (enveloppe fixe 500 000)"
for k in 50 100 200 400 800 1600 3200; do
    $G --n=$k --enveloppe=500000 --graine=$((400 + k)) \
       --sortie=data/donnees/n_$k.txt
done

echo "--- serie a enveloppe variable (200 projets)"
for m in 125000 250000 500000 1000000 2000000 4000000; do
    $G --n=200 --enveloppe=$m --graine=500 --sortie=data/donnees/env_$m.txt
done

echo "--- cas particuliers"
$G --n=25 --enveloppe=totale --graine=601 --sortie=data/donnees/tout_rentre_25.txt
$G --n=50 --quartiers=6 --enveloppe=1500000 --graine=701 \
   --sortie=data/donnees/quartiers_50.txt
$G --n=18 --quartiers=4 --enveloppe=moitie --graine=702 \
   --sortie=data/donnees/quartiers_18.txt

echo "--- instance personnelle du groupe (exemple deroule de la fiche)"
# Six projets : assez pour que la coupe en deux moities de l'algorithme
# complementaire ait un sens, assez peu pour tenir dans un tableau a la main.
# Sur cette instance le glouton se trompe (93 votes au lieu de 97), ce qui la
# rend utile comme exemple.
$G --n=6 --enveloppe=moitie --graine=2026 \
   --cout-min=10 --cout-max=60 --votes-min=5 --votes-max=40 \
   --sortie=data/donnees/instance_personnelle.txt

echo "--- instance degeneree : votes proportionnels aux couts"
# tous les rapports votes/cout sont egaux : la borne du backtracking ne
# distingue plus rien, et une foule de combinaisons donnent le meme total.
for k in 50 60; do
    $G --n=$k --enveloppe=moitie --graine=4242 --sortie=data/donnees/_tmp.txt
    awk 'NR==1 {print; next} {printf "%d %d %d\n", $1, $2, int($2 / 100)}' \
        data/donnees/_tmp.txt > data/donnees/pire_cas_$k.txt
done
rm -f data/donnees/_tmp.txt

echo "--- fichiers crees :"
ls -1 data/donnees | sed 's/^/    /'
