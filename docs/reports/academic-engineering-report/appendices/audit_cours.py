"""Vérification de l'édition de 70 pages. Depuis la racine avec PYTHONPATH=src et XlsxWriter."""
from pathlib import Path
from textwrap import wrap
import csv, re, math
from collections import Counter
import numpy as np
import xlsxwriter
from evlab.core import session, circuit

D = Path(__file__).resolve().parents[1]
R = D.parents[2]
C = R/'src/evlab/docs/cours'
A = D/'appendices'
pages = (A/'texte.txt').read_text().split('@')[1:]
md = next(D.glob('EV_LAB_TRACTION_Rapport_Engineering_FR.md')).read_text()
def records(file):
    with file.open(encoding='utf-8-sig') as f:
        return list(csv.reader(f))
wb = xlsxwriter.Workbook(D/'EV_LAB_Verification_cours_MAS.xlsx',{'strings_to_formulas':False,'strings_to_urls':False})
wb.set_properties({'title':'EV-LAB · Concordance du rapport, du logiciel et des enseignements'})
def fmt(**opts):
    return wb.add_format(dict(font_name='Calibri',font_size=11,font_color='#152C44',valign='vcenter',text_wrap=True,**opts))
title = wb.add_format(dict(font_name='Calibri Light',font_size=18,font_color='white',bg_color='#163755',valign='vcenter',indent=1))
note = fmt(bg_color='#E8F2FA',indent=1)
header = wb.add_format(dict(font_name='Calibri',font_size=11,font_color='white',bold=True,bg_color='#185D86',valign='vcenter',text_wrap=True))
body=[fmt(bg_color=x) for x in ['#FFFFFF','#F0F5F9']]
amber=fmt(bg_color='#FFE8C7',bold=True)
green=fmt(bg_color='#D7F1E7',bold=True)
def sheet(name, label, intro, heads, widths, data,freeze=1):
    sh = wb.add_worksheet(name)
    sh.hide_gridlines(2)
    sh.set_landscape()
    sh.set_paper(9)
    sh.fit_to_pages(1,0)
    sh.set_margins(.25,.25,.45,.45)
    sh.repeat_rows(0,3)
    sh.print_area(0,0,len(data)+3,len(heads)-1)
    sh.set_footer('&LEV-LAB  /  8cd76d0&R&P sur &N')
    sh.set_tab_color('#168785' if name in ['Synthèse','Cercle TD5'] else '#255F96')
    sh.merge_range(0,0,0,len(heads)-1,'EV-LAB    /    '+label,title)
    sh.merge_range(1,0,1,len(heads)-1,intro,note)
    sh.set_row(0,36)
    sh.set_row(1,48)
    sh.set_row(2,6)
    sh.set_row(3,33)
    for c,h in enumerate(heads):
        sh.set_column(c,c,widths[c])
        sh.write(3,c,h,header)
    for i,row in enumerate(data,4):
        assert len(row)==len(heads)
        lines=1
        for c,s in enumerate(row):
            style=amber if s in ['Partiel','Absent','Indéterminé'] else green if s=='Traité' else body[i%2]
            sh.write(i,c,s,style)
            lines=max(lines,len(wrap(str(s),int(.85*widths[c]))))
        sh.set_row(i, max(28,lines*16+7))
    sh.freeze_panes(4,freeze)
    sh.autofilter(3,0,len(data)+3,len(heads)-1)
    return sh
index=wb.add_worksheet('Synthèse')
def section(s):
    return re.sub(r'\s+',' ',s).strip().replace(chr(96),'')
def lessons():
    for f in sorted(C.glob('0[1-7]*.md')):
        s=f.read_text()
        for m in re.finditer(r'^#### (.*?)\n(.*?)(?=^#{1,4} |\Z)',s,re.M|re.S):
            b=m[2]
            def value(start):
                return section(b.split(start,1)[1].split('\n\n')[0])
            yield m[1],f.stem+ '.md · l. '+str(s.count('\n',0,m.start())+1),section(b.strip().split('\n\n')[0]),value("**Dans l'application.**"),value('**Dans le cours.**')
routes=['7','7','3','8','8','8','8','8','4–6','4–6','4–5','5','9','6','9','9',
        '10','4','11, 29','10','6, 10–11','10–11','10–11','11',
        '12','12','12','13, 17','9, 12','13','37','37','38','38','38–42','46–47',
        '43','44','44','7, 43–44','44','43','28–29','28','29','29','29–30','30','29','30, 35',
        '46','10, 46','46','46','46','46, 48']
