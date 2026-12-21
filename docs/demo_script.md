# Démonstration en 5 minutes 30 — EV-LAB TRACTION

Fil conducteur : **un moteur, une chaîne**. Le moteur identifié à l'onglet 1 est
la référence de la session. Les studios ouverts depuis le menu latéral conservent une copie de leurs entrées. Les chiffres ci-dessous sont ceux qu'affiche
l'application en suivant exactement ce parcours (fichiers démo, réglages par
défaut, graine 0). Ils ont été relevés sur l'application elle-même.

**Avant de commencer** : lancer `EVLab.exe` (ou `python -m evlab`), fenêtre
maximisée, puis Ctrl+1 depuis la vue d’ensemble. Prévoir environ 20 s de calcul à l'onglet 7
(4 cœurs, démo rapide). Captures de chaque étape : `docs/images/`.

**Ordre impératif : onglet 1 « Identifier » d'abord.** Le moteur de départ
(TD5 Ex 1) a R1 = 0, donc aucune perte cuivre stator : les onglets 5 et 7
affichent alors la pastille rouge « R1 ≈ 0 : pas de pertes cuivre stator —
lancez l'identification (onglet 1) » et leurs résultats thermiques ne sont pas
significatifs. Après l'identification (R1 ≈ 0,40 Ω à 20 °C), la pastille
disparaît. Les pastilles « démo » listent, au survol, les valeurs démo
utilisées par l'onglet (champ par champ : I max, boost, marge, f max ; pertes
onduleur ; C_w, C_s, R_ws, R_sa ; véhicule ; cycle).

### Variante courte pour présenter les studios

1. Sur la vue d’ensemble, montrer la courbe de couple du TD5 et ouvrir le Studio FOC avec **Ctrl+Maj+F**. Choisir **Événements → Charge**. Faire prédire la variation du courant en quadrature, puis déplacer le curseur autour de 0,8 s.
2. Passer à **Vecteurs αβ / dq**. Expliquer que les deux dessins décrivent le même courant. Ouvrir **MLI** pour inspecter la commande au même instant. La machine animée utilise une représentation analytique.
3. Chercher **entrefer** avec **Ctrl+K**. Choisir le point 120 et avancer d’une image. Montrer le rayon et la valeur du champ provenant de l’archive. Préciser que cette étude électromagnétique est indépendante de la trajectoire FOC.
4. Revenir au Studio FOC. Vérifier que le curseur est resté en place et enregistrer le CSV avant de remplacer l’essai.

---

## 0:00 – 0:30 · Ouverture

- **Montrer** la barre d'état : « Moteur : TD5 Ex 1 » et « Python 3 · PySide6 »
  (`00_fenetre.png`).
- **Dire** : « Sept onglets de calcul, un seul moteur ; le huitième est le cours qui
  explique chaque loi. Au démarrage, c'est le schéma en Γ du
  TD5 Ex 1 : Rf = 230 Ω, Xm = 46 Ω, X = 4 Ω, R'2 = 2 Ω, R1 = 0. Il donne
  g_c = R'2/X = 0,5 et T_max = 3pV²/(2Xω) = 126,3 N·m, nos valeurs de référence
  testées. Nous allons le remplacer par un moteur identifié à partir d'essais. »

## 0:30 – 1:30 · Onglet 1 — Identification

- **Cliquer** *Charger la démo (TD5 Ex 1, bruit 2,5 %)*, puis *Comparer les deux*,
  puis *Identifier*.
- **Dire** : « Les essais sont synthétiques et signalés "démo" : le circuit du TD5,
  plus R1 = 0,5 Ω et p_méc = 60 W, avec 2,5 % de bruit. On a un essai DC, huit
  essais à vide et un essai rotor bloqué, comme au TP3. »
- **Montrer** le tableau (Référence 230 / 46 / 4 / 2 Ω) :

  | | Rf | Xm | X | R'2 |
  |---|---|---|---|---|
  | Formules classiques | 225 Ω (−2,0 %) | 44,9 Ω (−2,4 %) | 3,56 Ω (−10,9 %) | 1,54 Ω (−22,9 %) |
  | Optimisation | 225 Ω (−2,0 %) | 46,5 Ω (+1,1 %) | 4,08 Ω (+1,9 %) | 1,99 Ω (−0,6 %) |

