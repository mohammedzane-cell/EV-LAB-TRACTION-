# EV-LAB TRACTION — Guide d’utilisation

Mini-projet ME3 · Machines électriques · École Nationale Polytechnique, Alger

## 0. Démarrage et session

[Démarrage Windows](DEMARRAGE.md) · [Contrôles et limites](VERIFICATION.md)

![Vue d’ensemble avec accès aux studios](images/unified/apres/accueil.png)

**Essentiel** privilégie le paramètre principal de chaque étude. **Expert** ouvre les sections avancées. Utilisez l’étoile pour marquer une destination. **Reprendre** ouvre le dernier espace mémorisé à la fermeture. Seuls les réglages de présentation et les destinations sont conservés entre deux lancements.

**Machine asynchrone** donne directement accès au diagramme du cercle et à la méthode UTE. **Études ME3** réunit le démarrage, le rhéostat, le freinage, les influences et le TP3. La liste au-dessus du cercle permet d’examiner la construction, les caractéristiques, la comparaison et les données pour le même glissement.

L’application démarre sur la courbe du moteur TD5 Ex 1. Dans la liste sous la courbe, choisissez le démarrage, le couple maximal ou le synchronisme. **Identifier le moteur** ouvre les essais de la machine. Pour tester une autre machine, chargez la démo puis choisissez **Identifier**. Vérifiez la résistance statorique avant une étude d’échauffement. Elle est nulle dans le cas TD5 initial.