gaps={
9:'Courant complexe présenté. Préciser cos φ = Re(I₁)/|I₁| pour V réel positif, avec le signe du transit.',
16:'Les écarts sont chiffrés. Ajouter 100 (x − xᵣ)/xᵣ et exclure une référence nulle.',
28:'La loi par composants est développée. La variante linéaire P₀ + k P_moteur est citée sans ses coefficients.',
29:'Distinguer la perte constante du banc et la traînée de carte. À Ω = 0, shaft_torque_limit conserve le couple interne par convention.',
33:'Classe et rapport W/kg expliqués. Expliciter le choix du maximum de puissance mécanique comme proxy de plaque.',
35:'Énergie et récupération chiffrées. Le calcul inverse de puissance et la saturation de récupération ne sont pas déroulés pas à pas.',
38:'Les deux modes sont reliés aux valeurs propres. Il manque le calcul de τᵢ = −1/λᵢ pour un mode stable.',
40:'La loi affine est indiquée. Écrire explicitement la référence thermique des pertes cuivre de la carte.',
47:'Le cumul des conducteurs et la FFT sont décrits. La dérivation du spectre analytique par phase reste abrégée.'}
remarks={10:'Pour g < 0, la valeur efficace requiert |g| au numérateur. La formule intégrée reproduite à droite suppose g ≥ 0. Le noyau rotor_current applique bien le module et le rapport utilise les complexes.'}
entries=list(lessons())
assert len(entries)==len(routes)==56
data=[]
for i,((name,path,law,code,source),pg) in enumerate(zip(entries,routes),1):
    assert all(0<int(k)<=62 for k in re.findall('[0-9]+',pg))
    data.append([i,name,pg,'Partiel' if i in gaps else 'Traité',(gaps|remarks).get(i,'Principe et exploitation présents.'),law,source,path,code])
sheet('56 leçons','Lois de la bibliothèque pédagogique',
      'Appréciation de lecture de l’édition de 70 pages. « Traité » signifie que le principe et sa mise en œuvre sont expliqués. « Partiel » signale un développement utile manquant. Les citations du polycopié sont celles des leçons du logiciel.',
      ['N°','Leçon intégrée','Page imprimée','Portée','Observation sur le rapport','Formule du support intégré','Attribution par EV-LAB','Source dans docs/cours','Indications du support sur le code'],[7,33,13,14,38,39,41,28,42],data,2)
gloss=[]
for l in (C/'91_glossaire.md').read_text().splitlines():
    if l.startswith('## '): group=l[3:]
    if not l.startswith('| ') or l.startswith('| Symbole'):continue
    sym,meaning,unit,tabs=map(str.strip,l[1:-1].split('|'))
    gloss.append([group,sym,meaning,unit,tabs])
assert len(gloss)==72
sheet('Symboles','Glossaire de la bibliothèque',
      'Les 72 lignes de 91_glossaire.md sont regroupées par contexte. Le même symbole peut changer de sens. Dans ce tableau, RPM signifie rapport puissance/masse (W/kg). Les vitesses affichées en tr/min utilisent une autre convention.',
      ['Domaine','Symbole du cours intégré','Définition','Unité','Onglets'],[30,26,68,24,15],gloss)
terms=[]
for l in (C/'92_notation.md').read_text().splitlines():
    if l.startswith('| ') and l.count('|')==5 and not l.startswith('| Cours'):terms.append([s.strip() for s in l[1:-1].split('|')])
assert len(terms)==10
terms.extend([
['U','U_LL / U_dc','Distinguer tension entre phases aux essais et tension continue aux bornes du pont.', 'V'],
['FOC / RFOC','Commande vectorielle','Orientation du repère sur le flux rotorique estimé. La commande sépare les consignes de flux et de couple.', '—'],
['αβ / dq','Clarke / Park','Repère statorique fixe puis repère tournant. Les projections de courant dans le studio sont des valeurs crête.', 'A'],
['PI','Proportionnel et intégral','La contribution intégrale mémorise l’erreur. La protection anti-emballement limite son accumulation en saturation.', 'Selon la boucle'],
['MLI / PWM','Modulation de largeur d’impulsion','La fraction de période passée à l’état haut fixe la tension moyenne de chaque bras.', '1'],
['SPWM / SVPWM','Sinusoïdale / vectorielle','La seconde agit sur le mode commun pour étendre le domaine linéaire.', '—'],
['FMM / FEM','Force magnétomotrice / éléments finis','Ne pas confondre la source magnétique avec la méthode de résolution. La f.é.m. désigne une tension induite.', 'A·tour / —'],
['FEMM','Finite Element Method Magnetics','Solveur. Une archive de champ plan et son extrusion graphique restent des données 2D.', '—'],
['SOC / OCV','Charge relative / tension à vide','La tension en charge comprend une chute ohmique. Le SOC est rapporté à la capacité utilisable.', '1 ou % / V'],
['WLTC','Cycle de conduite normalisé','Le fichier cycle_demo.csv employé pour la démonstration ne remplace pas une mesure sur cycle homologué.', 's et m/s'],
['τ','Constante de temps / pas polaire','Le contexte thermique ou géométrique distingue les deux grandeurs.', 's / encoches'],
['B','Frottement visqueux / induction','Dans J dΩ/dt, B multiplie Ω. Au niveau de l’entrefer, B est l’induction magnétique.', 'N·m·s/rad / T'],
['g / g₀','Glissement / gravité','Le signe du premier dépend de la vitesse relative. Le second intervient dans la résistance à l’avancement.', '1 / m/s²'],
['FFT','Transformée de Fourier rapide','Dans l’entrefer, un rang mécanique est un nombre de périodes spatiales par tour.', 'rang sans dimension'],
['ε','Contrainte de temps','Le calcul minimise les Wh/km en imposant un temps maximal de passage de 0 à 50 km/h.', 's']])
sheet('Conventions','Correspondance et termes techniques',
      'Les dix premières lignes reprennent les correspondances de 92_notation.md. Les suivantes explicitent des conventions du rapport et des studios avancés. Un trait indique une grandeur sans unité ou un nom de méthode.',
      ['Cours ou terme','Application / sens','Définition et point de vigilance','Unité'],[24,35,77,24],terms)