- **Dire** : « La formule classique du rotor bloqué néglige la branche
  magnétisante : sur les données sans bruit elle sous-estime déjà R'2 de 13 %.
  L'ajustement sur les points en charge retrouve R'2 à 0,6 % près. » Survoler
  R'2 (optimisation) : intervalle à 95 % de [1,95 ; 2,03] Ω.
- **Montrer** la barre d'état : « Moteur : Identification TP3 · optimisation
  (démo) ». R1 = 0,40 Ω mesurée à 20 °C (essai DC), soit 0,49 Ω à 75 °C, la
  température du bobinage pendant l'essai. Le couple maximal tombe alors à
  C_max = 109,4 N·m (g_c = 0,48, affichés sur la courbe couple–glissement ; les
  deux courbes de gauche donnent le même essai en fonction de la vitesse, 900 à
  1470 tr/min pour g = 0,02 … 0,40) : c'est la chute de tension
  dans R1.
- **Montrer** la note sous *Schéma* : le choix TP3 / bornes ne change pas les
  formules classiques, il fixe le circuit de l'optimisation et des onglets 2 à 7.

## 1:30 – 2:10 · Onglet 2 — Enveloppe

- **Montrer** les tuiles : vitesse de base **1253 tr/min**, fin de puissance
  constante **1695 tr/min**, P max **9,05 kW**, couple à vitesse max **23,0 N·m**.
- **Dire** : « Loi V/f jusqu'à 50 Hz, puis défluxage à tension constante. Les trois
  zones se lisent sur la courbe : couple constant jusqu'à 1253 tr/min, puissance
  constante jusqu'à 1695 tr/min, puis limitation par le décrochage jusqu'à
  2648 tr/min. Le variateur (20 A, boost 0 V, marge 80 %, 100 Hz) est une
  hypothèse démo » : survoler la pastille « démo » (réglages variateur I max,
  boost, marge, f max, A16).

## 2:10 – 2:40 · Onglet 3 — Rendement

- **Montrer** la carte η(C, n) et le point de meilleur rendement :
  **78,3 %** à 20,8 N·m et 2273 tr/min.
- **Dire** : « La carte commence à couple nul : c'est la ligne des pertes à vide
  (fer, onduleur, mécanique) comptées en roue libre à l'onglet 4. Chaque point
  respecte aussi I1 ≤ 20 A et la marge au décrochage avec R1 à 75 °C. »
- **Dire** : « Chaque point est un point de fonctionnement du même circuit : cuivre
  avec R1(T), fer par Steinmetz (β = 1,5), mécanique à partir du p_méc de
  l'onglet 1, onduleur démo. À 50 Hz la carte redonne exactement le rendement du
  circuit, c'est testé. »

## 2:40 – 3:20 · Onglet 4 — Véhicule & WLTC

- **Montrer** : 9,0 kW pour 600 kg → **15,0 W/kg → classe WLTC 1**, rapport proposé
  **G = 3,53**.
- **Dire** : « Le véhicule est dimensionné pour ce moteur : quadricycle léger
  (démo). Les fichiers WLTC officiels ne sont pas encore fournis, donc le cycle
  est le cycle urbain synthétique, signalé démo. »
- **Montrer** les tuiles : **3,73 km**, **75,4 Wh/km**, **9,7 %** d'énergie
  récupérée, aucun point hors enveloppe.

## 3:20 – 3:50 · Onglet 5 — Thermique

- **Montrer** : T max bobinage **61,4 °C**, T moyenne (dernier cycle) **60,8 °C**,
  classe F (155 °C), marge **93,6 K**, durée de vie **≈ 10⁷ h**. Pas de pastille
  « R1 ≈ 0 » : le moteur identifié a R1 = 0,49 Ω à 75 °C.
- **Dire** : « Réseau à deux nœuds alimenté par les pertes du cycle. R1 est
  recalculée à chaque pas avec la température. Les paramètres du réseau sont
  démo, faute de relevés de refroidissement au TP3. La durée de vie n'est qu'un
  ordre de grandeur, calculé sur le vieillissement moyen du dernier cycle
  (règle des 10 K appliquée au taux, pas à la température moyenne) : ici
  l'isolation n'est pas une limite. »

## 3:50 – 4:20 · Onglet 6 — Bobinage

