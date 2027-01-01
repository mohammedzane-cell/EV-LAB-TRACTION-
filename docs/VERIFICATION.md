# EV-LAB TRACTION · Vérification et limites

[Premiers essais](DEMARRAGE.md) · [Vues avant et après](images/unified/) · [Rapport et annexes](reports/academic-engineering-report/FINAL/)

Essais sous Windows 10 x64, version 19045, Python 3.12.9, PySide6 et Qt 6.12.0, Intel UHD Graphics 620, pilote 31.0.101.2121. Le dossier portable utilise PyInstaller 6.22.3. La qualification porte sur cette configuration.

## Couverture fonctionnelle

Le [registre](../src/evlab/gui/routes.py) décrit 47 destinations, accueil inclus. Les neuf espaces historiques conservent leurs indices, les raccourcis et les liens vers le cours. L’inventaire de `tools/gui_inventory.py` retrouve 238 éléments avant et après, et 14 commandes de menu contre 12. Ce relevé des onglets est complété par les parcours des studios créés à la demande.

| Domaine | Vérification réalisée |
| --- | --- |
| Accueil et navigation | Recherche sans accents, retour et avance, conservation d’un point et d’une référence, mode Essentiel et Expert, visibilité des icônes après réduction. |
| Machine et ME3 | Schéma par phase, saisie invalide, application explicite, cercle TD5, construction, UTE, quadrants, cinq départs, rhéostat et identification sur les tables de démonstration du TP3. |
| MLI et FOC | Sélection de la modulation, échelon de charge, vecteurs à 830 ms, flux, affichage des réglages de bloc et comparaison avec une référence conservée. |
| Bobinage et FEMM | Géométrie sans solveur, relecture de deux cas distribués, sonde sur le cas 7,07 A, maillage sans fichier, sélection d’encoche, coupe et éclaté, transfert sur étalon. |
| Traction et optimisation | Enveloppe, rendement, cycle imposé, batterie, bilan, thermique, dynamique directe à 140 °C, export CSV, trois points de Pareto avec 300 évaluations par point. |
| 3D et cours | Quatre destinations 3D sous Direct3D 11, sélection de cage et groupe motopropulseur. Cours, découverte, expérience de glissement et export du cours. |

Le code de calcul dans `src/evlab/core`, les données et le dossier `numerical_results` sont identiques à la référence. Les tests existants restent inchangés. Les copies locales des studios conservent leur origine. Quand celle-ci change, vérifier le message avant de reprendre les paramètres de session. Les favoris et la dernière destination ne constituent pas une sauvegarde des résultats.

## Contrôles

- Campagne pytest répartie en cinq lots sous Qt hors écran, 874 identifiants distincts. Premier passage de 859 réussites, 5 échecs et 10 omissions. Après reprises ciblées, **864 réussites, 10 omissions et aucun échec résiduel**. Les reprises remplacent le verdict précédent pour le même identifiant. Il ne s’agit pas d’un second passage intégral.
- Trois corrections concernent les composants 3D masqués, l’écriture des préférences lors de la navigation et la copie des données. Deux seuils de durée ont été dépassés en charge, puis respectés dans un passage isolé, sans changer les seuils. Une reprise des contrôles de l’interface a réussi 28 tests. Six omissions requièrent FEMM ou pyFEMM, trois les fichiers WLTC officiels et une `xvfb-run`.
- Captures effectuées par Qt en thèmes clair et sombre. Contrôles des neuf espaces à 1 100 × 650, 1 280 × 720, 1 366 × 768 et 1 920 × 1 080. Redimensionnement ME3 également à 1 536 × 864 et 2 560 × 1 440. Parcours de 43 destinations hors laboratoire 3D à 125 % simulés. Rendu natif Windows à 150 % des scènes 3D et de la coupe FEMM. Le contrôle visuel a conduit à corriger le dessin du schéma, les icônes compactes et le contraste sombre.
- Sur une exécution de contrôle à 125 %, 2,70 s entre la construction de la fenêtre et la disponibilité de l’enveloppe, hors imports. Dix passages géométrie → entrefer → accueil en 10,20 s avec réutilisation de l’archive et sans création d’inspecteur 3D. Ces mesures ponctuelles comprennent le traitement des événements Qt.
- Publication ENP de 65 pages. 21 captures remplacées, 56 équations TeX identiques, 64 signets, 40 figures et neuf essais de référence contrôlés. Toutes les pages du PDF et du rendu Word ont été inspectées. La pagination Word dépend des polices locales. Le PDF fait foi.