matrix=records(D/'technical_traceability_matrix.csv')
assert len(matrix)==88
for row in matrix[1:]:
    assert (R/row[5]).is_file()
    for path in row[2].split(' ; '):
        assert (R/path.split(' · ')[0]).is_file()
sheet('Application','Inventaire des fonctionnalités',
      'Chaque source et fichier de test a été retrouvé dans le dépôt. Le verdict résume le fichier de tests après reprise. Les fichiers peuvent se répéter. Un inventaire de fonctions ne mesure pas la couverture de chaque commande graphique.',
      matrix[0],[20,34,56,24,32,30,25,34,12],matrix[1:],2)
tables=[]
for pg,p in enumerate(pages,1):
    for t in re.findall('^:(.+)$',p,re.M):
        idx=len(tables)+1
        caption=re.search(r'^\*\*Tableau '+str(idx)+r'\*\* — (.+)$',md,re.M)[1]
        assert caption==t.replace('#pont','11')
        table=p.split('\n:'+t+'\n')[1].splitlines()
        n=table[0].count('|')
        height=0
        for line in table:
            if line.count('|')!=n: break
            height+=1
        tables.append([idx,pg,caption,height-1,n+1,table[0].replace('|',' · ')])
assert len(tables)==21
sheet('Tableaux','Contrôle des tableaux numérotés',
      'Titres et structure vérifiés dans les sources éditoriales et le Markdown. Deux tableaux supplémentaires de nomenclature figurent en page vii. Ce décompte ne constitue pas une validation expérimentale des valeurs.',
      ['N°','Page','Objet','Lignes de données','Colonnes','Intitulés des colonnes'],[9,9,57,16,14,67],tables)
m=session.td5_ex1()
assert (m.v_phase,m.f_rated,m.r1,m.r2p,m.r_fe,m.x_m,m.x_leak,m.pole_pairs)==(230,50,0,2,230,46,4,2)
slip=np.unique(np.r_[np.linspace(-1.,2.,301).round(6),-.005])
current=1-5j+230*slip/(2+4j*slip)
x,y=current.real,-current.imag
speed=1500*(1-slip)
P=690*x
torque=(P-690)/(50*np.pi)
loss=slip*(P-690)
converted=(1-slip)*(P-690)
for left,right in [(abs(current-(1-5j)),circuit.rotor_current(m,slip)),(abs(current),circuit.stator_current(m,slip)),(x/abs(current),circuit.power_factor(m,slip)),(torque,circuit.torque(m,slip)),(P,circuit.input_power(m,slip)),(speed*np.pi/30,circuit.mechanical_speed(m,slip)),(P,690+loss+converted)]:
    np.testing.assert_allclose(left,right,atol=1e-9,rtol=1e-12)
err=np.hypot(x-1,y-33.75)-28.75
assert np.max(abs(err))<1e-10 and np.min(loss)>=0
rows=[[float(xx) for xx in row] for row in zip(slip,speed,x,y,abs(current),x/abs(current),P,torque,loss,converted,err)]
heads=['g','n (tr/min)','Re I₁ (A)','−Im I₁ (A)','|I₁| (A)','cos φ signé','P₁ (W)','Cₑ (N·m)','Pⱼ₂ (W)','P conv. (W)','Écart radial (A)']
grid=sheet('Calcul MAS','Confrontation indépendante au noyau',
      'TD5 à fréquence fixe. Calcul complexe indépendant et vérification par stator_current, power_factor, input_power, torque et mechanical_speed. Les points pour g > 1 prolongent le circuit stationnaire hors de la plage de l’atelier. Écart radial par rapport au cercle théorique.',
      heads,[11,13,14,14,14,14,16,15,15,16,17],rows,2)
