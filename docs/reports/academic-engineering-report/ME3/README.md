# EV-LAB TRACTION · Édition ME3

[Rapport de 87 pages](EV_LAB_TRACTION_Rapport_Engineering_FR.pdf) · [Word modifiable](EV_LAB_TRACTION_Rapport_Engineering_FR.docx) · [Markdown](EV_LAB_TRACTION_Rapport_Engineering_FR.md) · [Correspondance avec le cours](Verification_ME3.xlsx)

La [première édition de 70 pages](../EV_LAB_TRACTION_Rapport_Engineering_FR.pdf) reste disponible. Les numéros indiqués ici correspondent aux folios imprimés. Le fichier [figures.csv](appendices/figures.csv) indique l’origine des 50 illustrations. Les documents pédagogiques du cours de K. Boughrara ne sont pas redistribués. L'étude des exercices repose sur les séries individuelles de TD, notamment la série 5.

## Travaux pratiques

| Séance | Manipulation | Contrôle |
|---|---|---|
| TD5, exercice 1, p. 7–8 et 14 | Dans Identification, choisir ME3 ou Ctrl+Maj+D. Déplacer le point sur le cercle. Sélectionner Génératrice dans le menu des points. | À 1 649,15 tr/min, le réseau reçoit 6,9 kW. Les deux sens de champ sont tracés dans Quatre quadrants. |
| TD5, exercice 2, p. 9 | Ouvrir UTE et chercher le faible glissement à 3 500 W. | g = 0,05242. La différence de 28,3 W avec le bilan idéal provient de la lecture graphique approchée. |
| TD5, exercices 5 et 6, p. 10–13 et 75 | Choisir le cas et ouvrir Influences, calculer le rhéostat puis comparer au court-circuit. Dans Démarrage, ajuster charge et seuils. | Les paliers exigent un rotor bobiné. L’étoile-triangle est réservé au couplage triangle admissible à la tension composée du réseau. Une plaque 220/380 V exclut ce départ sur 380 V. |
| TP3, p. 15–19 | Éditer Banc et Charge puis identifier et comparer. Relever les résidus et exporter les séries. | Les relevés initiaux sont synthétiques. Les calculs de puissance des wattmètres se reportent manuellement. |
| Cage et commande, p. 46–51 | Ctrl+Maj+M, activer Cage harmonique, ouvrir Transfert des paramètres FEMM et essayer l’étalon. Confirmer la comparaison pour chacun des trois scénarios. | Chaque calcul compare A, B avec la commande de A et B réaccordé. Le moteur commun reste intact. Restaurer le moteur A efface la comparaison locale. |

Le menu des points, les champs numériques et les flèches permettent de régler le glissement sans souris. F11 agrandit la fenêtre. La barre de tracé permet le zoom et l’export SVG. Pour le démarrage, deux lignes à la même date représentent une commutation idéale. Le modèle mécanique n’évalue pas une pointe électromagnétique de commutation.

## Données et garde-fous

Les études locales conservent la provenance dans leur propre fichier JSON. La réouverture exige le même moteur de départ et la même configuration physique. Il faut relancer le calcul pour retrouver les courbes. Les anciens balayages sans convention explicite restent consultables dans le Studio et doivent être régénérés pour le transfert. Le contrôle de métadonnées ne certifie ni l’origine d’un fichier tiers ni l’identité physique d’une machine. La géométrie de la coupe n’est pas déductible des paramètres du moteur A.

Le fichier [comparaison.json](comparaison.json) décrit un étalon analytique et neuf essais de commande. Les fichiers NPZ de charge, freinage et vitesse donnent les colonnes temporelles du rapport. L’amplitude de référence pour le protocole en ligne de commande est de 6 A crête. Le Studio règle sa propre excitation depuis le moteur. Pour reproduire un chargement JSON, aligner l’excitation et la coupe sur les métadonnées du fichier. Les captures GUI illustrent le même principe sur le réglage du Studio.

Les statuts du [classeur](Verification_ME3.xlsx) se rapportent aux thèmes du cours sur la machine asynchrone. Les expériences synchrones TP1, TP2 et TP4 restent hors du périmètre de cette extension. Les balayages ne déterminent pas indépendamment les deux fuites. Le matériel Windows, un GPU Intel, FEMM natif et un moteur physique restent à qualifier.

## Reproduction sous Linux

Depuis la racine du dépôt, avec Python 3.12 et les dépendances du projet installées, dans une copie de travail dédiée. Les scripts régénèrent les fichiers de l’édition à leur emplacement.

~~~bash
export PYTHONPATH="$PWD/src" QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
D="$PWD/docs/reports/academic-engineering-report/ME3"
python "$D/commande.py"
python "$D/appendices/captures.py"
python "$D/appendices/figures_me3.py"
python -m pytest -q -ra --disable-warnings --junitxml=/tmp/me3.xml tests/test_{me3,gui_me3,transfer,circuit,characteristics,gui_characteristics,identification,gui_identification,loaders,cage,femm_model,gui_fem,foc,gui_foc,studio,cours_pages,cours_valeurs,inverter}.py
~~~

La [campagne ciblée](appendices/regression.xml) de 18 fichiers sur 58c5b45 a donné 383 réussites, 6 omissions FEMM et aucun échec. Elle inclut les dix tests des trois nouveaux fichiers. La suite historique de l’ensemble du dépôt n’a pas été relancée. Pour ouvrir l’application normalement, supprimer les variables QT_QPA_PLATFORM et MPLBACKEND puis lancer python -m evlab.

## Maillage sous Windows

Avec EV-LAB installé, FEMM 4.2 enregistré comme serveur d’automatisation et pyfemm disponible dans l’environnement Python, fermer toute session FEMM de travail. Depuis la racine, utiliser un dossier de sortie inexistant sur lequel on dispose des droits d’écriture.

~~~powershell
$env:PYTHONPATH = "$PWD\src"
python -c "import femm"
python tools/me3_mesh.py .\qualification_ME3
~~~

Inspecter les sous-répertoires 2, 4 et 8. Pour chaque niveau, contrôler les modèles et les échantillons de sweep.json, gap.csv et fit.json avant de lire convergence.csv et convergence.svg. Si le pic n’est pas encadré ou le système mal conditionné, conserver les résultats partiels, modifier la bande de manière identique aux trois niveaux et utiliser une nouvelle destination. Aucune convergence native n’est revendiquée.

## Réédition

Les fichiers texte de cette édition prolongent [la chaîne de composition d’origine](../appendices/README.md). Utiliser les mêmes outils et polices, ainsi que XlsxWriter pour le classeur. Partir du répertoire ME3. Les numéros de ligne de la matrice historique restent ceux du socle 8cd76d0. Les lignes ME3 et l’inventaire complémentaire se rapportent à 58c5b45.

~~~bash
N=EV_LAB_TRACTION_Rapport_Engineering_FR
python appendices/composer.py
for passage in 1 2; do
  xelatex -no-pdf -halt-on-error -interaction=nonstopmode -output-directory=/tmp /tmp/document.tex
done
xdvipdfmx -q -o "$N.pdf" /tmp/document.xdv
python appendices/word.py
python appendices/matrice.py
python appendices/cours.py
python appendices/verifier.py
~~~

Le contrôle vérifie le rendu, les folios, les renvois, les objets Word et les références de la matrice. Les [sources des exercices et les limites](cours_ME3.csv) complètent la [matrice applicative](technical_traceability_matrix.csv).
