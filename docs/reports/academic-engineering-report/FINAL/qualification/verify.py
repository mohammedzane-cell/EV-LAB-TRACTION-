from pathlib import Path
import fitz, zipfile,csv,re,json
from docx import Document
import numpy as np
base=Path(__file__).resolve().parents[1]
stem=base/'EV_LAB_TRACTION_Rapport_Academique_ME3'
pdf=fitz.open(stem.with_suffix('.pdf'))
assert len(pdf)==65 and [t[2] for t in pdf.get_toc()]==list(range(2,66))
for i,page in enumerate(pdf):
    text=page.get_text()
    assert len(text)>220 and not re.search(r'feature/|8cd76d0|58c5b45|484f727|1cb47a9|512ade7|pytest|github|commit|JUnit|\x00|\ufffd',text,re.I),i
    if i:
        assert text.strip().splitlines()[-1]==('i ii iii iv v vi vii'.split()[i-1] if i<8 else str(i-7)),i
        assert all(52 < b[0] < b[2] < 543 and 12 < b[1] < b[3] < 820 for b in page.get_text('blocks')),i
    page.get_pixmap()
print("65 pages, 64 signets et folios vérifiés")
print([a.get('uri') for a in pdf[-1].get_links()])
with zipfile.ZipFile(stem.with_suffix('.docx')) as z:
    assert z.testzip() is None
book=Document(stem.with_suffix('.docx'))
assert len(book.inline_shapes)==42 and len(book.tables)==20 and len(book._element.xpath('.//m:oMathPara'))==56
print("Word, 42 images dont la couverture, 20 tableaux dont deux de notation et 56 équations")
s=(base/'appendices/texte.txt').read_text()
for i,caption,name,source,pg,sec in list(csv.reader((base/'appendices/figures.csv').open(encoding='utf-8-sig')))[3:]:
    assert 'Figure '+i in pdf[int(pg)+7].get_text() and '#'+Path(name).stem in s,i
    assert (base/'figures'/name).exists()
assert set(re.findall(r'\[(\d+)\]',s.split('@B|')[0]))=={str(k) for k in range(1,16)}
print("40 figures référencées et 15 renvois bibliographiques")
num=base/'numerical_results'
j=json.loads((num/'comparaison.json').read_text())
for mode in ['load','speed','brake']:
    d=np.load(num/(mode+'.npz'))
    for i,m in enumerate(j[mode].values()):
        assert np.isclose(np.sqrt(np.mean(d['flux_error_Wb'][i]**2)),m['flux_rms_error_Wb'])
        assert abs(m['residual_J'])<1e-4
print("Neuf essais sur étalon, erreurs de flux et résidus énergétiques contrôlés")
