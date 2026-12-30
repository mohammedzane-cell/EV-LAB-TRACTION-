from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle,Arc
from matplotlib import rcParams
rcParams['pdf.fonttype']=42
def sheet(h):
 global a
 f,a=plt.subplots(figsize=(8,h));a.axis('off');a.set(xlim=(0,16),ylim=(0,h*2),aspect='equal');f.subplots_adjust(left=0,right=1,bottom=0,top=1)
def save(k):
 for ext in ['pdf','png']:plt.savefig(Path(__file__).resolve().parents[1]/'figures'/(k+'.'+ext),dpi=255)
 plt.close()
b='#145197';e='#c35322';g='#233c56'
def text(x,y,t,c=g,s=10):a.text(x,y,t,ha='center',va='center',color=c,fontsize=s,zorder=7)
def wire(x,y,c=g,w=1):a.plot(x,y,color=c,lw=w)
def box(x,y,t,c=b,d=2.7):
 a.add_patch(Rectangle((x-d/2,y-.55),d,1.1,facecolor='white',zorder=3,edgecolor=c,lw=1))
 text(x,y,t,c,9)
def arr(x,y,u,v,c=b):
 a.annotate('',xy=(u,v),xytext=(x,y),arrowprops=dict(arrowstyle='->',lw=1.2,color=c,shrinkA=0,shrinkB=0))
def seq(y,names,c=b):
 for i,t in enumerate(names):
  box(2+4*i,y,t,c)
  if i:arr(4*i-.65,y,4*i+.65,y,c)
sheet(3.5)
seq(6,['Essais\nU, I, P','Circuit Γ\nΩ, H','Limites V/f\nN·m, rad/s','Carte des pertes\nW'])
seq(3.5,['Cycle\nm/s, s','Dynamique\nN, N·m','Bilan du pack\nV, A, Wh','Échauffement\nK'],g)
wire([14,14,6],[5.45,4.8,4.8]);arr(6,4.8,6,4.05)
arr(14,5.45,14,4.05)
text(10,5.1,'Interpolation au point mécanique',b,8)
box(3,1,'FOC   ·   modèle dynamique',e,5)
box(10.6,1,'Bobinage   →   coupe FEM   →   sondes',e,8)
text(8,2.08,'ÉTUDES LOCALES     /     HORLOGES INDÉPENDANTES',e,8)
save('chaine')
sheet(4.5)
seq(8,['Rampe Ω*\n+ anticipation','PI vitesse\n→ couple limité','Flux, limites\n→ consignes d, q','PI courant\n+ découplage'])
seq(5,['Mécanique\nJ, B, charge','Machine αβ\nflux, couple','Pont moyen\nmaintien','Cercle U\nPark inverse'],g)
# flux des commandes vers la gauche
for i in [4,8,12]:
 a.add_patch(Rectangle((i-.64,4.78),1.28,.44,color='white',zorder=4))
 a.annotate('',(i-.65,5),(i+.65,5),arrowprops=dict(arrowstyle='->',color=g),zorder=5)
arr(14,7.45,14,5.55);arr(2,5.55,2,7.45);text(2.6,6.45,'Ω',b)
box(6,1.5,'Observateur\nflux rotorique',e)
box(10,1.5,'Axe estimé\n$\\hat{θ}$, glissement',e)
box(14,1.5,'Park direct\n$i_d$, $i_q$',e)
arr(7.35,1.5,8.65,1.5,e);arr(11.35,1.5,12.65,1.5,e)
arr(6,4.45,6,2.05,e);wire([6,14],[3.55,3.55],e);arr(14,3.55,14,2.05,e)
text(10,3.9,'Courant statorique αβ',e,9)
wire([2,2],[4.45,1.5],e);arr(2,1.5,4.65,1.5,e);text(2.85,1.88,'Codeur',e,9)
wire([15.35,15.78,15.78],[1.5,1.5,8],e);arr(15.78,8,15.35,8,e)
wire([10,10,8],[2.05,2.68,2.68],e);wire([8,8,10],[2.68,6.6,6.6],e);arr(10,6.6,10,7.45,e)
text(11,6.25,'Flux estimé',e,9)
save('regulation')
sheet(3.7)
for y,labs,lab in [(6,['Écart de vitesse','PI + anticipation','Limiteur de couple','Machine + inertie'],'Ω mesurée      /      intégration conditionnelle si saturation'),(2.45,['Écart d ou q','PI + compensation','Limiteur vectoriel','Pont + machine'],'Courant projeté      /      retour de 0,25 fois l’écart de tension')]:
 seq(y,labs)
 wire([14,14,2],[y-.55,y-1.82,y-1.82],e);arr(2,y-1.82,2,y-.55,e)
 text(8,y-1.42,lab,e,9)
save('boucles')
sheet(3.1)
wire([1,10],[5.6,5.6]);wire([1,10],[.6,.6]);text(.53,5.6,'U',b);text(.53,.6,'0',b)
for i,x in enumerate([2,5,8]):
 wire([x,x],[.6,5.6])
 for j,y in enumerate([4.35,1.85]):
  box(x,y,('S' if j==0 else '1 − S')+'ABC'[i],b,1.48)
 wire([x,x+1],[3.1,3.1]);a.scatter(x,3.1,s=10,c=g);text(x+1.35,3.1,'abc'[i],e)
for i in range(6):
 ang=np.pi*i/3; u,v=12.8+2.2*np.cos(ang),3.1+2.2*np.sin(ang)
 arr(12.8,3.1,u,v)
 wire([u,12.8+2.2*np.cos(ang+np.pi/3)],[v,3.1+2.2*np.sin(ang+np.pi/3)],'#a1b4c8')
 text(12.8+2.74*np.cos(ang),3.1+2.74*np.sin(ang),['100','110','010','011','001','101'][i],b,8)
arr(12.8,3.1,14.115,3.579,e)
save('pont')
sheet(3.6)
for y in (1,6):wire([1,15],[y,y])
for x,t in [(3,'$R_1$'),(10,'$jX$'),(13,"$R_2′ / g$")]:box(x,6,t,b,2.1)
for x,t in [(5.4,'$R_f$'),(7.6,'$jX_m$')]:
 wire([x,x],[1,6]);box(x,3.5,t,b,1.8)
wire([15,15],[1,6]);arr(1,1.15,1,5.85);text(.5,3.5,'V')
text(6.5,6.53,'E',e);text(11.5,4.15,'Branche rotorique',g);text(11.5,3.25,'Puissance d’entrefer',b)
text(11.5,2.4,"$3R_2′|I_2′|^2/g$",b)
save('schema')
sheet(2.85)
t=np.linspace(0,16,900)
for i in range(3):
 wire(t,2.8+1.9*np.cos(np.pi*t/4-2*np.pi*i/3)*np.exp(-((t-8)/6)**4),[b,'#859fc5','#bdcee3'][i],1.0)
wire([0,16],[2.8,2.8],'#8aa3c0',.4)
for k in range(36):
 t=k*np.pi/18
 wire([8+2.18*np.cos(t),8+2.42*np.cos(t)],[2.8+2.18*np.sin(t),2.8+2.42*np.sin(t)],b,.6)
arr(8,2.8,9.38,4.05,b)
save('frontispice')
