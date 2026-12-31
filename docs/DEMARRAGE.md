# EV-LAB TRACTION · Premiers essais sous Windows

## Ouvrir le laboratoire

Décompressez **tout le dossier EVLab** dans un dossier personnel accessible en écriture. Conservez `_internal` et `data` à côté de l’exécutable. Double-cliquez sur **Lancer_EVLab.cmd** ou **EVLab.exe**. La version portable inclut Python et les exemples. FEMM est facultatif.

## Faire une première étude

1. Sur l’accueil, tapez **Ctrl+K**, puis « cercle » et validez **Diagramme du cercle**. Faites varier le glissement du cas TD5. Ouvrez **Construction du cercle** pour retrouver les droites et les points de référence.
2. Dans **Études ME3**, choisissez **Rhéostat rotorique**, activez le rotor bobiné et calculez la résistance optimale. Pour un essai au banc, ouvrez **TP3 virtuel**, vérifiez les unités des deux tables et lancez l’identification. Les valeurs de démonstration sont synthétiques.
3. Dans **Identification**, chargez la démo et identifiez la machine. Consultez **Enveloppe couple–vitesse**, puis **Rendement et pertes**. Dans **Véhicule et cycles**, réglez la masse et la transmission, puis simulez le cycle. Vérifiez le nom du cycle et les points hors enveloppe. Le cycle de démonstration ne constitue pas une mesure WLTC officielle.
4. **Ctrl+P** exporte la session en PDF et **Ctrl+E** en Excel. Les études locales ME3, FOC et FEMM ont leurs propres résultats. Enregistrez les exports utiles avant de quitter.

## Se repérer

- **Essentiel** replie les réglages avancés. **Expert** les déploie. Chaque groupe peut aussi s’ouvrir séparément.
- **Alt+← / Alt+→** parcourent l’historique. L’étoile ajoute une destination aux favoris. **Ctrl+0** revient à l’accueil. La reprise rouvre une destination, sans restaurer les calculs après fermeture.
- **Ctrl+Maj+E** ouvre le schéma équivalent. Sélectionnez un élément pour modifier sa valeur sur une copie. Enregistrez la copie JSON ou choisissez **Appliquer à la machine active** pour mettre à jour la session.
- **Ctrl+Maj+F** ouvre la commande vectorielle. Après une perturbation de charge, cherchez « flux », figez une référence puis modifiez un réglage et relancez l’essai.
- **Ctrl+Alt+P** masque ou affiche les paramètres des espaces à panneau latéral. **F11** agrandit l’espace de travail, **Échap** le restaure et **F1** ouvre le cours.

## Examiner un calcul FEMM sans solveur

Ouvrez **Géométrie FEMM** pour la coupe 2D. Dans **Calcul et cartographie**, choisissez un calcul enregistré, par exemple 7,07 A, puis chargez-le. Revenez à **Entrefer FEM** et déplacez la sonde. La 3D est facultative. Les archives représentent leur géométrie et leur courant d’origine. Pour effectuer une nouvelle résolution, utilisez les sources Python avec FEMM 4.2 et pyFEMM installés. La version portable inclut uniquement la consultation et les analyses locales.

Si l’ouverture échoue, fermez l’application et lancez **Diagnostic_FEMM.cmd**. Ce démarrage privilégie la vue 2D et les messages de diagnostic Qt. Relevez l’action précise, la version de Windows, le modèle graphique et le dernier journal `%LOCALAPPDATA%\EV-LAB\logs\evlab-*.log` (repli dans `%TEMP%`). Relisez le journal avant de le partager.

## Construire depuis les sources

Depuis la racine du dépôt, sous Windows x64 avec Python 3.12 et une connexion pour les dépendances, exécutez dans une invite de commandes Windows

```bat
packaging\build_windows.bat
```

Si le lanceur `py` est absent, définissez d’abord `EVLAB_PYTHON` avec le chemin complet de `python.exe`. Le script crée un environnement, installe les versions de `requirements.txt`, assemble **dist\EVLab** et lance le contrôle consigné dans **build\smoke\smoke.log**. Distribuez le dossier entier. Pour relancer ce contrôle depuis la racine, utilisez `start /wait "" dist\EVLab\EVLab.exe --smoke build\smoke`.