formats = {}
for k,r in enumerate(rows,4):
    for j,val in enumerate(r):
        if (j==10,k%2) not in formats:
            formats[j==10,k%2]=wb.add_format({'num_format':'0.00E+00' if j==10 else '0.0000','bg_color':['#FFFFFF','#F0F5F9'][k%2],'font_color':'#163755'})
        grid.write_number(k,j,val,formats[j==10,k%2])
circle=sheet('Cercle TD5','Diagramme du courant statorique',
      'Complément analytique. Lecture du lieu parcouru à 50 Hz pour 230 V simples, deux paires de pôles, R₁ = 0, R′₂ = 2 Ω, X = 4 Ω, Rf = 230 Ω et Xm = 46 Ω. Le tracé a été construit pour cette vérification. Il ne constitue pas une fonction graphique de l’application.',
      heads[:10],[10,14,15,15,15,15,16,14,15,15],[[round(z,4) for z in r[:10]] for r in rows if r[0] in (-.05,-.005,0,.04,.5,1,1.5)])
plot=wb.add_chart({'type':'scatter','subtype':'straight'})
for a,b,lab,color in [(-1,0,'g ≤ 0','#1A6A99'),(0,1,'0 ≤ g ≤ 1','#078571'),(1,2,'g ≥ 1','#C25623')]:
    lo=4+slip.tolist().index(a)
    hi=4+slip.tolist().index(b)
    plot.add_series({'name':lab,'categories':['Calcul MAS',lo,2,hi,2],'values':['Calcul MAS',lo,3,hi,3],'line':{'width':2.4,'color':color}})
plot.set_x_axis({'name':'Re I₁ (A)','min':-35,'max':35,'major_unit':10,'crossing':'min','label_position':'low'})
plot.set_y_axis({'name':'−Im I₁ (A)','min':0,'max':70,'major_unit':10,'crossing':'min'})
plot.set_legend({'position':'bottom'})
plot.set_size({'width':468,'height':470})
circle.insert_chart('A13',plot)
for k,txt in enumerate([
    '1   Poser I₁ = 1 − j5 + 230 g / (2 + j4g). La première somme représente la branche parallèle. Les deux composantes du tableau sont en ampères efficaces.',
    '2   Avec x = Re I₁ et y = −Im I₁, éliminer g donne (x − 1)² + (y − 33,75)² = 28,75² en A². Le lieu représenté se limite à −1 ≤ g ≤ 2. Les axes sont gradués en ampères.',
    '3   Au synchronisme, I₁ = 1 − j5 A. Le couple s’annule, mais la branche fer prélève 690 W. À g = −0,005, le couple est négatif et la machine absorbe encore environ 293 W.',
    '4   À g = 1, toute la puissance d’entrefer va au cuivre rotorique. À g = 1,5, le rotor tourne en sens inverse du champ. La puissance convertie devient négative et les pertes rotoriques dépassent la puissance d’entrefer.',
    '5   Le modèle ne représente ici ni commutation de phases ni transitoire de démarrage. L’écart radial maximal calculé est inférieur à 10⁻¹⁰ A. Cette précision vérifie l’algèbre dans ce cas idéal.']):
    circle.merge_range(12+5*k,6,16+5*k,9,txt,body[k%2])
circle.print_area('A1:J40')
circle.fit_to_pages(1,1)

