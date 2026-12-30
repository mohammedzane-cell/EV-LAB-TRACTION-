# Annexe numérique · EV-LAB TRACTION

[L’arbre étudié](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/tree/8cd76d0b391ec33510f11c44e49a722e06437b60) correspond à la branche `feature/ev-lab-visual-excellence`. Les chemins de code et les lignes de la matrice renvoient à cette révision. Les annexes ne changent pas les calculs de l’application.

## Lire les preuves

- Le PDF fait foi pour la pagination. Le DOCX possède des équations Word modifiables. Le Markdown utilise les images PNG du répertoire voisin `figures` et des expressions en LaTeX. Conserver cette arborescence.
- `figures.csv` donne la source, le numéro, la section et la page imprimée de chaque illustration. Les 20 schémas et tracés numérotés sont également fournis en PDF vectoriel. La couverture comporte une composition originale et le logo extrait du TP01 fourni pour cette étude. Vérifier l’année 2026–2027 reprise du TP01 avant remise. L’encadrement reste à renseigner.
- `inventaire_sources.csv` répertorie les fichiers de `src/evlab`. La matrice à la racine relie les fonctionnalités aux définitions et aux tests associés. Les comptes de tests portent sur le fichier entier, parfois commun à plusieurs fonctions. Il ne faut pas additionner les lignes de la matrice.
- `calculs.txt` conserve les résultats intermédiaires, `instant.txt` les lectures dynamiques et `interface.json` les valeurs lues sur les widgets. Les neuf captures claires proviennent de cette exécution. Dix autres captures, dont les scènes 3D, proviennent directement de `docs/images` à la révision de référence.
- `commande.json` correspond au banc FOC. `route.json` et `route_seule.json` correspondent au même banc de véhicule, sous charge concurrente puis isolé. Les temps dépendent de la machine. `controle.txt` contient les vérifications analytiques et les amplitudes de Fourier obtenues directement par sommation des échantillons. Les champs proviennent des enregistrements livrés. Aucune nouvelle résolution FEMM ni mesure sur moteur physique n’a été réalisée.
- Les fichiers `tests` et `reprise` en TXT et XML gardent le premier verdict et la reprise des deux seuils temporels. Le dernier état est calculé par couple classe–nom de test. L’archive distincte `docs/reports/qualification/professional-{suite,recheck}.xml` du dépôt sert uniquement à la comparaison historique.

## Reproduire les calculs

Travailler dans une copie de la révision indiquée, avec ce dossier placé dans `docs/reports/academic-engineering-report`. Commandes Bash depuis la racine du dépôt. Les scripts de figures remplacent leurs propres tracés. Les commandes ci-dessous enregistrent les nouveaux journaux dans un dossier temporaire pour préserver les originaux.

```bash
python3.12 -m venv /tmp/ev-rapport
source /tmp/ev-rapport/bin/activate
python -m pip install -r requirements.txt
export PYTHONPATH="$PWD/src" MPLBACKEND=Agg QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1
D="$PWD/docs/reports/academic-engineering-report"
A="$D/appendices"
R=$(mktemp -d)
python "$A/etude.py" > "$R/calculs.txt"
python "$A/asservissement.py" > "$R/instant.txt"
python "$A/schemas.py"
python tools/foc_benchmark.py > "$R/commande.json"
python tools/benchmark_forward.py > "$R/route.json"
python tools/capture_screenshots.py --theme light --size 1366x850 --out "$R/captures" --numbers "$R/interface.json"
python "$A/controle.py"
python "$A/tracabilite.py"
```

Le contrôle lit les journaux livrés dans cette annexe. Pour contrôler une nouvelle campagne, comparer les sorties à celles livrées puis substituer les nouveaux journaux dans une copie. Le contrôle du résidu routier reprend les termes imprimés à six décimales. Sa précision est limitée par cet arrondi.

```bash
python -m pytest -q -ra --disable-warnings tests/test_{battery,cage,characteristics,circuit,cycles,drive,femm_model,foc,forward,identification,inverter,losses,losses_inverter,optimise,scene3d,sweep,thermal,vehicle,winding}.py --junitxml="$R/tests.xml"
python -m pytest -ra tests/test_losses.py::test_160_by_120_map_under_one_second tests/test_optimise.py::test_one_evaluation_is_fast --junitxml="$R/reprise.xml"
```

Environnement de l’étude sous Linux avec Python 3.12.14, NumPy 2.4.6, SciPy 1.17.1, Matplotlib 3.11.2, PySide6 6.12.0 et pytest 9.2.0. Les tests sur le solveur natif et les cycles WLTC manquants sont signalés dans les journaux.

## Rééditer le rapport

Les sources communes sont `liminaires.txt` et `texte.txt`. Une ligne commençant par @ ouvre une section, + un intertitre, = une équation, ! une figure et deux-points un tableau. Le caractère | sépare les cellules. Les renvois aux figures prennent la forme #identifiant. Une régénération écrase le Markdown et le DOCX. Conserver les modifications directes de ces deux formats dans une copie distincte.

Outils d’édition indépendants d’EV-LAB, utilisés sous Linux avec XeLaTeX, xdvipdfmx, Pandoc 3.1.11.1 et LibreOffice pour la vérification Word. Le bloc de préparation télécharge quatre graisses de la [famille Inter](https://github.com/rsms/inter) sous [licence OFL](https://github.com/rsms/inter/blob/master/LICENSE.txt). Les fichiers locaux sont convertis sans modification du dessin. Les polices peuvent aussi être installées manuellement aux chemins indiqués par le script.

```bash
python -m pip install python-docx==1.2.0 PyMuPDF==1.26.6 fonttools==4.69.1 brotli
cd "$D"
python - <<'PY'
from io import BytesIO
from urllib.request import urlopen
from fontTools.ttLib import TTFont
for face in ['Inter-Light','Inter-Regular','InterDisplay-Light','InterDisplay-ExtraLight']:
    base = 'https://raw.githubusercontent.com/rsms/inter/master/docs/font-files/'
    with urlopen(base+face+'.woff2') as response:
        font = TTFont(BytesIO(response.read()))
    font.flavor = None
    font.save('/tmp/'+face+'.ttf')
PY
N=EV_LAB_TRACTION_Rapport_Engineering_FR
python appendices/composer.py
for passage in 1 2; do
  xelatex -no-pdf -halt-on-error -interaction=nonstopmode -output-directory=/tmp /tmp/document.tex
done
xdvipdfmx -q -o "$N.pdf" /tmp/document.xdv
python appendices/word.py
python appendices/verifier.py
```

Les deux passes de composition résolvent les destinations des signets. Le contrôle final vérifie l’intégrité des fichiers, les numéros de page, les figures et les renvois. Les décomptes attendus correspondent à cette édition. En cas de modification de la structure, actualiser la matrice puis revoir les pages composées. L’épreuve LibreOffice de cette édition comporte 70 pages. Les sauts peuvent évoluer selon les polices disponibles dans Word.