## Accès au clavier et lisibilité

Le contrôle des 24 paires de texte déclarées dans chaque palette donne un contraste minimal de 4,87 pour 1 en clair et 5,89 pour 1 en sombre. La liste de recherche reprend maintenant la couleur de fond du thème et distingue la sélection par un trait vertical. Les [captures de la recherche](images/unified/#recherche-au-clavier) montrent les deux rendus.

Qt fournit un nom accessible pour les 54 commandes vérifiées, dont les 46 destinations latérales. Les 14 termes testés avec Ctrl+K ont produit des résultats, y compris « rheostat », « commande vectorielle », « ψ » et « η ». Les flèches de sélection, F11 et Échap ont été contrôlés sur la fenêtre active. Cinq tests ciblés ont réussi après la dernière correction de contraste. Ces vérifications ne valent pas certification WCAG.

## Distribution Windows

Depuis la racine, `packaging\build_windows.bat` installe les dépendances, compile le dossier, exécute l’autotest puis crée `dist\EV-LAB-Windows-x64.zip`. Cette livraison a été construite sous Python 3.12.9 dans un environnement préparé avec les versions du dépôt, en exécutant séparément les étapes de compilation et de contrôle. La version portable n’inclut pas pyFEMM. Elle s’appuie sur les deux archives de champ fournies.

Le ZIP livré contient 4 191 fichiers (264 914 043 octets compressés). Son contrôle CRC, la comparaison avec la liste des fichiers distribués, le manifeste de 46 ressources, les polices, la feuille de style et la scène QML ont réussi. Le code des modules EV-LAB comparés dans l’exécutable concorde avec les sources. L’archive exclut les caches de compilation du cours. Seule la feuille de style externe a changé depuis le premier ZIP testé. Son contenu et celui de l’exécutable sont identiques aux fichiers de la copie indépendante utilisée pour le dernier autotest.

L’autotest Windows a réussi **15 contrôles sur 15** avec le module graphique natif, puis de nouveau après extraction dans un autre dossier contenant des espaces et un accent, hors du dépôt. Le chemin de données de cette seconde exécution pointait vers la copie livrée. Il vérifie notamment le démarrage, le cercle, la coupe sans solveur, l’entrefer enregistré, la simulation, l’optimisation à deux processus, les exports PDF et Excel et 201 exemples du cours. La 3D a été rendue séparément depuis les sources. L’autotest de l’exécutable vérifie la présence de la scène.

Empreinte SHA-256 de l’archive livrée

```text
51d07e9e8386af1a949854ddf5ccd7772004ac9e9aecdce61374bf8e8a93b3bd
```

## Reproduire un incident à l’ouverture de FEMM

1. Fermer EV-LAB puis démarrer avec `Lancer_EVLab.cmd`. Depuis l’accueil, ouvrir **Géométrie FEMM** avec **Ctrl+K**. La coupe seule doit apparaître sans lancer le solveur ni initialiser la 3D.
2. Ouvrir **Calcul et cartographie**, charger l’archive à 7,07 A, puis sélectionner **Entrefer FEM**. Déplacer la sonde, revenir à la géométrie et répéter. Activer **Labo 3D** séparément pour isoler le contexte graphique.
3. En cas d’arrêt, noter la dernière action, l’heure, la version de Windows et le pilote. Relancer avec `Diagnostic_FEMM.cmd`. Ce mode ouvre la coupe, désactive l’inspecteur 3D du studio et consigne les messages Qt. Comparer les journaux `%LOCALAPPDATA%\EV-LAB\logs\evlab-*.log` avant tout partage.
4. Le mode diagnostic, le retour au cercle, la propagation d’une erreur volontaire depuis le processus enfant et le fonctionnement sans solveur ont été testés. L’arrêt initial signalé à l’ouverture de FEMM n’a pas été reproduit. Sa cause demeure inconnue. La résolution native en présence de FEMM 4.2 et pyFEMM reste à qualifier depuis les sources.

Le contrôle couvre des parcours représentatifs. Les combinaisons de moniteurs, Windows 11, les lecteurs d’écran, chaque dialogue secondaire et tous les états d’erreur n’ont pas été vérifiés exhaustivement. Certaines vues avancées conservent leurs commandes historiques. Aucun résultat physique nouveau n’est revendiqué.
