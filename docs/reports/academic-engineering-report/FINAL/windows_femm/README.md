# Qualification native à effectuer

Travailler dans le dépôt complet à la révision source indiquée dans le guide de publication. Les trois fichiers du présent dossier sont des copies pour consultation. Lancer depuis la racine du dépôt dans PowerShell avec Python 3.12, les dépendances du projet, pyfemm et FEMM 4.2 installé et ouvert une première fois. Fermer les travaux FEMM interactifs. Le lanceur utilise .venv ou le Python actif.

~~~powershell
.\tools\Run_Final_FEMM_Qualification.ps1 -Output C:\ME3\mesure01
~~~

Choisir une destination neuve. Pour reprendre avec la même configuration et la même installation, répéter la commande avec -Resume. La reprise réutilise les niveaux terminés. Le niveau interrompu est archivé puis recalculé. Si la bande doit être étendue, les trois maillages sont recalculés ensemble. Conserver les dossiers band0 à band2 disponibles. Les résultats finaux se trouvent au dernier niveau band réussi.

## Exploitation

- Examiner sweep.json et les solutions FEMM par fréquence. Les courants et flux liés sont des paires réelle et imaginaire de phase, crête. La durée par fréquence inclut la préparation et la résolution jusqu'à la lecture du circuit. La durée par balayage inclut aussi la sauvegarde et l'extraction détaillée du premier champ.
- Contrôler convergence.csv, convergence.svg, mesh.pdf et cost.pdf. Le pic de champ dans study.json correspond à la norme du champ réel à phase fixée aux centroïdes. Les ordres mécaniques p, Z−p, Z+p sont évalués en milieu d'entrefer. Le dénominateur de l'écart relatif est la valeur courante en module. Sous 1e−10 en unités SI, utiliser uniquement l'écart absolu. Examiner aussi les faibles ordres en teslas. Vérifier en priorité la stabilité de la fondamentale, du flux et de la constante rotorique puis les harmoniques et le coût. Aucun maillage ne peut être recommandé avant ces observations.
- Comparer les paramètres dans summary.md et study.json. Un échec de passivité, d'encadrement, de conditionnement ou de résidu impose de revoir le balayage avant d'utiliser les résultats. En cas de surintensité ou d'instabilité FOC, consulter les résultats intermédiaires. Ne pas modifier les protections pour forcer la comparaison.
- Dans le Studio électromagnétique, ouvrir field.npz pour inspecter les triangles ou sweep.json pour les réponses complexes. Pour prévisualiser les paramètres, reproduire la coupe à 36 encoches, quatre pôles, 28 barres, 10 spires, 6 A crête, pas 7, fer linéaire et même nombre de divisions. Vérifier la correspondance physique avant confirmation. Le TD5 ne possède pas de dossier géométrique établissant cette identité. L’automatisation étudie une substitution locale de sensibilité sans modifier le moteur de session.
- Examiner les neuf CSV dynamiques et les graphiques SVG. Le résumé automatique est séparé du rapport académique. Ne pas substituer des résultats sans examen des conventions, des résidus et de la convergence.