- **Montrer** les facteurs : pas diamétral y = 9 : kw1 = **0,9598**,
  kw5 = 0,2176, kw7 = 0,1774 ; pas raccourci y = 7 : kw1 = **0,9019**,
  kw5 = **−0,0378**, kw7 = **−0,1359**.
- **Dire** : « Raccourcir de 2 encoches coûte 6 % sur le fondamental mais divise
  l'harmonique 5 par six. Un pas "5/6" est impossible : 7,5 encoches. »
  **Cliquer** *▶ Lecture* : champ tournant à 2πf/p.
- *(Optionnel, 10 s)* *Ouvrir l'animation FEM…* : « résultats FEM pré-calculés »
  avec FEMM, B₁ = 0,734 T contre 0,816 T analytique (−10 %, encoches et début
  de saturation), géométrie démo.

## 4:20 – 5:00 · Onglet 7 — Optimisation

- **Régler** *Points de Pareto* = 3, *Évaluations / point* = 300, *Processus* = 4
  (900 évaluations, ≈ 20 s), puis *Lancer l'optimisation*.
- **Dire** : « Démo rapide ; calcul complet : 1500 évaluations par point »
  (réglage par défaut : 6 points × 1500 = 9000 évaluations, environ 3 min sur
  4 cœurs). Les chiffres ci-dessous sont ceux de la démo rapide ; le calcul
  complet peut trouver un front un peu meilleur.
- **Dire** : « Quatre variables : rapport G, boost V/f, marge de défluxage et
  rebobinage k_N. Deux objectifs : Wh/km et 0–50 km/h. Les contraintes sont
  l'enveloppe, T bobinage ≤ classe − 20 K, le courant onduleur et le flux
  d'entrefer E/f ≤ 1,10 × En/fn (circuit magnétique linéaire, A33). Aucune
  physique nouvelle ici : chaque évaluation enchaîne les modèles déjà testés. »
- **Cliquer** le point le plus à gauche du front (consommation minimale) et
  montrer le tableau :

  | | Base | Design | Gain |
  |---|---|---|---|
  | Consommation | 75,4 Wh/km | 73,4 Wh/km | −2,7 % |
  | 0–50 km/h | 12,2 s | 11,2 s | −8,0 % |
  | T max bobinage | 61,5 °C | 57,2 °C | −4,3 K |
  | E/f max (× En/fn) | 1,00 | 1,07 | +7,3 % |
  | G / boost / marge / k_N | 3,53 / 0 V / 0,80 / 1,000 | 4,21 / 4,3 V / 0,88 / 1,026 | |

- **Dire** : « Ce design domine la base : il consomme moins et accélère mieux.
  Sans la contrainte de flux, l'optimiseur prenait 7,3 V de boost (10,9 s) :
  1,16 × En/fn à faible charge, hors du domaine du modèle linéaire. »
  **Cliquer** *Charger ce design dans tous les onglets* : les onglets 2 à 5 se
  recalculent avec ce moteur. À l'onglet 2, montrer l'avertissement rouge :
  « Boost : E/f atteint 1,07 × En/fn à 0 tr/min — surexcitation, saturation non
  modélisée (circuit magnétique linéaire, A33) » (`02b_enveloppe_design.png`).
  **Dire** : « E/f, c'est le flux d'entrefer : V moins la chute R1·I1. 7 %
  au-dessus du nominal, sous la limite de 10 % imposée à l'optimisation, mais le
  modèle ne sature pas : le gain à basse vitesse reste un peu optimiste. »
  Nouvelles tuiles : base 1238 tr/min, fin de puissance constante 1808 tr/min,
  P max 8,90 kW.

## 5:00 – 5:30 · Onglet 8 — Cours

