"""Contrôles d'intégrité de l'édition livrée. Python, PyMuPDF et python-docx."""
import csv
import re
import zipfile
from collections import Counter
from pathlib import Path

import fitz
from docx import Document

A = Path(__file__).resolve().parent
D = A.parent
root = D / "EV_LAB_TRACTION_Rapport_Engineering_FR"
pdf = fitz.open(root.with_suffix('.pdf'))
md = root.with_suffix('.md').read_text()
book = Document(root.with_suffix('.docx'))
assert len(pdf) == 87 and [i[2] for i in pdf.get_toc()] == list(range(2,88))
for i, page in enumerate(pdf):
    body = page.get_text()
    assert len(body)>240 and '\ufffd' not in body, i+1
    if i:
        number = 'i ii iii iv v vi vii'.split()[i-1] if i<8 else str(i-7)
        assert body.strip().splitlines()[-1]==number, i+1
        assert all(55 < b[0] < b[2] < 540 and 13 < b[1] < b[3] < 818
                   for b in page.get_text('blocks')), i+1
    page.get_pixmap(matrix=fitz.Matrix(.4,.4))
print('PDF · 87 pages rendues, 86 signets et folios, limites du texte vérifiées')
with zipfile.ZipFile(root.with_suffix('.docx')) as z:
    assert z.testzip() is None
assert len(book.inline_shapes)==52 and len(book.tables)==32
assert len(book._element.xpath('.//m:oMathPara'))==68
print('Word · 52 objets graphiques, 32 tableaux avec nomenclature, 68 équations hors texte')
def records(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f))[1:]
counts = Counter()
text = (A/'texte.txt').read_text()
for idx, cap, name, source, page, section in records(A/'figures.csv'):
    assert (D/'figures'/name).is_file()
    if not page:
        continue
    assert f'Figure {idx} — ' in md
    assert 'Figure '+idx in pdf[int(page)+7].get_text(), idx
    assert re.search(r'#'+Path(name).stem+r'\b',text)
    if source.startswith('docs/'):
        counts['captures archivées'] += 1
        assert (D.parents[3]/source).read_bytes()==(D/'figures'/name).read_bytes()
    elif source.startswith('tools/') or source=='appendices/captures.py':
        counts['captures de l’étude'] += 1
    else:
        counts['tracés et schémas'] += 1
        assert (D/source).is_file() and (D/'figures'/name).with_suffix('.pdf').is_file()
print('Figures ·',dict(counts))
assert sum(counts.values())==50
for f in re.findall(r'\]\((figures/[^)]+)\)',md):
    assert (D/f).is_file()
rows = records(D/'technical_traceability_matrix.csv')
for row in rows:
    assert row[-2].split()[0] in pdf.get_toc()[int(row[-1])+6][1]
assert len(rows)==96 and len(records(A/'inventaire_sources.csv'))==107
print('Matrice · 96 entrées liées aux sections, index de 107 fichiers')