source='https://drive.google.com/file/d/15wNa514GVN-mytlUn-ZZKWKe8WJefEw5/view'
topics=[
['A · 1–2','82–83','Construction du stator et du rotor','Partiel','28, 31, 36, 49','La coupe et la cage sont détaillées. Ajouter les bagues, balais et bornes du rotor bobiné.'],
['A · 3','84–86','Rotor ouvert, fermé et en cage','Partiel','4–5, 20, 36','Comparer f₂ = gf et la tension à vide du rotor bobiné à la circulation du courant en court-circuit.'],
['A · 4','86–88','F.é.m. et fonctionnement en charge','Partiel','4–5, 29–30','La f.é.m. statorique et la branche magnétisante sont traitées. Il manque le passage par la tension rotorique et les courants ramenés.'],
['A · 5','88–94','Origine du schéma par phase','Partiel','4, 6, 20','La réduction matricielle des enroulements aux grandeurs ramenées est abrégée. Pour la figure 7 du cours, choisir Bornes. Le montage TP3 place R₁ en amont.'],
['A · 6','94–97','Courants, puissances, couple, rendement','Traité','4–6, 12–13, 54','Comparer à périmètre identique. Le rendement au bus inclut l’onduleur. Le rendement aux bornes de la machine l’exclut.'],
['A · 7','97–99','Caractéristique mécanique et maximum','Traité','5–6, 10–11','Le point critique est obtenu par le schéma de Thévenin. Avec R₁ nul, g critique = R′₂/X.'],
['B · 1–2','99–101','Construction du cercle de courant','Absent','—','Voir Cercle TD5 pour la construction analytique dans un cas idéal. Le cercle de limitation du courant FOC est un objet différent.'],
['B · 3','101–104','Axes des puissances et pertes sur le cercle','Absent','—','Le bilan numérique des pages 5 et 13 ne développe pas les projections géométriques.'],
['B · 4','104–109','Points remarquables M₀, M∞, Mᵥ, Mc','Absent','—','Les régimes à vide et bloqué existent séparément. La construction graphique des points manque. Ne pas confondre M₀ et Mᵥ en présence de frottements.'],
['B · 5','109–112','Construction normalisée UTE','Absent','—','Restent à tracer à partir des essais le centre corrigé, les droites de puissance utile, de couple et de glissement. Le complément analytique du classeur ne remplace pas ce tracé.'],
['B · 6','112–117','Courant, facteur de puissance, couple, rendement','Partiel','5–6, 12–13','Calculs électriques et courbes disponibles. Reconstituer les quatre caractéristiques par lecture du cercle puis comparer aux courbes directes.'],
['B · 7','117–120','Influence de R′₂, de V et de f','Partiel','6, 10–11','Sensibilités et V/f expliqués. Isoler la variation de V à fréquence fixée et comparer les lieux du courant sous excitations distinctes.'],
['C · 1–2','120–123','Essai à vide et séparation des pertes','Partiel','7–8','La régression du banc est explicitée. Distinguer l’extrapolation et l’essai entraîné au synchronisme pour isoler les pertes mécaniques.'],
['C · 3','123–124','Rotor bloqué à tension réduite','Partiel','8','L’extraction des paramètres est traitée. Compléter par le report à tension nominale du courant et de la puissance en régime linéaire.'],
['C · 4','124–125','Relevés en charge','Partiel','7, 9','La comparaison sur douze points synthétiques est explicitée. Détailler l’instrumentation et le relevé en laboratoire.'],
['C · 5','125–128','Bilan, wattmètres et rendement','Partiel','5, 12–13, 54','Le bilan calculé est vérifiable. Le montage des deux wattmètres et la distinction entre valeurs mesurées et calculées restent à développer.'],
['C · 6.1','128–131','Démarrage par rhéostat rotorique','Absent','—','L’effet de R′₂ à l’équilibre ne décrit pas la succession des résistances de démarrage dans un rotor bobiné.'],
['C · 6.2','131–132','Résistance statorique et étoile-triangle','Absent','—','L’essai en étoile et la loi V/f sont des situations différentes. Comparer les rapports de courant de ligne, de phase et de couple.'],
['C · 7.1','132–133','Freinage par inversion de phases','Absent','—','Le changement de consigne en FOC page 26 ne reproduit pas la permutation de deux phases du réseau.'],
['C · 7.2','133–135','Freinage en génératrice','Partiel','5, 26, 38–42, 52','Le transit signé et le seuil de retour net sont étudiés. La décomposition graphique en génératrice reste à construire.']]
ref=sheet('Cours MAS','Prof. Kamel Boughrara  /  AC Electrical Machines',
      'ENP Alger · Vérification des parties asynchrones A, B et C du document original. Les deux colonnes de pages se réfèrent à des documents distincts. Les statuts portent sur le rapport initial et excluent les compléments de ce classeur. Cliquer sur la page du cours pour ouvrir la source.',
      ['Section','Cours · PDF','Objet du cours','Rapport','Rapport · folio','Analyse et complément nécessaire'],[15,14,35,15,19,71],topics)
for i,r in enumerate(topics,4):
    ref.write_url(i,1,source+'#page='+r[1].split('–')[0],string=r[1])
