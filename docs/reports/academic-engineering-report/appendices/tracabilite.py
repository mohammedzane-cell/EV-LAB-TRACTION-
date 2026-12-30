"""Valide les ancrages du rapport dans la révision étudiée."""
import ast
import csv
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

A = Path(__file__).resolve().parent
D = A.parent
repo = D.parents[2]
src = repo / 'src/evlab'
pages = {}
numbers = Counter()
for page, chapter in enumerate((A/'texte.txt').read_text().split('@')[1:], 1):
    key, title = chapter.splitlines()[0].split('|')
    numbers[key] += 1
    pages[str(page)] = f'{key}.{numbers[key]}  {title}'

def test_cases(directory, files):
    cases = defaultdict(dict)
    for file in files:
        for c in ET.parse(directory/file).findall('.//testcase'):
            module = c.get('classname').split('.')[1]
            status = 'omis' if c.find('skipped') is not None else (
                'échec' if c.find('failure') is not None or c.find('error') is not None else 'réussis')
            cases[module][(c.get('classname'), c.get('name'))] = status
    return cases

fresh = test_cases(A, ['tests.xml', 'reprise.xml'])
prior = test_cases(D.parent/'qualification', ['professional-suite.xml','professional-recheck.xml'])
symbols = {}
with (A/'inventaire_sources.csv').open('w', encoding='utf-8-sig', newline='') as f:
    out = csv.writer(f, lineterminator='\n')
    out.writerow(['Source','Lignes','Classes, fonctions et méthodes définies (ligne)'])
    for path in sorted(src.rglob('*')):
        if path.suffix not in ('.py','.qml','.md','.svg','.ktx','.qss') or not path.is_file():
            continue
        text = path.read_text(encoding='utf-8-sig') if path.suffix != '.ktx' else ''
        refs = defaultdict(list)
        if path.suffix == '.py':
            for obj in ast.walk(ast.parse(text)):
                if isinstance(obj, (ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                    refs[obj.name].append(obj.lineno)
        symbols[path] = refs
        out.writerow([path.relative_to(repo),len(text.splitlines()) if text else '',' · '.join(
            f'{n} ({i})' for i,n in sorted((i,n) for n in refs for i in refs[n]))])

def source(loc):
    name, _, attr = loc.partition(':')
    path = src / (name if name.endswith('.qml') else name+'.py')
    if path not in symbols or (attr and attr not in symbols[path]):
        raise ValueError(loc)
    line = str(path.relative_to(repo))
    if attr:
        line += ' · '+attr+' (l. '+', '.join(map(str,symbols[path][attr]))+')'
    return line

errors = []
with (D/'technical_traceability_matrix.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w = csv.writer(f,lineterminator='\n')
    w.writerow(['Domaine','Fonction','Implémentation à 8cd76d0','Principe','Modèle ou méthode',
                'Éléments de preuve associés','Bilan du fichier entier après reprise','Section','Page imprimée'])
    for i,line in enumerate((A/'matrice.txt').read_text().splitlines(),1):
        page, area, feature, locations, principle, method, stem = line.split('|')
        test = 'test_'+stem
        filename = 'tests/'+test+'.py'
        if not (repo/filename).exists():
            errors.append((i, filename))
        try:
            links = ' ; '.join(map(source,locations.split()))
        except ValueError as e:
            errors.append((i, str(e)))
            continue
        group = fresh if test in fresh else prior
        note = 'Étude' if group is fresh else 'Archive'
        counts = Counter(group[test].values())
        result = note+' · '+', '.join(f'{n} {key}' for key,n in counts.items()) if counts else 'Voir le code de test'
        w.writerow([area,feature,links,principle,method,filename,result,pages[page],page])
if errors:
    raise ValueError(errors)
print(i, 'fonctions documentées,',len(symbols),'fichiers indexés')
