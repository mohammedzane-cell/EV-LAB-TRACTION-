"""Contrôles indépendants des sorties. Depuis la racine du dépôt."""
import numpy as np, json, xml.etree.ElementTree as ET
from pathlib import Path
d=Path(__file__).parent
def read(p):return json.loads(p.read_text())
b=read(d/'commande.json')
for s in (.04,-.04,.5,1,-.005,-.05):
 T=3*230**2*2*s/(50*np.pi*(4+16*s*s))
 print('glissement, couple (N.m), P1 (W)',s,T,T*50*np.pi+690)
 if abs(s)==.04:
  q=next(row for row in b['fixed_speed'] if row['slip']==s)
  assert abs(T-q['gamma_Nm'])<1e-9 and abs(q['dynamic_Nm']/T-1)<.001
print('rampe 10-90 s',.8*(1000*np.pi/30)/400)
assert abs(b['speed']['rise_s']-.8*(1000*np.pi/30)/400)<.001
print('Pertes au point optimal (W)',6242.05092-5145.97884)
assert abs(6242.05092-5145.97884-(423.281272+501.378046+171.412763))<1e-4
for folder in sorted(Path('data/fem_cache').iterdir()):
 if not folder.is_dir():continue
 rows=np.loadtxt(folder/'b_r_demo.csv',delimiter=',',skiprows=1)
 theta=(np.arange(len(rows))+.5)*2*np.pi/len(rows)
 a=rows[:,1:]
 A=np.array([2*abs(np.exp(-1j*h*theta)@a)/len(rows) for h in (2,34,38)])
 print(folder,'T moyenne h2',A[0].mean(),'T image 1 h2 h34 h38',A[:,0])
 assert abs(A[0].mean()-(.965594 if '18A' in folder.name else .734396))<2e-6
print('Résidu route 50 A (J)',194125.024489-sum([53080.498674,50098.613072,11387.865878,163.70112,67394.345745,12000]))
def verdict(file):
 return {(c.get('classname'),c.get('name')):'echec' if c.find('failure') is not None or c.find('error') is not None else 'omis' if c.find('skipped') is not None else 'succes' for c in ET.parse(file).findall('.//testcase')}
for root,one,two in ((d,'tests','reprise'),(d.parents[1]/'qualification','professional-suite','professional-recheck')):
 f=verdict(root/(one+'.xml'));r=verdict(root/(two+'.xml'))
 assert r.keys()<=f.keys()
 print(one,[(len(x),*[list(x.values()).count(k) for k in ['succes','omis','echec']]) for x in (f,r,f|r)])