- [Installation depuis les sources](../README.md#install) avec Python 3.12. Lancez `python -m evlab` dans l’environnement actif. L’auto-test `python -m evlab --smoke build/smoke` écrit son journal et les exports.
- Une distribution Windows construite selon la procédure de qualification se lance par `EVLab.exe`. Le dossier portable permet de travailler hors ligne. Voir les limites de qualification de la 3D et de FEMM dans la note de vérification.
- Les fichiers de démo et les archives se trouvent dans `data/` ou dans les données installées. Pour travailler avec une copie complète, définissez `EVLAB_DATA`. Les cycles officiels optionnels sont `wltc_class1.csv` et `wltc_class3.csv`.
- Le bouton de version en bas à droite indique l’environnement Qt, la disponibilité de FEMM et le nombre d’archives détectées. La détection seule ne confirme pas une résolution.

**Navigation au clavier**

| Commande | Action |
|---|---|
| Ctrl+0 | Revenir à la session, à ses derniers cycles et aux synthèses des essais locaux |
| Ctrl+1 à Ctrl+9 | Ouvrir les neuf espaces numérotés |
| Ctrl+K | Chercher un espace, un cours, une expérience ou un export. Utiliser les flèches puis Entrée |
| Alt+← / Alt+→ | Parcourir les destinations visitées |
| Ctrl+Maj+D | Étudier le diagramme du cercle |
| Ctrl+Maj+E | Modifier une copie de la machine dans le schéma équivalent |
| Ctrl+Alt+P | Masquer ou afficher les réglages des espaces à panneau latéral |
| Ctrl+Maj+F | Ouvrir le Studio FOC |
| Ctrl+Maj+P | Ouvrir l’onduleur MLI |
| Ctrl+Maj+M | Ouvrir le Studio FEMM |
| F1 | Lire le cours associé à l’espace |
| F11 | Passer en plein écran ou rétablir la fenêtre |

La barre défile par domaine. Elle se réduit à ses icônes sous 1320 pixels logiques. Le chevron en bas conserve votre choix pendant les redimensionnements. Le moteur affiché en haut est celui de la session. Les trois studios conservent leurs paramètres locaux lors des changements de page. Si la source a changé, **Reprendre la session…** demande confirmation avant de remplacer l’étude. Exportez d’abord les résultats utiles. Les fenêtres ouvertes depuis Rendement, Bobinage et Labo 3D restent des expériences distinctes.

**Lire une courbe.** La croix des graphiques standards indique la position du curseur et les points calculés voisins. La molette zoome et le glisser déplace la vue. Un double-clic ou Ctrl+Entrée sur le graphique actif ouvre l’inspection. Décochez les séries nommées à masquer et revenez avec Échap. Le menu **Affichage** permet d’agrandir les axes des graphiques pyqtgraph. Le clic droit donne accès aux exports disponibles.

### Observer un asservissement

1. Ouvrez le Studio FOC. La première simulation applique un échelon de charge. Dans **Événements**, choisissez **Charge**. Suivez la vitesse mesurée sur le modèle, la consigne et le couple.
2. Sélectionnez **PI d / q** puis **Park / Clarke**. La liste **4 courbes** permet aussi d’isoler une courbe ou de choisir **Vecteurs αβ / dq**. Les deux vues utilisent le même instant. Le courant et le flux ont des échelles distinctes. Le cercle en tirets donne la limite de courant.
3. Déplacez le curseur avec les flèches. Comparez les composantes de courant et le couple signé. L’axe d suit l’estimation du flux. À flux faible, son orientation est maintenue. Le flux représenté en orange provient du modèle moteur.
4. Choisissez **Inversion**, lancez **Simuler** et cherchez **Retour DC**. La source idéale absorbe la puissance négative. Les limites du pack s’étudient séparément dans le véhicule. **MLI** montre une période pour la commande de tension sélectionnée. **CSV** exporte la dernière trajectoire calculée avec ses réglages.

![Inspection des deux repères et de la machine analytique](reports/academic-engineering-report/FINAL/figures/professional_vectors.png)

### Suivre une sonde dans l’entrefer

Choisissez **Studio FEMM → Entrefer FEM**. Modifiez **Point** puis **Image**. La sonde suit le même indice angulaire. Le texte distingue les images résolues et celles déduites par symétrie. **Comparer…** fixe A pour lire l’écart avec B. Une grille incompatible empêche la soustraction. **Panneau** libère de la place et **Labo 3D** affiche la coupe liée. Les archives fournissent des valeurs sur le cercle médian. La matière dessinée autour reste illustrative.

**Calcul statique** ouvre la fenêtre de calcul intégrée et les cartes disponibles. Pour transférer une modification géométrique, utilisez **Appliquer au calcul statique** dans Conception. Une nouvelle géométrie ne modifie jamais une archive.

Les captures des sections historiques ci-dessous présentent également les dispositions antérieures des espaces numérotés. Les éditeurs français utilisent la virgule décimale. Certaines lectures scientifiques et les fichiers numériques conservent le point.

**Menu Fichier** : *Exporter PDF…* (rapport A4 de 2 à 3 pages, sections 1 à 6,
encadré des hypothèses, pied de page listant les valeurs démo) et *Exporter
Excel…* (une feuille par module, tableaux bruts en unités SI). Les résultats non
encore calculés sont calculés pour l'export ; l'optimisation est notée « non
calculée » tant qu'elle n'a pas été lancée. *Exporter le cours en PDF…* écrit le cours
de l'onglet 8 (voir la section 8).

**Aide et cours** : chaque espace 1 à 7 porte, dans la barre latérale, un bouton **?** qui ouvre sa page du cours
(onglet 8) ; **F1** fait de même pour l'onglet affiché. Menu **Aide** : *Cours*
(introduction) et *Cours de l'onglet affiché* (F1).

**Menu Affichage** : *Thème sombre* (« Studio graphite », par défaut) ou *Thème clair*
(« Studio clair ») ; le choix est appliqué tout de suite et retenu au prochain démarrage.
Les captures de ce guide sont en graphite ; la même série en thème clair est dans
`docs/images/clair/`. Les pastilles ambre
signalent les valeurs démo (le survol liste lesquelles), les pastilles rouges
une alerte (« R1 ≈ 0 … »). Le rapport PDF est toujours en thème clair.

---

## 1. Identification

![Capture — onglet 1](reports/academic-engineering-report/FINAL/figures/01_identification.png)

*Après « Charger la démo » et « Comparer les deux ».*

**But** : obtenir le schéma équivalent en Γ (Rf, Xm, X, R'2, R1, p_méc) à partir
des essais TP3 / TD5.

**Entrées**
- *Machine* : tension simple, fréquence, paires de pôles, R1 (DC) et sa
  température, schéma (« TP3 (R1 en tête) » ou « Bornes »). La vitesse nominale
  est lue dans le fichier (plaque signalétique), elle n'est pas saisie.
- *Essais (CSV)* : fichier d'essais (DC, à vide, rotor bloqué) et fichier de
  points en charge, chacun avec *Charger…* et *Aperçu*. Le bouton
  *Charger la démo (TD5 Ex 1, bruit 2,5 %)* charge les deux fichiers démo.
- *Méthode* : Formules classiques, Optimisation (scipy), Comparer les deux.

**Action** : *Identifier*. Le moteur obtenu est publié pour les onglets 2 à 7
(le résultat de l'optimisation s'il existe, sinon celui des formules classiques).

**Sorties** : quatre courbes, couple–vitesse | couple–glissement en haut et
courant–vitesse | courant–glissement en bas (modèle et points d'essai sur les quatre,
C_max et g_c sur couple–glissement, légende commune en tête), tableau Référence / Formules classiques / Optimisation avec l'écart en %
(l'infobulle donne l'intervalle de confiance à 95 % de l'optimisation).

**À vérifier** : les formules classiques sous-estiment R'2 (rotor bloqué : la
branche magnétisante est négligée, hypothèse A9) ; l'optimisation retrouve la
référence à quelques % près. Un avertissement « paramètres mal séparés » apparaît
si deux paramètres sont trop corrélés (|ρ| > 0,95).

---

## 2. Enveloppe

![Capture — onglet 2](reports/academic-engineering-report/FINAL/figures/02_enveloppe.png)

*Enveloppe du moteur identifié, trois zones.*

![Capture — onglet 2 après chargement du design optimal](images/02b_enveloppe_design.png)

*Après « Charger ce design dans tous les onglets » (onglet 7) : boost 4,3 V, avertissement de flux d'entrefer E/f = 1,07 × En/fn (circuit magnétique linéaire, A33).*

**But** : enveloppe couple–vitesse du moteur sous loi V/f puis défluxage.

**Entrées** (*Variateur*, valeurs démo, A16) : courant max, boost basse vitesse,
marge par rapport au décrochage, fréquence max. Le cadre *Moteur (onglet 1)*
rappelle le moteur utilisé.

**Action** : recalcul automatique à chaque changement (ou *Calculer l'enveloppe*).

**Sorties** : quatre tuiles (vitesse de base, fin de puissance constante, P max,
couple à vitesse max) ; courbes couple et puissance avec les trois zones
(couple constant, puissance constante, limitée par le décrochage).

**À vérifier** : la vitesse de base est voisine de la vitesse nominale ; au-delà,
la puissance reste à peu près constante puis décroît quand le décrochage limite.

**Caractéristiques et sensibilités** (sous les courbes) : couple et courant de
démarrage, glissement et couple de décrochage (Thévenin exact), vitesse de
synchronisme, à Vn et fn, calculés sur le moteur de l'onglet 1. Le tableau
*Sensibilités* donne S = (∂y/∂p)·(p/y) : « 1 % de plus sur p change y de S % ».
Sur le moteur TD5 (R1 = 0) : S(C max, X) = −1, S(g_c, R'2) = 1,
S(C dém, R'2) = 0,6, S(C dém, X) = −1,6.

---

## 3. Rendement

![Capture — onglet 3](reports/academic-engineering-report/FINAL/figures/03_rendement.png)

*Carte de rendement avec les points du cycle.*

**But** : carte de rendement η(C, n) à partir des pertes du circuit.

**Entrées** (*Pertes*) : pertes mécaniques de l'essai à vide (case à cocher),
pertes onduleur (démo, fixe + proportionnelle), exposant β du fer (Steinmetz,
A19), température du bobinage (correction de R1), part des frottements (A20).
*Grille et affichage* : nombre de points en couple et en vitesse, affichage des
points du cycle.

**Action** : *Calculer la carte* ; *Exporter PNG*.

**Sorties** : courbes de niveau du rendement (en %), enveloppe en couple à
l'arbre, point de meilleur rendement, points du cycle de l'onglet 4.

**À vérifier** : à 50 Hz la carte redonne exactement le rendement du circuit ; le
rendement chute à faible couple (pertes fer et onduleur fixes).

**Modèle d'onduleur** (cadre *Pertes*) : « linéaire P₀ + k·P (A21) » par défaut,
ou « moyen IGBT/diode (A35) » : pertes de conduction et de commutation d'un
module IGBT 1200 V / 50 A typique (démo), avec la tension du bus continu V_dc et
la fréquence de découpage. Ce modèle limite aussi la tension : en MLI vectorielle
V_ph ≤ V_dc/√6 (244,9 V pour 600 V) ; les points qui demandent plus sont hors carte.

---

## 4. Véhicule & WLTC

![Capture — onglet 4](reports/academic-engineering-report/FINAL/figures/04_vehicule.png)

*Cycle démo simulé, classe WLTC 1.*

**But** : véhicule dimensionné pour ce moteur, consommation sur cycle.

**Entrées** (*Véhicule (quadricycle léger, démo)*, A22) : masse, Cx·S, Crr, rayon
de roue, rendement de transmission, auxiliaires, pente, rapport G (*Proposer*
calcule le rapport qui garde tout le cycle dans l'enveloppe) ; *Freinage
récupératif*. *Classe WLTC et cycle* : classe déduite du rapport puissance/masse
(≤ 22 W/kg → classe 1, ≤ 34 W/kg → 2, au-delà → 3), *Cycle de la classe* ou
*Charger un cycle CSV…*.

**Action** : *Simuler le cycle*.

**Sorties** : tuiles distance, énergie batterie, consommation (Wh/km), énergie
récupérée (%) ; courbes vitesse et puissance batterie ; avertissement rouge si
un point du cycle sort de l'enveloppe.

**À vérifier** : sans les fichiers WLTC officiels, l'onglet utilise le cycle
urbain synthétique `cycle_demo.csv` et l'indique (démo, A25).

**Batterie** (cadre *Batterie (pack, démo A34)*) : nombre de cellules en série,
capacité (Ah), SOC initial. Le pack (cellule NMC démo : OCV(SOC), 3 mΩ, 5C en
décharge, 2C en charge, fenêtre 5–95 %) suit la puissance batterie du cycle : page
*Batterie* (SOC au cours du temps) et ligne de résultats (SOC début → fin, énergie
prise aux cellules, pertes du pack, récupération refusée, puissance non fournie).
Une limite n'est jamais appliquée en silence : ce qui est refusé est chiffré.

---

## 5. Thermique

![Capture — onglet 5](reports/academic-engineering-report/FINAL/figures/05_thermique.png)

*Dix cycles enchaînés, classe F.*

**But** : échauffement du bobinage sur cycles enchaînés et durée de vie de
l'isolation.

**Entrées** (*Réseau thermique (démo)*, A26) : capacité du bobinage, capacité
fer/carcasse, résistances bobinage → fer et carcasse → air, température
ambiante (les deux constantes de temps sont affichées). *Essai* : classe
d'isolation, nombre de cycles enchaînés, intégrateur (Euler implicite ou RK45).

**Action** : *Calculer les températures*.

**Sorties** : T(t) du bobinage et de la carcasse avec la limite de classe ;
tuiles T max bobinage, T moyenne (dernier cycle), marge à la classe, durée de vie
de l'isolation (ordre de grandeur, règle des 10 K, A28).

**À vérifier** : les pertes cuivre sont recalculées avec R1(T) ; la durée de vie
n'est qu'un ordre de grandeur loin de la température de classe.

---

## 6. Bobinage

![Capture — onglet 6](reports/academic-engineering-report/FINAL/figures/06_bobinage.png)

![Capture — animation FEM](reports/academic-engineering-report/FINAL/figures/06b_fem.png)

*36 encoches, 4 pôles, pas y = 7 ; en dessous, la fenêtre « Animation FEM » (résultats pré-calculés, acier M-19, 7,07 A crête).*

**But** : bobinage triphasé double couche, facteurs, FMM, champ tournant, f.é.m.

**Entrées** : encoches Z, pôles 2p, phases m, pas y en nombre entier d'encoches
(un pas « 5/6 » est refusé pour 36 encoches / 4 pôles, avec les deux pas entiers
les plus proches) ; *Force électromotrice* : spires par bobine, fréquence, flux
par pôle.

**Sorties** : tableau des encoches (couches haute et basse), facteurs de
bobinage kd, kp, kw (y = τ et y choisi), spectre de la FMM d'une phase, f.é.m.
E = 4,44·f·N·kw1·Φ, FMM d'entrefer tournante animée (*▶ Lecture*, curseur de
vitesse).

**Animation FEM (FEMM)** : *Ouvrir l'animation FEM…*. Avec pyfemm et FEMM 4.2,
*Calculer avec FEMM* résout le stator (géométrie démo, A32) ; sinon la fenêtre
rejoue les « résultats FEM pré-calculés ». Les courants sont des valeurs
**crête** (« 7,07 A crête (5,00 A eff) ») ; par défaut I_µ = V/Xm du moteur de
l'onglet 1. Rotor lisse sans barres = état magnétisant (à vide) : un courant élevé
est une surexcitation, pas un point en charge.

**À vérifier** : y = 9 → kw1 = 0,9598 ; y = 7 → kw1 = 0,9019, kw5 = −0,0378,
kw7 = −0,1359.

---

## 7. Optimisation

![Capture — onglet 7](reports/academic-engineering-report/FINAL/figures/07_optimisation.png)

*Démo rapide (3 points × 300 évaluations), point de consommation minimale sélectionné.*

**But** : choisir rapport G, boost V/f, marge de défluxage et rebobinage k_N pour
minimiser la consommation et le temps 0–50 km/h, sur les modèles testés.

**Entrées** : *Bornes des variables* (min = max fixe la variable ; k_N multiplie
les spires à section de cuivre constante : toutes les impédances × k_N²).
*Budget (évolution différentielle)* : points de Pareto, population, évaluations
par point (1500 par défaut, quel que soit le nombre de variables libres),
processus, graine.

**Contraintes** : tout le cycle dans l'enveloppe, T max bobinage ≤ classe − 20 K,
courant ≤ limite de l'onduleur, 50 km/h atteignable.

**Action** : *Lancer l'optimisation* (progression, *Annuler*). Cliquer un point du
front le sélectionne ; *Charger ce design dans tous les onglets* charge le moteur
rebobiné, la loi V/f (onglet 2) et le rapport G (onglet 4), et tous les onglets se
recalculent.

**Sorties** : front de Pareto consommation vs 0–50 km/h avec la base et toutes
les évaluations admissibles ; tableau *Base vs design sélectionné* avec le gain
en % par indicateur (écart de température en K). La capture est une démo rapide
(3 points × 300 évaluations) ; le calcul complet utilise 1500 évaluations par point.

---

## 8. Cours

![Capture — onglet 8, thème graphite](images/unified/apres/cours_sombre.png)

![Capture — onglet 8, thème clair](images/08_cours_clair.png)

*Bouton « ? » de l'onglet 1 : page « 1 · Identification », loi « Rotor bloqué : inversion
exacte du schéma » ; en haut thème graphite (par défaut), en bas thème clair.*

**But** : énoncer et expliquer chaque loi que l'application utilise, onglet par onglet,
dans la notation du cours du Pr Boughrara (R_s, R_μ, X_μ, l_s'ω_s, R_r', I_s, I_r', g).
L'onglet n'ajoute aucun calcul : il explique ceux des onglets 1 à 7.

**Pages** : introduction, une page par onglet 1 à 7, puis *Hypothèses et limites*,
*Glossaire des symboles*, *Notation : cours ↔ application* (R_s ↔ R1, R_μ ↔ Rf, …),
*Validation* et *Bibliographie*.

**Plan d'une page d'onglet** : *Ce que fait cet onglet* ; *Lois et explications*, groupées
par thème (onglet 1 : Essais · Schéma équivalent · Couple et puissances · Ajustement par
moindres carrés), chaque loi avec son équation, le tableau de ses symboles, une
explication, « Ce que ça montre », la fonction du code qui la calcule (« Dans
l'application »), un **Exemple** et la référence au cours (« Cours Pr Boughrara, MAS A
§5.2, p. 94 », ou « hors cours ») ; *Hypothèses* ; *Avec votre moteur* ; trois questions
(*Voir la réponse* / *Masquer la réponse*) ; un lien vers l'onglet.

**Les nombres** : tous sont calculés par l'application. Chaque exemple dit sur quelles
données il est calculé : « moteur de référence, sans bruit » ou « fichiers démo bruités
(R1 = 0,40 Ω) ». *Avec votre moteur* donne les valeurs du moteur utilisé par la chaîne
en ce moment (« moteur de référence » tant qu'aucun moteur n'est identifié) et se met à
jour à chaque identification ou chargement d'un design.

**Navigation** : la table des matières (à gauche) ouvre une page, une section ou un groupe
de lois. La recherche ignore les accents et les majuscules (« decrochage » trouve
« décrochage ») : elle garde les pages qui contiennent tous les mots et surligne les
occurrences. Les liens « Ouvrir l'onglet » changent d'onglet.

**Export** : *Fichier → Exporter le cours en PDF…* écrit tout le cours (page de titre,
sommaire, une page par feuille, réponses imprimées sous les questions), toujours en thème
clair, nom proposé `cours_EV-Traction_Lab.pdf`.

**À vérifier** : page 1, l'inversion exacte donne R_r' = 1,77 Ω sur les fichiers démo
bruités et 2,000 Ω sur les mêmes fichiers sans bruit : l'écart vient du bruit, pas de la
méthode.

---

## 9. Labo 3D

Dans **Inspection**, choisissez une pièce avec les flèches et Entrée. **Isoler le groupe** affiche son sous-ensemble, puis restitue vos choix de visibilité quand vous décochez la case. **Orthographique** enlève l’effet de perspective. Le panneau de sélection et les données du cycle restent disponibles sans rendu 3D.

![Batterie sélectionnée sous la carrosserie transparente](images/professional_vehicle.png)

![Capture — onglet 9, moteur en coupe](images/unified/apres/machine.png)

*Moteur en coupe pendant la lecture du cycle (phases A, B, C en rouge, jaune, bleu).*

![Capture — onglet 9, chaîne de traction](images/unified/apres/drive.png)

*Chaîne de traction en traction : marqueurs cyan de la batterie vers les roues.*

**But** : voir le moteur et la chaîne de traction en 3D, animés par le cycle simulé.

**Scènes** : *Moteur asynchrone* ou *Chaîne de traction du véhicule*. La géométrie est
**illustrative** (pastille « géométrie illustrative », A37) : Z, 2p, le pas y et la phase de
chaque côté de bobine viennent de l'onglet 6 ; le rayon de roue, le rapport G et le pack de
l'onglet 4 ; les autres cotes sont typiques d'un moteur d'environ 5 kW, pas celles du moteur
identifié (le schéma équivalent ne contient aucune cote).

**Souris** : glisser = tourner, molette = zoom, clic droit = déplacer ; boutons 3/4, Face,
Côté, Dessus. **Clic sur une pièce** : elle s'allume et le cadre *Sélection* donne ce que
les modèles en disent (bobinage : bobines, q, y, kw1 ; cage : N_r ; boîte à bornes : V et f ;
arbre : vitesse et couple du moment).

**Vue** : *Vue éclatée* (curseur), *Coupe* (un quart des pièces fixes retiré ; le rotor
reste entier car il tourne), *Étiquettes*, *Couleurs* : phases, matériaux, ou températures
(2 nœuds). *Composants* : afficher ou masquer chaque groupe (masquer le carter montre le
stator ; masquer les tôles rotoriques montre la cage d'écureuil).

**Lecture du cycle** : après *Simuler le cycle* (onglet 4), *Lecture* (× 1 à × 60) ou le
curseur de temps. Le rotor, les engrenages et les roues tournent de θ = ∫ω dt (dessin
ralenti d'un facteur affiché, le même pour toutes les pièces : les rapports de vitesse
restent exacts) ; des marqueurs parcourent les liaisons DC, AC, arbre et roues dans le sens
de la puissance (cyan vers les roues, vert en récupération) ; la jauge suit le SOC. Le cadre
donne t, v, n, C et la puissance de chaque liaison (batterie, DC onduleur, AC moteur, arbre,
roues, freins à friction), le SOC et les températures.

**Températures** : en mode *Températures (2 nœuds)*, le bobinage prend la couleur du nœud
« bobinage » et les tôles et le carter celle du nœud « fer/carcasse » de l'onglet 5 (calcul
lancé automatiquement si besoin), de l'ambiante à la limite de la classe d'isolation. Une
seule valeur par nœud : ce n'est pas un champ de température ; le rotor n'a pas de nœud.

**À vérifier** : la roue fait exactement distance / rayon radians sur le cycle, le rotor G fois
plus ; aucun champ électromagnétique n'est dessiné en 3D (voir l'animation 2-D de l'onglet 6).
Si la plateforme n'a pas d'API 3D (bureau à distance en rendu logiciel), l'onglet l'indique et
garde ses commandes et ses valeurs.
