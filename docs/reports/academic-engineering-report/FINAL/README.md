# EV-LAB TRACTION · Machines électriques III

Le [rapport académique](EV_LAB_TRACTION_Rapport_Academique_ME3.pdf) fait foi pour la pagination. Le [document Word](EV_LAB_TRACTION_Rapport_Academique_ME3.docx) est modifiable et sa pagination dépend des polices locales. Les publications précédentes restent accessibles dans les dossiers parents.

## Reproduction scientifique

Les [sources de l’interface illustrée](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/tree/8efebf02bfc9c473e714222cedd4fcf999e6edcb) permettent de reproduire les 21 captures de l’application. Depuis la racine du dépôt, utilisez `python tools/unified_capture.py captures`, puis la même commande avec `--chain` et enfin `--3d` sur Windows avec une carte compatible. Les fichiers scientifiques originaux et toutes les annexes sont disponibles directement dans ce répertoire.

La source de l’étude numérique initiale est [fixée ici](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/tree/512ade7f460ff6ad0ae7762249b5f1805b5e1499). Installer les dépendances du projet sous Python 3.12, puis ajouter le dossier src du dépôt au PYTHONPATH. Depuis une copie de FINAL, lancer les commandes suivantes.

~~~sh
python numerical_results/commande.py
python qualification/verify.py
~~~

Le premier calcul réécrit les résultats sur étalon analytique. Les traces NPZ donnent les temps puis trois séries A, B et C. A est le moteur TD5, B le moteur perturbé commandé avec les réglages A, C ce même moteur réaccordé. Les scénarios load, speed et brake partagent 600 V et une intégration à 50 µs. Le temps de montée inclut la rampe de référence. Le dépassement et le temps de montée portent sur la première consigne. La stabilisation requiert 20 ms dans la bande de 2 %. La saturation additionne les périodes de limitation de tension. Le retour au bus intègre seulement les puissances négatives. La référence à 20 °C, la fuite globale placée à l'entrée et les hypothèses du modèle linéaire limitent l'interprétation physique.

Les CSV de démarrage et de TP3 et les JSON de la chaîne de traction complètent les calculs. Les documents nommés edition_87p et inventaire_ME3 dans qualification conservent les correspondances de l'édition antérieure. Les folios actuels des illustrations sont dans appendices/figures.csv. Les figures et les résultats magnétostatiques conservés viennent de la précédente étude. Les cas à rotor lisse ne permettent pas d'identifier la résistance de cage.

## Composition

Depuis FINAL, compiler deux fois EV_LAB_TRACTION_Rapport_Academique_ME3.tex avec XeLaTeX. Les polices Inter, leur licence et les figures sont incluses. Pour rééditer les sources communes, modifier appendices/texte.txt et liminaires.txt, puis lancer appendices/composer.py suivi de appendices/word.py avec Python, Pandoc et python-docx. Cela remplace les versions TeX, Markdown et Word. Le contrôle utilise PyMuPDF et python-docx. Le logo ENP est repris du rapport TP01 fourni pour cet usage académique.

## Vérification de cette édition

Le contrôle du PDF porte sur les 65 pages A4, les folios, les 64 signets et les renvois. Le document Word comporte 56 équations éditables, 42 images et 20 tableaux dont les deux nomenclatures. Les résultats des contrôles de l’application sont consignés [dans la note de vérification](../../../VERIFICATION.md).

## Qualification scientifique initiale

80 tests réussis, 6 omis pour FEMM indisponible, aucun échec. La sélection porte sur final_mesh, transfer, gui_me3, cage, femm_model, foc, gui_fem, studio et me3. Voir qualification/pub.xml. Le rendu des cartes a aussi été contrôlé sur une triangulation synthétique. Aucune nouvelle solution FEMM native, validation sur banc ou qualification Windows n'est revendiquée. Voir [le protocole](windows_femm/README.md).
