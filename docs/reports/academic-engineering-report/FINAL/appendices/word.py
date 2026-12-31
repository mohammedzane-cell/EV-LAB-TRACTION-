"""Transformation du Markdown en document Word avec équations OMML."""
from pathlib import Path
import re,subprocess,os,tempfile
from docx import Document
from docx.shared import Pt,Mm,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
os.chdir(Path(__file__).resolve().parents[1])
path=Path('EV_LAB_TRACTION_Rapport_Academique_ME3.md')
s=path.read_text(encoding="utf-8").replace('<!-- page -->','')
s=re.sub(r'!\[([^\n]+)\]\((figures/[^)]+)\)',lambda m:'![]('+m[2]+'){width=5.96in}\n\n'+m[1] if m[1].startswith('Figure') else '![]('+m[2]+'){width=6.2in}',s)
s=s.replace('enp.png){width=6.2in}','enp.png){width=0.91in}')
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/'word.docx'
 subprocess.run(['pandoc','-f','markdown-implicit_figures-smart','-M','lang=fr-FR','-o',p],input=s.encode(),check=True)
 doc=Document(p)
sect=doc.sections[0]
sect.page_width=Mm(210);sect.page_height=Mm(297)
sect.left_margin=sect.right_margin=Mm(23);sect.top_margin=sect.bottom_margin=Mm(23)
sect.different_first_page_header_footer=True
def color(s):return RGBColor.from_string(s)
blue='194D85'
for st in ['Normal','Body Text','First Paragraph','Heading 1','Heading 2']:
 style=next(v for v in doc.styles if v.style_id==st.replace(' ',''))
 h=st.startswith('Heading')
 for a in ('asciiTheme','hAnsiTheme'):
  f=style._element.get_or_add_rPr().find(qn('w:rFonts'))
  if f is not None:f.attrib.pop(qn('w:'+a),None)
 style.font.name='Inter Display' if h else 'Inter'
 style.font.bold=False;style.font.size=Pt(23 if st=='Heading 1' else 15 if h else 10.5)
 style.font.color.rgb=color(blue if h else '1B2D40')
 pp=style.paragraph_format;pp.space_before=Pt(7 if h else 0);pp.space_after=Pt(6);pp.line_spacing=1.1
header=sect.header.paragraphs[0]
rr=header.add_run('E V - L A B   T R A C T I O N                                     ÉLECTROTECHNIQUE     /     ENP  ALGER');rr.font.size=Pt(8);rr.font.color.rgb=color(blue)
foot=sect.footer.paragraphs[0];foot.alignment=1
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');foot._p.append(field)
for i,p in enumerate(doc.paragraphs):
 t=p.text;pf=p.paragraph_format
 if p.style.style_id=='Heading1':
  if t!='EV-LAB TRACTION':pf.page_break_before=True
  else:p.runs[0].font.size=Pt(39);pf.space_before=Pt(34)
 if i<9 and t.startswith('Laboratoire virtuel de la machine'):p.runs[0].font.size=Pt(19);pf.space_after=Pt(14)
 if t.startswith('ZANE Mohammed'):pf.space_before=Pt(12)
 if p._p.xpath('.//w:drawing'):
  p.alignment=0 if i==0 else 1;pf.keep_with_next=True
 if t.startswith(('Figure ','Tableau ')):
  for r in p.runs:r.font.size=Pt(9);r.font.color.rgb=color(blue)
  pf.keep_with_next=t.startswith('Tableau ')
 if p._p.xpath('.//m:oMathPara'):pf.space_after=Pt(6)
 if t.startswith('Pagination de'):p.runs[0].font.size=Pt(9)
for table in doc.tables:
 cols=list(zip(*[r.cells for r in table.rows]))
 weights=[max(6,max(len(c.text) for c in col))**.69 for col in cols]
 table.autofit=False
 for j,c in enumerate(table.columns):
  c.width=Mm(163*weights[j]/sum(weights))
 for i,row in enumerate(table.rows):
  row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
  if i==0:row._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
  for j,cell in enumerate(row.cells):
   cell.width=table.columns[j].width
   for p in cell.paragraphs:
    pf=p.paragraph_format;pf.space_before=Pt(2);pf.space_after=Pt(2);pf.line_spacing=1.0
    for r in p.runs:
     r.font.size=Pt(9)
     if i==0:r.font.color.rgb=color(blue)
doc.core_properties.author='ZANE Mohammed, MESSALAKA Yasser, BENSAFI Abderrahman, OULADHEDDAR Abderahim'
doc.core_properties.title='EV-LAB TRACTION'
doc.save(path.with_suffix('.docx'))
print('Tables',len(doc.tables),'objets',len(doc.inline_shapes),'équations',len(doc._element.xpath('.//m:oMathPara')))