supp=[
['B · 2','Cercle pour R₁ = 0','I₁ − I₀ = Vg/(R′₂ + jXg). Poser u = Re(I₁ − I₀), v = −Im(I₁ − I₀). On obtient u² + v² = (V/X)v.','Centre relatif (0, V/2X). Rayon V/2X = 28,75 A. Le centre absolu est décalé par le courant à vide.'],
['B · 4','Positions limites TD5','Dans les axes (Re I₁, −Im I₁), M₀ a pour coordonnées 1 A et 5 A. Pour M∞, on trouve 1 A et 62,5 A. À g = 1, Mc = (24, 51) A.','M∞ est une limite mathématique. À vide réel, le frottement exige un faible glissement positif.'],
['B · 7','Tension et résistance','À g et f fixés, Cₑ varie avec V² pour des impédances constantes. Pour R₁ nul, g critique = R′₂/X.','À 80 % de la tension, le couple vaut 64 % du couple initial. Doubler R′₂ à X constant déplace le maximum du TD5 de g = 0,5 à 1.'],
['C · 3','Report du rotor bloqué','Pour k = Vnom/Vessai, courant nominal extrapolé k Iessai et puissance extrapolée k² Pessai à fréquence fixe.','Hypothèse linéaire à température constante. Saturation et effet de peau peuvent fausser ce report.'],
['C · 5','Deux wattmètres','Réseau triphasé équilibré sinusoïdal, trois fils. P = W₁ + W₂ et Q = √3 (W₁ − W₂) avec le repérage du cours. S = √(P² + Q²).','Conserver le signe des lectures. Intervertir les appareils inverse la convention de Q. Pour le TD5 au synchronisme, P = 690 W et Q = 3 450 var.'],
['C · 6.1','Rhéostat rotorique','Dans le modèle ramené, pour maximiser le couple de départ, choisir R′₂ + R′ext = √(Rₜ² + (Xₜ + X)²), si une résistance positive convient.','Le modèle TD5 donnerait 2 Ω supplémentaires par phase ramenés au stator. Seul un rotor à circuit accessible permet cette intervention externe.'],
['C · 6.2','Étoile-triangle','Pour le même moteur destiné au triangle, à tension composée et impédance par phase identiques, VY/VΔ = 1/√3 et Iphase,Y/Iphase,Δ = 1/√3.','Iligne,Y/Iligne,Δ = 1/3 et CY/CΔ = 1/3. Le rapport de phase ne doit pas être appliqué au courant de ligne.'],
['C · 7.1','Contre-courant','Après permutation de deux phases, la vitesse du champ change de signe. À vitesse rotorique instantanée inchangée, g′ = 2 − g.','Si g = 0,04 alors g′ = 1,96. La perte rotorique g′Pδ dépasse Pδ. Le réseau et la charge mécanique alimentent ensemble cette dissipation.'],
['C · 7.2','Génératrice','Pour g < 0, Pδ < 0 et gPδ > 0. Il faut encore compenser les pertes statoriques et les pertes fer pour restituer au réseau.','Au point g = −0,005, le TD5 absorbe 293 W. À −0,05, il restitue environ 3,24 kW aux bornes. La charge du pack dépend ensuite du pont et des limites du système.']]
sheet('Compléments','Lectures complémentaires pour la soutenance',
      'Relations analytiques établies pour la vérification. Ces calculs ne décrivent pas des commandes supplémentaires de l’application. Les hypothèses du TD5 sont précisées dans Cercle TD5.',
      ['Cours','Thème','Relation et hypothèses','Interprétation ou vérification'],[13,28,65,64],supp)

index.hide_gridlines(2)
index.set_column('A:A',24)
index.set_column('B:B',27)
index.set_column('C:C',83)
index.merge_range('A1:C1','EV-LAB    /    Vérification du rapport académique',title)
index.set_row(0,43)
index.merge_range('A2:C2','Édition française de 70 pages   ·   Logiciel 8cd76d0   ·   ENP Alger   /   ME3',note)
index.set_row(1,28)
index.set_landscape()
index.fit_to_pages(1,1)
index.print_area("A1:C16")
index.write_row(3,0,['Ouvrir','Étendue','Conclusion et mode de lecture'],header)
index.set_row(3,25)
summary=[
('Cours MAS','Pages 82–135','Le cours original du Pr Kamel Boughrara a été consulté. Le rapport traite surtout le modèle et les applications de traction. Les constructions du cercle, les démarreurs classiques et le contre-courant demandent un complément.'),
('56 leçons','47 traitées · 9 partielles','Les sept modules pédagogiques incluent aussi des sujets hors polycopié. Cette classification qualitative porte sur les lois embarquées. Elle ne mesure pas un taux de couverture universitaire.'),
('Application','87 entrées','Inventaire technique par domaine. Lien entre le rapport, le code et les fichiers de test. Les 103 fichiers du paquet sont recensés dans appendices/inventaire_sources.csv.'),
('Tableaux','21 numérotés','Relevé des objets, des colonnes et des folios. La première page de l’étude est la page physique 9 du fichier PDF.'),
('Symboles','72 lignes','Glossaire embarqué, organisé par domaine. La nomenclature initiale du rapport est sélective.'),
('Conventions','25 entrées','Passage de la notation du cours à celle du logiciel. Sélection de termes avancés et symboles ambigus.'),
('Compléments','9 explications','Dérivations, exemples et précautions pour expliquer les écarts pendant la soutenance.'),
('Cercle TD5','7 points repères','Diagramme analytique indépendant. Les points de fonctionnement, les limites électriques et la convention graphique sont précisés.'),
('Calcul MAS',f'{len(rows)} glissements','Vérifications du courant, du facteur de puissance signé, de la puissance absorbée, du couple et de la vitesse. Comparaison au noyau pour −1 ≤ g ≤ 2.')]
for i,(name,scope,desc) in enumerate(summary,4):
    index.set_row(i,55)
    index.write_url(i,0,"internal:'"+name+"'!A1",string=name)
    index.write(i,1,scope,body[i%2])
    index.write(i,2,desc,body[i%2])