- **Cliquer** le bouton **?** de « 01 Identification » dans la barre latérale (ou F1 sur l'onglet 1) :
  la page « 1 · Identification » du cours s'ouvre ; la table des matières montre les
  quatre groupes de lois (Essais · Schéma équivalent · Couple et puissances · Ajustement
  par moindres carrés). Faire défiler jusqu'à « Rotor bloqué : inversion exacte du
  schéma » (`08_cours.png`).
- **Dire** : « Chaque loi a son équation, ses symboles, une explication, la fonction du
  code qui la calcule, un exemple calculé par l'application et la page du cours du
  Pr Boughrara. Ici, sur les fichiers démo bruités, R_r' = 1,77 Ω au lieu de 2 Ω : c'est
  le bruit, pas la méthode ; les mêmes fichiers sans bruit donnent 2,000 Ω. »
- **Cliquer** *Voir la réponse* sous Q1 (« Pourquoi divise-t-on U_dc par 2·I_dc ? ») :
  « on mesure 2·R_s », deux phases en série.
- **Taper** « decrochage » dans la recherche : « 19 occurrence(s) dans 6 page(s) », les
  accents sont ignorés. *Affichage → Thème clair* : la page suit le thème
  (`08_cours_clair.png`).
- **Conclure** : *Fichier → Exporter PDF…* : rapport de 2 à 3 pages, sections 1 à 6,
  hypothèses, et pied de page listant ce qui est démo ; *Fichier → Exporter le cours en
  PDF…* : le cours entier, 52 pages, réponses imprimées.

## Prolongement (2 min) · Onglet 9 — Labo 3D

Même parcours que ci-dessus (identification, onglets 2 à 5 visités), puis **9 Labo 3D** dans la barre
latérale (fenêtre 1600 × 950, captures `docs/images/lab3d/`, outil `tools/capture_lab3d.py`).

- **Montrer** le moteur en coupe (`09a_moteur_coupe.png`) et la pastille « géométrie illustrative ».
  **Dire** : « Z = 36 encoches, 2p = 4, pas y = 7 et la phase de chaque côté de bobine viennent de
  l'onglet 6 ; N_r = 28 barres est une combinaison usuelle ; les cotes sont typiques d'un moteur de
  5 kW, pas celles du moteur identifié : le schéma équivalent ne contient aucune cote. »
- **Glisser** pour tourner, **molette** pour zoomer ; curseur *Vue éclatée* à fond (`09b_moteur_eclate.png`) :
  rotor sorti vers l'avant, flasques et roulements de part et d'autre, carter vers l'arrière.
- **Placer** le temps à **350 s** : « traction · v = 58,7 km/h · n moteur = 2036 tr/min · n roues =
  577 tr/min · C arbre = 30,3 N·m · P batterie = 8,56 kW · P DC onduleur = 8,36 kW · P AC moteur = 8,14 kW ·
  P arbre = 6,46 kW · P roues = 6,13 kW · SOC = 86,7 % ». **Dire** : « chaque liaison perd quelque chose :
  200 W d'auxiliaires, l'onduleur, le moteur, le réducteur ; ce sont les puissances de la simulation de
  l'onglet 4, pas un dessin. »
- **Cliquer** un côté de bobine de la phase A (rouge), puis *Couleurs → Températures (2 nœuds)* (`09c_moteur_temperatures.png`) :
  « Bobinage phase A · 12 bobines, 24 côtés de bobine, q = 3, y = 7, kw1 = 0,9019 · θ bobinage = 61,2 °C
  (moyenne, modèle à 2 nœuds) ». **Dire** : « une seule température par nœud, sur une échelle de 25 °C à
  155 °C (classe F) ; ce n'est pas un champ de température, et aucun champ magnétique n'est dessiné en 3D. »
- *Scène → Chaîne de traction*, **Lecture** × 20 (`09d_chaine_traction.png`) : les marqueurs cyan vont de
  la batterie vers les roues. Placer le temps à **285 s** (`09e_chaine_recuperation.png`) : « récupération ·
  C arbre = −32,8 N·m · P arbre = −6,32 kW · P AC moteur = −4,70 kW · P batterie = −4,29 kW · SOC = 87,3 % » :
  les marqueurs deviennent verts et repartent vers la batterie.
- **Conclure** : « Rotations dessinées ralenties ÷ 1388 (rapports de vitesse exacts) : la roue fait
  exactement distance / rayon radians, le rotor G fois plus. Températures : cycle 10 sur 10 du modèle à
  2 nœuds (onglet 5). »

---

**Si une question porte sur la validation** : renvoyer au tableau « What is
validated / what is démo » du README (circuit TD5, facteurs de bobinage,
bilans d'énergie, comparaison avec un balayage exhaustif à 1 % près, 737 tests
qui passent et 3 en attente des fichiers WLTC) et à la page « Validation » du cours.
