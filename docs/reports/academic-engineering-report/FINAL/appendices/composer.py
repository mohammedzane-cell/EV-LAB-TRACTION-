from pathlib import Path
import re,csv,os
from collections import Counter
os.chdir(Path(__file__).resolve().parents[1])
A=Path('appendices')
name='EV_LAB_TRACTION_Rapport_Academique_ME3'
part={'I': 'Introduction et architecture', 'II': 'Modélisation de la machine', 'III': 'Caractéristiques et démarrage', 'IV': 'Identification et performances', 'V': 'Électronique de puissance', 'VI': 'Commande vectorielle', 'VII': 'Bobinage et éléments finis', 'VIII': 'Couplage et commande', 'IX': 'Traction électrique', 'X': 'Laboratoire et synthèse', 'A': 'Applications du TD5', 'B': 'Références'}
def split(k):return [p.strip().splitlines() for p in (A/k).read_text(encoding="utf-8").split('@')[1:]]
pages=split('texte.txt');pre=split('liminaires.txt')
def heads(p):return p[0].split('|')
titles=[]; figs={};tables=[];toc={};num=Counter()
for pg,p in enumerate(pages,1):
 k,title=heads(p);num[k]+=1;sec=k+('.'+str(num[k]) if num[k]>1 or k not in 'ABCD' else '')
 titles.append(sec);toc.setdefault(k,pg)
 for l in p:
  if l.startswith('!'):
   key,caption,src=l[1:].split('|');figs[key]=(len(figs)+1,caption,src,pg,sec)
  if l.startswith(':'):tables.append((l[1:],pg))
def ref(s):
 return re.sub(r'#(\w+)',lambda m:str(figs[m[1]][0]),s)