index.merge_range('A15:C15','',note)
index.write_url('A15',source,string='Source primaire · Pr Kamel Boughrara, AC Electrical Machines, École Nationale Polytechnique, Alger. Accès Google Drive.')
index.set_row(14,28)
index.merge_range('A16:C16','Le classeur sépare le contenu du rapport de ses compléments. Les chapitres sur la machine synchrone, pages 28 à 81, dépassent le périmètre de la traction asynchrone étudiée. Aucune validation expérimentale supplémentaire.',note)
index.set_row(15,45)
index.activate()
wb.close()
print(len(entries),len(gloss),len(tables),len(rows),max(abs(err)),Counter(r[3] for r in topics))


# Fiche autonome. Les polices sont celles de la recette éditoriale initiale.
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
if not Path('/tmp/Inter-Light.ttf').exists():
    print('Classeur généré. Pour la fiche PDF, installer les polices selon le README des annexes.')
    raise SystemExit
for fn,face in [('corps','Inter-Light'),('titre','InterDisplay-Light'),('note','Inter-Regular')]:
    pdfmetrics.registerFont(TTFont(fn,'/tmp/'+face+'.ttf'))
doc=canvas.Canvas(str(D/'EV_LAB_Verification_cours_MAS.pdf'), pagesize=A4)
doc.setTitle('EV-LAB TRACTION · Vérification pédagogique et diagramme du cercle')
W,H=A4
ink='#172E43';blue='#15588E';grey='#526779';orange='#A64016'
def line(x0,y0,x1,y1,color='#A9BDCA',width=.45):
    doc.setLineWidth(width);doc.setStrokeColor(color)
    doc.line(x0,H-y0,x1,H-y1)
def txt(x,y,s,sz=10,c=ink,f='corps'):
    doc.setFillColor(c);doc.setFont(f,sz);doc.drawString(x,H-y,s)
def para(x,y,s,w=488,sz=10.4,c=ink,f='corps',step=14.4):
    for row in simpleSplit(s,f,sz,w):
        txt(x,y,row,sz,c,f);y+=step
    return y
def begin(n,t):
    txt(53,39,'E V - L A B   T R A C T I O N',8,ink,'note')
    txt(369,39,'ME3     /     VÉRIFICATION DU RAPPORT',8,blue,'note')
    line(53,47,542,47,ink)
    txt(53,95,t,27,ink,'titre')
    txt(53,804,'ENP ALGER     /     RÉVISION 8cd76d0     /     ANNEXE DE LECTURE',7.7,grey,'note')
    txt(515,804,f'{n} / 3',8,blue)
begin(1,'Le rapport face au cours de ME3')
yy=para(53,126,'La comparaison porte sur les pages 82 à 135 du cours AC Electrical Machines du Pr Kamel Boughrara et sur le rapport français de 70 pages. Le chapitre B sur la construction graphique présente le plus grand écart. Les pages du cours et les folios imprimés du rapport sont indiqués séparément.')
txt(53,yy+14,'Trois blocs à distinguer',17,blue,'titre')
yy+=39
for label,ref,desc in [
 ('A   /   Modèle de la machine','Cours 82–99    ·    Rapport 4–6, 12–13, 20, 28–30, 36',
 'Du glissement au couple, les relations en régime établi sont exploitables. Le raisonnement passe rapidement du champ au schéma par phase. Il reste à établir les grandeurs ramenées à partir des enroulements et à comparer les rotors ouvert, bobiné en court-circuit et à cage.'),
 ('B   /   Diagramme du cercle','Cours 99–120    ·    Rapport 5–6, 10–13',
 'Le rapport calcule directement les caractéristiques. Le tracé du cercle, les axes des puissances, les points particuliers et la construction UTE sont absents. La page suivante ajoute un cercle analytique pour la machine TD5. La construction à partir des essais reste à développer.'),
 ('C   /   Essais et régimes de transition','Cours 120–135    ·    Rapport 7–9, 26, 38–42, 52',
 'Le rapport explique les essais et le retour d’énergie en génératrice. Il manque le montage des deux wattmètres, les paliers du rhéostat, la réduction de tension au départ et le freinage par permutation de phases. Un ordre de vitesse négatif en commande vectorielle produit une autre séquence.')]:
    txt(53,yy,label,12,ink,'note')
    txt(53,yy+16,ref,9,blue,'note')
    yy=para(53,yy+34,desc)+17