with open(A/'figures.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['Figure','Légende','Fichier','Origine','Page PDF imprimée','Section'])
 w.writerow(['Couverture','Logo ENP','enp.png','TP01 fourni, image 6, page 1','',''])
 w.writerow(['Couverture','Composition machines triphasées','frontispice.pdf','schemas.py','',''])
 for key,(i,caption,src,pg,sec) in figs.items():
  srcpath='tools/unified_capture.py' if src in ('capture','archive','captures') else {'archive':'docs/images/'+key+'.png','capture':'tools/capture_screenshots.py — clair 1366x850'}.get(src,'appendices/'+src+'.py')
  if src in ('schemas','etude','asservissement'):srcpath='../'+srcpath
  w.writerow([i,caption,key+'.png',srcpath,pg,sec])
def tex(s):
 s=ref(s)
 def plain(t):
  t=t.replace('&',r'\&').replace('_',r'\_').replace('%',r'\%').replace('−',r'\ensuremath{-}').replace('≈',r'\ensuremath{\approx}').replace('≤',r'\ensuremath{\leq}').replace('≥',r'\ensuremath{\geq}')
  return re.sub(r'(?<=\d) (?=\d{3}\b|\\%|°)', '~',t)
 return ''.join(a if a.startswith('$') else plain(a) for a in re.split(r'(\$[^$]*\$)',s))
pdf=[r'''\documentclass[a4paper,10pt]{article}
\usepackage[margin=23mm,top=25mm,bottom=24mm,headheight=15pt,headsep=11mm,footskip=12mm]{geometry}
\usepackage{amsmath,amssymb,fontspec,graphicx,xcolor,booktabs,array,adjustbox,fancyhdr}
\usepackage[hidelinks,bookmarksnumbered,pdfauthor={ZANE Mohammed, MESSALAKA Yasser, BENSAFI Abderrahman, OULADHEDDAR Abderahim},pdftitle={EV-LAB TRACTION — Étude de traction électrique}]{hyperref}
\setmainfont{Inter-Light.ttf}[Path=fonts/,BoldFont=Inter-Regular.ttf]
\newfontfamily\display{InterDisplay-Light.ttf}[Path=fonts/]
\newfontfamily\thin{InterDisplay-ExtraLight.ttf}[Path=fonts/]
\definecolor{bleu}{HTML}{164D87}\definecolor{ink}{HTML}{182531}\definecolor{brume}{HTML}{76869B}
\setlength{\parskip}{6pt}\setlength{\parindent}{0pt}
\newcommand{\sm}{\fontsize{8.8}{11.3}\selectfont}
\newcommand{\tinyhead}{\fontsize{7.6}{9}\selectfont}
\newcommand{\head}[1]{\fancyhead[R]{\tinyhead\color{bleu} #1}}
\newcommand{\titlepg}[2]{{\display\fontsize{25.5}{29.5}\selectfont\textcolor{bleu}{#1}\hspace{10pt}#2\par}\vspace{4pt}{\color{brume}\hrule height .3pt}\vspace{5pt}}
\newcommand{\shead}[1]{\par\vspace{6pt}{\display\fontsize{16}{19}\selectfont\color{bleu}#1\par}\vspace{1pt}}
\newcommand{\entry}[3]{\par\noindent\makebox[10mm][l]{\color{bleu}#1}#2\hfill\textcolor{bleu}{#3}\par}
\newsavebox{\mypage}
\newcommand{\opage}{\begin{lrbox}{\mypage}\begin{minipage}{\textwidth}\fontsize{10.5}{14.9}\selectfont\setlength{\parskip}{6.2pt}\setlength{\parindent}{0pt}\setlength{\abovedisplayskip}{6pt}\setlength{\belowdisplayskip}{6pt}\raggedright}
\newcommand{\epage}{\end{minipage}\end{lrbox}\typeout{HEIGHT \thepage\space \the\dimexpr\ht\mypage+\dp\mypage\relax}\noindent\makebox[\linewidth][c]{\adjustbox{max totalheight=244mm}{\usebox{\mypage}}}}
\begin{document}\color{ink}\pagestyle{empty}
\begin{minipage}[t]{.3\textwidth}\vspace{0pt}\includegraphics[width=24mm]{figures/enp.png}\end{minipage}\hfill
\begin{minipage}[t]{.68\textwidth}\vspace{2mm}\raggedleft{\sm École Nationale Polytechnique d’Alger\\Département d’Électrotechnique}\\[5pt]{\textcolor{bleu}{Machines électriques III}}\end{minipage}
\vspace{20mm}

{\thin\fontsize{43}{50}\selectfont EV-LAB TRACTION\par}
\vspace{3mm}
{\thin\fontsize{22}{26}\selectfont Laboratoire virtuel de la machine asynchrone\\en traction électrique\par}
\vspace{7mm}
\makebox[\linewidth][c]{\includegraphics[width=210mm]{figures/frontispice.pdf}}
\vspace{6mm}

{\display\fontsize{14}{18}\selectfont De l’identification des paramètres à l’analyse\\de la consommation sur cycle de conduite\par}
\vfill
{\color{brume}\hrule height .4pt}
\vspace{5mm}
\begin{minipage}[t]{.53\linewidth}{\tinyhead\color{bleu} GROUPE DE PROJET}\\[5pt]
{\bfseries ZANE Mohammed\\MESSALAKA Yasser\\BENSAFI Abderrahman\\OULADHEDDAR Abderahim}\end{minipage}\hfill
\begin{minipage}[t]{.44\linewidth}\raggedleft{\tinyhead\color{bleu} ENSEIGNANT}\\[5pt]
{\bfseries Pr. Kamel BOUGHRARA}\\[12pt]{\sm Année universitaire 2026–2027}\end{minipage}
\clearpage\pagestyle{fancy}\fancyhf{}\renewcommand{\headrulewidth}{.3pt}
\fancyhead[L]{\tinyhead\addfontfeatures{LetterSpace=14} EV-LAB TRACTION}\fancyfoot[C]{\sm\thepage}
\pagenumbering{roman}
''']
md=['![École Nationale Polytechnique](figures/enp.png)', 'École Nationale Polytechnique d’Alger · Département d’Électrotechnique · Machines électriques III', '# EV-LAB TRACTION', '## Laboratoire virtuel de la machine asynchrone en traction électrique', '![Du courant de phase au mouvement du véhicule](figures/frontispice.png)', 'De l’identification des paramètres à l’analyse de la consommation sur cycle de conduite', '**ZANE Mohammed**<br>\n**MESSALAKA Yasser**<br>\n**BENSAFI Abderrahman**<br>\n**OULADHEDDAR Abderahim**', 'Enseignant — Pr. Kamel BOUGHRARA', 'Année universitaire 2026–2027']
def br():md.append('<!-- page -->')
eq=nt=0
def tab(data,cap):
 global nt
 widths=[]
 for col in zip(*data):
  widths.append(max(6,max(len(x) for x in col))**.73)
 widths=[x/sum(widths) for x in widths]
 n=len(widths)
 spec=''.join(r'>{\raggedright\arraybackslash}p{\dimexpr '+str(round(w,4))+r'\linewidth-8pt\relax}' for w in widths)
 if cap:
  nt+=1
  pdf.append(r'\vspace{3pt}{\sm\textcolor{bleu}{Tableau '+str(nt)+r'} \enspace '+tex(cap)+r'\par}\nopagebreak')
  md.append('**Tableau '+str(nt)+'** — '+ref(cap))
 pdf.append(r'{\sm\setlength{\tabcolsep}{4pt}\renewcommand{\arraystretch}{1.34}\begin{tabular}{'+spec+r'}\toprule')
 rows=[]
 for i,row in enumerate(data):
  pdf.append(' & '.join([('%s'%tex(z) if i else r'\textcolor{bleu}{\bfseries '+tex(z)+'}') for z in row])+r'\\'+(r'\midrule' if i==0 else ''))
  rows.append('| '+' | '.join(row)+' |')
  if not i:rows.append('|'+'---|'*n)
 md.append('\n'.join(rows))
 pdf.append(r'\bottomrule\end{tabular}\par}')
def page(p,pg=None):
 global eq
 k,title=heads(p);sec=titles[pg-1] if pg else ''
 br();md.append('# '+(sec+'  ' if sec else '')+title)
 pdf.append(r'\head{'+(k+'   /   '+part[k].upper() if pg else 'ÉTUDE DE TRACTION ÉLECTRIQUE')+r'}\pdfbookmark[1]{'+sec+' '+title+'}{sec'+str(len(md))+r'}\opage\titlepg{'+sec+'}{'+title+'}')
 lines=p[1:]
 while lines:
  l=lines.pop(0)
  if not l:continue
  if l[0]=='+':
   pdf.append(r'\shead{'+tex(l[1:])+'}');md.append('## '+l[1:])
  elif l[0]=='=':
   eq+=1
   pdf.append(r'\begin{equation}'+l[1:]+r'\end{equation}');md.append('$$\n'+l[1:]+r'\qquad ('+str(eq)+')\n$$')
  elif l[0]=='!':
   key,caption,src=l[1:].split('|');idx=figs[key][0]
   ext='pdf' if Path('figures/'+key+'.pdf').exists() else 'png'
   pdf.append(r'\par\vspace{3pt}\centerline{\includegraphics[width=\linewidth,height='+('78mm' if key=='visual_pwm' else '100mm')+r',keepaspectratio]{figures/'+key+'.'+ext+r'}}\par{\sm\textcolor{bleu}{Figure '+str(idx)+r'}\enspace '+tex(caption)+r'\par}\vspace{3pt}')
   md.append('![Figure '+str(idx)+' — '+caption+'](figures/'+key+'.png)')
  elif l.startswith(':') or '|' in l and not '$' in l:
   data=[] if l.startswith(':') else [l.split('|')]
   while lines and '|' in lines[0] and (not data or lines[0].count('|')==len(data[0])-1) and lines[0][0] not in '!=:':data.append(lines.pop(0).split('|'))
   tab(data,l[1:] if l.startswith(':') else '')
  else:
   if l=='LIENSOFFICIELS':
    pdf.append(r'\textcolor{bleu}{\href{https://github.com/mohammedzane-cell/EV-LAB-TRACTION-}{EV-LAB TRACTION · dépôt officiel}\qquad\href{https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/tree/8efebf02bfc9c473e714222cedd4fcf999e6edcb}{Source étudiée · lien permanent}}\par')
    md.append('[Dépôt officiel](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-) · [Source étudiée](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/tree/8efebf02bfc9c473e714222cedd4fcf999e6edcb)')
   else:
    pdf.append(tex(l)+r'\par');md.append(ref(l))
 pdf.append(r'\epage\clearpage')
for p in pre[:2]:page(p)
def listing(title,rows):
 br();md.append('# '+title);md.append('Pagination de l’édition PDF.')
 pdf.append(r'\head{REPÈRES}\pdfbookmark[1]{'+title+'}{bookmark'+str(len(md))+r'}\opage\titlepg{}{'+title+r'}\fontsize{9.6}{13.3}\selectfont\setlength{\parskip}{5.4pt}')
 for idx,label,pg in rows:
  pdf.append(r'\entry{'+str(idx)+'}{'+tex(ref(label))+'}{'+str(pg)+'}')
  md.append(str(idx)+' · '+ref(label)+' — p. '+str(pg))
 pdf.append(r'\epage\clearpage')
listing('Sommaire',[(k,part[k],v) for k,v in toc.items()])
s=[(v[0],v[1].split('. ')[0].strip('.'),v[3]) for v in figs.values()]
listing('Liste des figures  ·  1',s[:20]);listing('Liste des figures  ·  2',s[20:])
listing('Liste des tableaux',[(i+1,c,v) for i,(c,v) in enumerate(tables)])
page(pre[2])
pdf.append(r'\pagenumbering{arabic}')
for i,p in enumerate(pages,1):page(p,i)
pdf.append(r'\end{document}')
Path(name+'.tex').write_text('\n'.join(pdf), encoding='utf-8')
Path(name+'.md').write_text('\n\n'.join(md)+'\n', encoding='utf-8')
print(len(pages),eq,len(figs),len(tables))