txt(53,yy,'Ce que révèlent les inventaires',17,blue,'titre')
yy=para(53,yy+22,'Sur 56 leçons intégrées, 47 présentent le principe et son exploitation dans le rapport, 9 demandent des précisions. Cette grille de lecture inclut la thermique, le véhicule et l’optimisation. Elle ne mesure donc pas la proportion du cours universitaire couverte.')+6
yy=para(53,yy,'Les 87 entrées techniques renvoient aux modules et à leurs tests. Les 21 tableaux numérotés ont été rapprochés du texte source. Le classeur reprend les 72 lignes du glossaire et précise 25 correspondances et termes. Les parties consacrées aux machines synchrones sortent du périmètre.')+14
assert yy<742,yy
txt(53,754,'Source primaire    /    K. Boughrara, AC Electrical Machines, ENP Alger, parties MAS A, B et C.',9,blue,'note')
doc.linkURL(source,(53,H-761,535,H-742))
txt(53,771,'Les folios du rapport commencent après la couverture et les sept pages liminaires.',8.7,grey)
doc.showPage()
begin(2,'Le cercle des courants du TD5')
para(53,124,'Le calcul fixe la fréquence à 50 Hz et la tension simple à 230 V efficaces. Avec deux paires de pôles, le champ tourne à 1 500 tr/min. On prend R₁ = 0, R′₂ = 2 Ω, X = 4 Ω, Rf = 230 Ω et Xm = 46 Ω. Le courant est compté positif vers la machine.')
txt(84,190,'I₁ = 1 − j5 + 230 g / (2 + j4g)       et       (x − 1)² + (y − 33,75)² = 28,75²',12,blue,'note')
para(53,216,'Le courant à vide décale le centre du cercle. Si u = x − 1 et v = y − 5, les composantes rotoriques vérifient u² + v² = (230 / 4) v. Compléter le carré en v donne la seconde égalité, en A².')
def xy(u,v):return 209+4.65*u,574-4.65*v
for k in range(-30,31,10):
    line(*xy(k,0),*xy(k,65),'#DCE6EC')
    txt(xy(k,0)[0]-5,587,str(k),8)
for k in range(0,61,10):
    line(*xy(-32,k),*xy(32,k),'#DCE6EC')
    txt(45,xy(0,k)[1]+3,str(k),8)
txt(55,260,'y = −Im I₁ (A)',9,grey);txt(297,603,'x = Re I₁ (A)',9,grey)
doc.setStrokeColor('#9EB4C2');doc.setDash(2,3)
cx,cy=xy(1,33.75)
doc.circle(cx,H-cy,28.75*4.65,fill=0)
doc.setDash()
for a,b,col in [(-1,0,blue),(0,1,'#078571'),(1,2,orange)]:
    for j in np.where((slip[:-1]>=a)&(slip[1:]<=b))[0]:
        line(*xy(x[j],y[j]),*xy(x[j+1],y[j+1]),col,2.15)
for v,label,dx,dy in [(0,'M₀',-9,16),(.5,'Cmax',-33,-3),(1,'Mc',-26,4),(-.05,'G',-12,-7)]:
    j=list(slip).index(v)
    xx,yy=xy(x[j],y[j]);doc.setFillColor(ink);doc.circle(xx,H-yy,2.5,stroke=0,fill=1)
    txt(xx+dx,yy+dy,label,9,ink,'note')
yy=280
for tag,c,desc in [('g < 0',blue,'Couple négatif. Au point G, g = −0,05 et P₁ = −3,24 kW. La restitution nette dépend des pertes.'),
('0 ≤ g ≤ 1','#078571','M₀ indique le synchronisme. Cmax vaut 126,29 N·m à g = 0,5. Au point bloqué Mc, le couple vaut 101,03 N·m.'),
('g > 1',orange,'Le rotor tourne à l’opposé du champ. Les pertes cuivre au rotor dépassent la puissance transmise par l’entrefer.')]:
    txt(377,yy,tag,11,c,'note')
    yy=para(377,yy+16,desc,162,9.4,step=13)+19
txt(53,628,'Portée de la vérification',16,blue,'titre')
yy=para(53,651,'Sur 302 valeurs de g entre −1 et 2, les courants, le facteur de puissance signé, le couple, la puissance et la vitesse concordent avec le noyau. L’écart radial maximal est inférieur à 10⁻¹⁰ A. La portion en pointillé complète le lieu théorique au-delà de la plage balayée.')+6
yy=para(53,yy,'Le point M₀ absorbe 690 W de pertes fer malgré un couple nul. À vide réel, il faudrait de plus compenser les frottements. Ce tracé analytique complète la lecture du cours. Il ne reproduit ni la construction UTE sur essais ni une fonction graphique existante du logiciel.')
assert yy<789,yy
doc.showPage()
begin(3,'Neuf points à défendre à l’oral')
yy=para(53,127,'Les lignes suivantes complètent le rapport par des calculs stationnaires ou des précautions de mesure. Les références renvoient aux sections du cours. Les montages de démarrage ne sont pas simulés comme des séquences de commutation dans l’application.')+12
for sec,lab,relation,note2 in supp:
    line(53,yy-4,542,yy-4)
    txt(53,yy+10,sec,9,blue,'note')
    para(108,yy+10,lab,112,10.1,ink,'note',13)
    yy=para(225,yy+9,relation+' '+note2,316,9.2,ink,'corps',11.5)+8
print('Fin des notices',yy)
assert yy<787,yy
doc.showPage()
doc.save()
