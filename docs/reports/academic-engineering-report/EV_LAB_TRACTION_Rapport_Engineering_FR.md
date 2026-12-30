![École Nationale Polytechnique](figures/enp.png)

École Nationale Polytechnique d’Alger · Département Électrotechnique · ME3

# EV-LAB TRACTION

## Modélisation, commande et analyse d’un système de traction électrique à machine asynchrone

![Du courant de phase au mouvement du véhicule](figures/frontispice.png)

**Mohammed ZANE**

Encadrement pédagogique __________________

Année universitaire 2026–2027

<!-- page -->

# Résumé

Ce travail examine comment les choix de modélisation d’une machine asynchrone influencent le dimensionnement d’une traction électrique. À partir de la révision 8cd76d0 d’EV-LAB TRACTION, nous confrontons le schéma par phase aux équations dynamiques, puis la puissance demandée sur la route aux limites du pack. La méthode combine essais de synthèse, simulations, relecture de deux séries FEMM et vérifications analytiques.

Sur douze points en charge, l’ajustement ramène l’erreur sur la résistance rotorique de 22,88 à 0,61 % en valeur absolue. La commande vectorielle rétablit la vitesse après un échelon de 12 N·m avec une excursion de 10,81 tr/min. Dans l’entrefer, l’écart entre la prédiction de Carter et la fondamentale enregistrée augmente avec l’excitation. Enfin, sur une demande de 720 m, le véhicule limité à 5 A ne parcourt que 519 m. Ce résultat montre pourquoi la consommation doit être interprétée avec le service effectivement rendu.

## Mots-clés

Machine asynchrone, identification, commande vectorielle, modulation, éléments finis, traction électrique, bilan énergétique.

## Remerciements

Je remercie l’équipe enseignante du Département d’Électrotechnique de l’École Nationale Polytechnique d’Alger pour le cadre de formation dans lequel s’inscrit ce travail. Je remercie également les auteurs des bibliothèques scientifiques et des outils de calcul qui permettent de reproduire les expériences présentées.

<!-- page -->

# Abstract

This study examines how induction-machine modelling choices affect the design of an electric traction drive. It follows one engineering question from phase measurements to road performance. The analysis starts with a per-phase circuit, checks its predictions against a dynamic flux model and then examines how a limited battery changes the achievable vehicle trajectory.

A fit to twelve synthetic load points reduces the absolute relative error in referred rotor resistance from 22.88% to 0.61%. During a 12 N·m load pulse, the maximum speed deviation is 10.81 rpm. At the same time, a rotor resistance mismatch can cause a large flux error even when the final speed is correct. Two archived finite-element series show a growing departure from the linear air-gap estimate as current rises.

On a 720 m reference drive, a vehicle limited to 5 A travels only 519 m. Its lower energy use per kilometre accompanies a substantial tracking error. Design comparisons therefore require a feasibility criterion alongside energy consumption. The numerical checks establish consistency within the specified models and identify the measurements needed to assess their physical accuracy.

## Keywords

Induction machine, rotor flux orientation, voltage source inverter, finite elements, drive cycle, thermal derating.

## Note de lecture

Les titres de la marge supérieure identifient la partie du rapport. Les numéros de figures et d’équations sont continus. Les captures de l’interface présentent parfois des réglages différents de ceux des courbes de contrôle. Le texte indique chaque changement de machine ou de scénario. Les références de calcul complètes accompagnent le document en annexe numérique.

<!-- page -->

# Sommaire

Pagination de l’édition PDF.

I · Architecture et démarche — p. 1

II · Machine asynchrone — p. 4

III · Identification et performances — p. 7

IV · Électronique de puissance — p. 14

V · Commande vectorielle — p. 18

VI · Bobinage et éléments finis — p. 28

VII · Véhicule et énergie — p. 37

VIII · Thermique et optimisation — p. 43

IX · Laboratoire et logiciel — p. 49

X · Vérification numérique — p. 54

XI · Synthèse — p. 58

A · Dérivations — p. 59

B · Paramètres et répétition — p. 60

C · Inventaire — p. 61

D · Bibliographie — p. 62

<!-- page -->

# Liste des figures  ·  1

Pagination de l’édition PDF.

1 · Du banc à l’usage du véhicule — p. 1

2 · Session TD5 avant simulation du trajet — p. 2

3 · Circuit TP3 — p. 4

4 · TD5 à 50 Hz et 230 V simples — p. 5

5 · Comparaison des méthodes sur les données du banc de démonstration — p. 7

6 · Séparation des pertes à vide et effet de l’identification sur le couple à 50 Hz — p. 8

7 · Espace Enveloppe après identification — p. 10

8 · Couple et puissance de conversion sur le maillage de 400 vitesses initiales — p. 11

9 · Carte obtenue après identification — p. 12

10 · Carte TD5 à pertes d’onduleur linéaires — p. 13

11 · Bras complémentaires et vecteurs actifs dans le plan fixe — p. 14

12 · SPWM puis SVPWM à 180 V efficaces, 20°, 600 V et 10 kHz — p. 15

13 · Inspection d’une période dans l’instrument MLI — p. 16

14 · Commande en cascade, pont moyen et retour des états estimés — p. 18

15 · Même état à 830 ms dans le plan fixe puis tournant — p. 19

16 · Studio à 830 ms — p. 21

17 · Deux rétroactions — p. 22

18 · Créneau de 12 N·m entre 0,80 et 1,10 s — p. 24

19 · Courants de phase, tensions commandées et consignes de courant lors du passage en charge — p. 25

20 · Inversion de +1 000 à −1 000 tr/min — p. 26

<!-- page -->

# Liste des figures  ·  2

Pagination de l’édition PDF.

21 · Essai à 2 400 tr/min — p. 27

22 · Développement des couches, comparaison des pas et analyse spatiale dans le laboratoire de bobinage — p. 28

23 · Phase A, 36 encoches et 4 pôles — p. 29

24 · Inspection liée de la coupe et des conducteurs — p. 31

25 · Carte de module conservée dans le calcul statique et évolution sur le cercle médian — p. 33

26 · Sonde dans l’archive M-19 à 7,07 A — p. 34

27 · Première image des deux enregistrements — p. 35

28 · Trajet urbain synthétique — p. 37

29 · Lecture du bilan de pack — p. 39

30 · Vitesse cible en tirets, vitesse obtenue et puissance au pack — p. 41

31 · Réponse du réseau à deux capacités sur le cycle du moteur TP3 identifié — p. 43

32 · Échauffement sous pertes imposées — p. 44

33 · Protection moteur en dynamique directe — p. 45

34 · Consommation et accélération pour le cycle de démonstration — p. 47

35 · Sélection dans le front calculé — p. 48

36 · Assemblage en vue éclatée — p. 49

37 · Batterie sélectionnée dans le véhicule transparent — p. 50

38 · Page d’identification — p. 51

39 · Défi de prédiction du flux de puissance — p. 52

<!-- page -->

# Liste des tableaux

Pagination de l’édition PDF.

1 · Contrats numériques à l’entrée des espaces — p. 3

2 · Raisonnement local autour de TD5 à fréquence fixe — p. 6

3 · Paramètres ramenés au stator, en ohms à 50 Hz — p. 9

4 · Bornes calculées sur la grille TD5 — p. 11

5 · Fermeture au meilleur point de grille — p. 13

6 · États de la figure 11 et tensions normalisées par le bus — p. 14

7 · Exemple de calcul à 15 A efficaces, 180 V simples et facteur de puissance 0,85 — p. 17

8 · Constantes du modèle dynamique TD5 — p. 20

9 · Gains automatiques à 10 kHz, machine TD5 — p. 23

10 · Effet du raccourcissement à nombre de spires identique — p. 29

11 · Comparaison des amplitudes fondamentales moyennes en teslas — p. 35

12 · Résultats directs. Les deux cas chauds conservent le plafond nominal de 50 A — p. 41

13 · Reconstruction indépendante à partir des termes de la simulation directe — p. 42

14 · Influence isolée de la réduction avec dix répétitions thermiques — p. 47

15 · Choix du support de restitution — p. 53

16 · Confrontation au calcul direct de la partie II — p. 54

17 · Indicateurs recalculés avec le programme foc_benchmark — p. 55

18 · Résultats des essais logiciels par campagne — p. 56

19 · Mesures de la campagne graphique de référence — p. 57

20 · Séparation des cas numériques utilisés dans les figures — p. 60

21 · Correspondance entre accès, implémentation principale et partie du rapport — p. 61

<!-- page -->

# Nomenclature

## Machine et commande

| Symbole | Grandeur | Unité |
|---|---|---|
| $V,U,E$ | Tension simple efficace, bus, f.é.m. interne | V |
| $R_1,R'_2,R_f$ | Résistances stator, rotor ramené, fer | Ω |
| $X_m,X$ | Réactances de magnétisation et de fuite à la plaque | Ω |
| $f,f_n,f_r$ | Fréquences statorique, nominale et de glissement | Hz |
| $p,g$ | Paires de pôles, glissement relatif | 1 |
| $\Omega,\Omega_s$ | Vitesses angulaires du rotor et du champ | rad/s |
| $\omega_e,\omega_g$ | Pulsations électriques synchrone et de glissement | rad/s |
| $L_s,L_r,L_m$ | Inductances propres et mutuelle | H |
| $\psi_s,\psi_r$ | Flux liés complexes statorique et rotorique | Wb |
| $C_e,C_L$ | Couples interne et résistant | N·m |
| $J,B$ | Inertie et coefficient de frottement visqueux | kg·m², N·m·s/rad |
| $i_d,i_q$ | Courants crête dans les axes tournants | A |

## Champ et véhicule

| Symbole | Grandeur | Unité |
|---|---|---|
| $Z,y,q$ | Encoches, pas, encoches par pôle et phase | 1 |
| $B_r,\mathcal F$ | Induction radiale et force magnétomotrice | T, A·t |
| $M,r,G$ | Masse, rayon de roulement et réduction | kg, m, 1 |
| $v,F,P$ | Vitesse, effort et puissance | m/s, N, W |
| $z,Q$ | État de charge relatif et capacité | 1, C |
| $C_w,C_s$ | Capacités thermiques des nœuds | J/K |
| $R_{ws},R_{sa}$ | Résistances thermiques | K/W |

Une étoile en exposant désigne une référence dans les lois de commande et le conjugué dans les produits complexes. Un chapeau distingue l’estimation de l’état calculé. Un prime renvoie au stator. Les angles électriques et mécaniques diffèrent par le facteur $p$.

<!-- page -->

# I.1  Le problème de traction

## Une même machine, trois questions

Une machine asynchrone peut-elle fournir le couple demandé, à quelle vitesse sa commande le rétablit-elle après une perturbation et quelle distance le véhicule parcourt-il réellement ? Pour répondre, il faut d’abord séparer le point de fonctionnement, la trajectoire électromagnétique et le bilan du trajet. Ces trois calculs ne portent ni sur la même durée ni sur les mêmes pertes.

La figure 1 situe leurs échanges. La première ligne transforme des essais en limites utilisables. La seconde applique ces limites à un véhicule. Les études locales réemploient des paramètres choisis, sans réinjecter automatiquement leur résultat dans le circuit identifié.

![Figure 1 — Du banc à l’usage du véhicule. Les flèches indiquent les transferts de données.](figures/chaine.png)

## Protocole de l’étude

Le code étudié est celui de la branche feature/ev-lab-visual-excellence, révision 8cd76d0 [1]. Le premier cas, appelé TD5, permet une vérification analytique car la résistance statorique est nulle. Le second, nommé TP3 dans la suite, résulte de fichiers de démonstration bruités. Il convient mieux à l’étude de l’échauffement statorique.

On calcule d’abord un point à la main, puis on confronte sa valeur au moteur de calcul. On examine ensuite ce que le changement de modèle fait perdre ou gagner. L’expérience décisive, au chapitre VII, consiste à limiter la batterie tout en conservant la même demande de vitesse.

<!-- page -->

# I.2  Le tableau de bord

Le premier écran présente la machine active, le véhicule, le rapport de réduction et le pack. La courbe de la figure 2 est obtenue à tension et fréquence fixes. À son sommet, la machine TD5 développe 126,3 N·m à 750 tr/min. Ce repère donne une première vérification de la plaque et du nombre de pôles.

![Figure 2 — Session TD5 avant simulation du trajet. Le sélecteur affiche le décrochage.](figures/professional_home.png)

## Que change le choix d’un point ?

Le sélecteur sous la courbe repère démarrage, couple maximal ou synchronisme. Il change le point lu. Pour remplacer les constantes de la machine, il faut passer par Identification et publier une solution. Le rendu de la carrosserie sert à rejoindre le laboratoire 3D. Il ne détermine ni la masse ni la traînée.

## État de la session

À l’ouverture, aucune distance ne peut être attribuée au moteur. Après calcul, les essais de la session donnent accès aux résultats récents, notamment au cycle et à la commande vectorielle. La source affichée dans le bandeau reste la machine commune. Le studio conserve sa propre copie tant que l’utilisateur ne confirme pas la reprise de session. Cette distinction permet de comparer deux configurations sans modifier à son insu une trajectoire terminée.

<!-- page -->

# I.3  Parcours et conventions

## Trouver le calcul approprié

La recherche Ctrl+K accepte les termes français sans accents. « Entrefer » mène à la sonde, « glissement » à une expérience et « bilan » à l’étude du pack. Les raccourcis Ctrl+1 à Ctrl+9 conservent la numérotation historique, même si la barre latérale regroupe désormais les outils par discipline.

**Tableau 1** — Contrats numériques à l’entrée des espaces

| Question | Entrée déterminante | Résultat exploitable |
|---|---|---|
| Identifier | Essais de ligne, plaque | Paramètres par phase |
| Dimensionner | Courant et tension disponibles | Couple en fonction de la vitesse |
| Évaluer les pertes | Point arbre et loi de flux | Puissance côté continu |
| Commander | Machine, inertie et gains | Trajectoire échantillonnée |
| Étudier le champ | Géométrie et phases | Sonde ou solution plane |
| Suivre un trajet | Vitesse cible et limites | Vitesse atteinte et énergie |
| Concevoir | Bornes et contraintes | Compromis réalisables |

## Trois précautions de lecture

La tension 230 V du TD5 est une tension simple efficace. Sur une étoile équilibrée, le voltmètre entre phases lirait $230\sqrt{3}=398,37$ V. En commande vectorielle, le module crête correspondant vaut $230\sqrt{2}=325,27$ V. Confondre ces trois grandeurs modifie le couple comme le carré de la tension.

Les courbes mécaniques affichent souvent des tours par minute. Le bilan $P=C\Omega$ utilise des radians par seconde. La conversion est $\Omega=2\pi n/60$. Une puissance positive à la batterie signifie une décharge. Un couple négatif ne suffit donc pas à garantir une recharge, puisque les pertes et les auxiliaires prélèvent encore de l’énergie.

Le rapport utilise la virgule décimale. Les fichiers numériques et certaines lectures de la bibliothèque graphique gardent le point. Les valeurs tabulées sont arrondies après calcul.

<!-- page -->

# II.1  Le circuit par phase

## Choix du schéma en gamma

À fréquence constante et en régime sinusoïdal équilibré, une phase suffit. Le rotor ramené au stator voit une résistance apparente $R'_2/g$. Sur la figure 3, la disposition TP3 place la dérivation magnétisante après $R_1$. Le courant à vide y crée donc une chute ohmique [2].

![Figure 3 — Circuit TP3. La réactance de fuite totale est regroupée dans la branche rotorique.](figures/schema.png)

On note $j^2=-1$, $f_n$ la fréquence de référence, $p$ le nombre de paires de pôles et $g$ le glissement. Les réactances de plaque sont corrigées par $h=f/f_n$.

$$
 \Omega_s=\frac{2\pi f}{p},\qquad g=1-\frac{\Omega}{\Omega_s},\qquad Y_m=\frac{1}{R_f}+\frac{1}{jhX_m}.\qquad (1)
$$

$$
 Y_2=\frac{g}{R'_2+jghX},\qquad E=\frac{V}{1+R_1(Y_m+Y_2)},\qquad I'_2=E Y_2.\qquad (2)
$$

La forme en admittance donne directement $I'_2=0$ au synchronisme. Le courant de ligne reste $I_1=E(Y_m+Y_2)$. Dans la variante aux bornes, la branche magnétisante reçoit directement $V$ et le courant rotorique devient $I'_2=VY_2/(1+R_1Y_2)$. Cette différence importe lors de la séparation des pertes.

Le calcul de puissance utilise les complexes efficaces et le conjugué, $P_1=3\,\mathrm{Re}(V I_1^*)$. La puissance réactive conserve donc l’information de déphasage que la norme du courant seule ferait perdre.

<!-- page -->

# II.2  Du glissement au couple

La puissance transmise au rotor se partage entre effet Joule et conversion mécanique. En divisant la puissance d’entrefer par la vitesse du champ, on obtient le couple, y compris au démarrage où la puissance mécanique est nulle.

$$
 P_\delta=\frac{3R'_2|I'_2|^2}{g},\quad P_{J2}=gP_\delta,\quad C_e=\frac{P_\delta}{\Omega_s},\quad P_m=(1-g)P_\delta.\qquad (3)
$$

La limite de $P_\delta$ est nulle à $g=0$. En génératrice, $P_\delta$ et $g$ changent de signe ensemble. Leur produit reste positif. La figure 4 vérifie cette inversion et la persistance du courant magnétisant.

![Figure 4 — TD5 à 50 Hz et 230 V simples. Le trait vertical marque 1 500 tr/min.](figures/gamma.png)

## Vérification fermée

Avec $R_1=0$, on peut éliminer directement le courant de la branche.

$$
 C_e(g)=\frac{3V^2R'_2g}{\Omega_s[(R'_2)^2+(gX)^2]},\qquad g_c=\frac{R'_2}{X}.\qquad (4)
$$

Pour $R'_2=2$ Ω et $X=4$ Ω, le maximum se situe à 0,5. Le couple de départ vaut 101,03 N·m et le maximum 126,29 N·m. Au synchronisme, les composantes active et réactive du courant valent 1 et 5 A, soit 5,10 A efficaces. La puissance de fer à vide vaut 690 W. Cette perte explique pourquoi le courant absorbé ne mesure pas directement le couple.

<!-- page -->

# II.3  Caractéristiques et sensibilité

## Quand la résistance statorique intervient

Le calcul général remplace le réseau vu par la branche rotorique par sa source de Thévenin $V_t$ et son impédance $Z_t=R_t+jX_t$. Pour le montage TP3, $Z_t=R_1/(1+R_1Y_m)$ et $V_t=V/(1+R_1Y_m)$. Le couple dépend alors du rapport $u=R'_2/g$.

$$
 C_e=\frac{3|V_t|^2u}{\Omega_s[(R_t+u)^2+(X_t+hX)^2]},\qquad u_c=\sqrt{R_t^2+(X_t+hX)^2}.\qquad (5)
$$

Le point critique suit de l’annulation de la dérivée en $u$. La lecture à une vitesse choisie fournit glissement, courant, facteur de puissance, couple et puissances. Un point au-delà du synchronisme relève d’un autre quadrant que la carte de rendement moteur.

## Perturber une grandeur à la fois

Le module characteristics applique une différence centrée de pas relatif $\epsilon=10^{-4}$ aux résistances et réactances. La sensibilité réduite compare des coefficients de dimensions différentes.

$$
 S_x^y\simeq\frac{y(x(1+\epsilon))-y(x(1-\epsilon))}{2\epsilon y(x)}.\qquad (6)
$$

**Tableau 2** — Raisonnement local autour de TD5 à fréquence fixe

| Sortie | Paramètre | Sensibilité | Interprétation |
|---|---|---|---|
| Couple maximal | Fuite X | −1 | Le pic dépend de la fuite |
| Couple maximal | Résistance rotor | 0 | Le pic se déplace |
| Glissement critique | Résistance rotor | +1 | Décrochage plus précoce en vitesse |
| Couple au départ | Résistance rotor | +0,6 | Effet positif local |
| Couple au départ | Fuite X | −1,6 | Courant réactif pénalisant |

La correction de température du rotor multiplie sa résistance par $(K+\theta)/(K+\theta_0)$, avec $K=234,5$ °C pour le cuivre ou 225 °C pour l’aluminium. Elle suppose un matériau connu. Une perturbation relative de zéro n’a pas de sens. Le logiciel renvoie par convention une sensibilité nulle si le paramètre vaut zéro.

<!-- page -->

# III.1  Identifier sur essais

## Du fichier brut au calcul

Les fichiers de la figure 5 reproduisent des essais de synthèse, bruit relatif gaussien de 2,5 %, graine 2026. L’aperçu permet de contrôler les unités et le type de chaque ligne avant d’engager le calcul. Les métadonnées de référence servent ensuite à mesurer l’erreur.

![Figure 5 — Comparaison des méthodes sur les données du banc de démonstration.](figures/01_identification.png)

## Résistance continue

Deux enroulements en série se trouvent entre les bornes de mesure. Une lecture de 4,02995 V sous 5,03007 A donne 0,40059 Ω par phase à 20 °C. La température des essais alternatifs est de 75 °C.

$$
 R_1(\theta)=\frac{U_{cc}}{2I_{cc}}\frac{234{,}5+\theta}{234{,}5+\theta_{cc}}=0{,}48716\ \Omega.\qquad (7)
$$

Cette résistance est conservée avec sa température de référence pour les calculs de pertes. En l’absence d’essai continu, le cas simplifié suppose $R_1=0$. Cette option rend le calcul de la chaleur statorique incomplet. Le choix de la plaque impose par ailleurs $p$, $f_n$ et la tension simple. Les importer avec un mauvais couplage biaise tous les points suivants.

<!-- page -->

# III.2  Séparer les pertes et la fuite

Huit essais à vide balayent les tensions composées de 151,794 à 436,579 V. Pour chaque point, on retranche les pertes cuivre et l’on ajuste la puissance restante en fonction du carré de la tension. L’ordonnée à l’origine de la figure 6 vaut 54,41 W. L’extrapolation suppose une vitesse voisine du synchronisme sur tout le balayage.

![Figure 6 — Séparation des pertes à vide et effet de l’identification sur le couple à 50 Hz.](figures/banc.png)

## Branche magnétisante

Pour le point proche de la tension nominale, $Q_0=\sqrt{(3V_0I_0)^2-P_0^2}$. Le calcul classique pose $E_0=V_0$. La correction TP3 utilise la chute de tension complexe dans $R_1$. Le noyau propose les deux formulations.

$$
 R_f=\frac{3|E_0|^2}{P_0-3R_1I_0^2-P_{m0}},\qquad X_m=\frac{3|E_0|^2}{Q_0}.\qquad (8)
$$

## Rotor bloqué

À 50 Hz, les données de ligne sont 97,8172 V, 13,7677 A et 1 154,1 W pour les trois phases. On calcule $|Z_b|=U_b/(\sqrt{3} I_b)$, $\mathrm{Re}(Z_b)=P_b/(3I_b^2)$ et la partie inductive par Pythagore. Le calcul classique retranche seulement $R_1$. Le désencastrement TP3 est

$$
 Z'_2=\left[(Z_b-R_1)^{-1}-Y_m\right]^{-1}.\qquad (9)
$$

Il donne 1,768 Ω pour la résistance et 3,867 Ω pour la fuite. Même une inversion exacte du schéma conserve le bruit des mesures. Cette option du noyau est distincte de l’ajustement sur points en charge proposé dans l’écran.

<!-- page -->

# III.3  Ajuster la réponse en charge

## Résidus observables

Les douze points en charge apportent chacun un courant, un facteur de puissance et un couple utile. Pour la comparaison, le modèle retire $P_{m0}/\Omega$ au couple électromagnétique. Les trois familles de résidus sont normalisées, puis concaténées. La correction porte sur $X_m$, $X$ et $R'_2$. La valeur de $R_f$ reste celle du calcul classique.

$$
 \min_{\boldsymbol{x}>0}\sum_k 2s^2\left(\sqrt{1+(r_k/s)^2}-1\right),\qquad s=0{,}05.\qquad (10)
$$

La fonction soft-L1 réduit l’influence des grands écarts. SciPy [7] utilise la première estimation, puis neuf départs multipliés par des facteurs compris entre 1/4 et 4, de graine 0. La solution de moindre coût est publiée dans la session lorsque la comparaison des deux méthodes est choisie.

**Tableau 3** — Paramètres ramenés au stator, en ohms à 50 Hz

| Paramètre | Générateur | Classique | Ajusté | Intervalle local à 95 % |
|---|---|---|---|---|
| Magnétisation | 46,000 | 44,909 | 46,514 | 44,071 à 48,957 |
| Fuite totale | 4,000 | 3,565 | 4,077 | 3,925 à 4,229 |
| Rotor | 2,000 | 1,542 | 1,988 | 1,950 à 2,025 |
| Fer | 230,000 | 225,366 | 225,366 | Fixé pendant le calcul |

## Que vaut la précision annoncée ?

La résistance rotorique passe de −22,88 % à −0,61 % d’erreur. La dispersion quadratique normalisée finale vaut 0,02736. Le programme recalcule une jacobienne centrée $J_r$ sur les résidus ordinaires, puis estime

$$
 \Sigma\simeq\frac{r^\mathsf{T}r}{36-3}(J_r^\mathsf{T}J_r)^{-1}.\qquad (11)
$$

Les bornes utilisent la loi de Student à 33 degrés de liberté. La plus forte corrélation en valeur absolue atteint 0,355, sous le seuil d’alerte 0,95. Ces intervalles conditionnels ignorent l’incertitude sur la séparation mécanique et sur les constantes maintenues fixes.

<!-- page -->

# III.4  Construire l’enveloppe

Le réglage de la figure 7 définit une limite efficace de courant, une tension de départ, une marge de décrochage et une fréquence plafond. La courbe recherchée est le meilleur couple admissible à chaque vitesse. On ne peut donc pas l’obtenir en étirant une seule courbe à 50 Hz.

![Figure 7 — Espace Enveloppe après identification. Les limites dépendent du moteur publié.](figures/02_enveloppe.png)

## Recherche en fréquence rotorique

À vitesse imposée, on introduit $f_r=gf$ et $f=p\Omega/(2\pi)+f_r$. La commande scalaire impose la tension simple suivante pour une compensation basse fréquence $V_0$.

$$
 V(f)=\min\{V_n,\ V_0+(V_n-V_0)f/f_n\}.\qquad (12)
$$

Pour chaque vitesse, le programme borne la recherche à partir d’un balayage des fréquences critiques. Une recherche par section dorée localise le sommet du couple. Deux dichotomies imposent ensuite $I_1\leq I_{\max}$ et $C_e\leq m_c C_{\mathrm{déc}}(f)$. La première limite rencontrée fixe le point de fonctionnement. La dernière abscisse retenue correspond à l’entrée en butée de fréquence.

<!-- page -->

# III.5  Distinguer les zones de vitesse

On reprend le TD5 pour isoler l’effet de la fréquence. Le réglage donne 20 A efficaces, une marge de 0,80, une fréquence maximale de 100 Hz et aucune compensation initiale. La figure 8 compare la courbe utile au plafond de décrochage calculé aux mêmes fréquences.

![Figure 8 — Couple et puissance de conversion sur le maillage de 400 vitesses initiales.](figures/env.png)

## Repérer le coude

L’algorithme utilise la pente logarithmique $d\ln C/d\ln\Omega$. Le point immédiatement antérieur au passage sous −0,5 donne la vitesse de base. C’est une définition opérationnelle, dépendante de la grille. En puissance constante, la pente du couple tend vers −1.

**Tableau 4** — Bornes calculées sur la grille TD5

| Indicateur | Valeur | Lecture mécanique |
|---|---|---|
| Départ | 74,13 N·m | Courant plafonné |
| Fin de la première zone | 131,95 rad/s | Environ 1 260 tr/min |
| Décrochage limitant | 193,21 rad/s | Fin du plateau approché |
| Dernier point | 274,89 rad/s | Plafond de fréquence |
| Maximum de puissance | 9,493 kW | Produit du couple par la vitesse |

Au-delà de la fréquence de plaque, la tension reste bornée et le flux diminue. Pour le TD5, $X(f)\propto f$ et $\Omega_s\propto f$. Le couple critique décroît donc comme $1/f^2$. Sur 351 points retenus, le courant en limite 246, la marge en limite 104 et le plafond de fréquence termine la série.

La surveillance du rapport $E/f$ compare la charge et le fonctionnement à vide au flux nominal. Une compensation qui restaure le couple au départ peut ainsi provoquer une alerte à faible charge.

<!-- page -->

# III.6  Du couple au rendement

Le calcul de la carte de la figure 9 inverse le problème de l’enveloppe. Pour chaque couple d’arbre et chaque vitesse, il cherche sur la branche stable la fréquence de glissement qui produit le couple interne nécessaire. Il ajoute la traînée mécanique avant l’inversion. Une dichotomie affine la racine après localisation du maximum.

![Figure 9 — Carte obtenue après identification. Le choix d’un point donne accès à la décomposition des pertes.](figures/03_rendement.png)

## Modèles de pertes

Les courants efficaces donnent $P_{J1}=3R_1 I_1^2$ et $P_{J2}=3R'_2|I'_2|^2$. La température de bobinage facultative corrige le cuivre. La résistance de fer varie selon l’exposant empirique $\beta$ afin qu’à flux constant la puissance fer varie comme $f^\beta$.

$$
 R_f(f)=R_{fn}(f/f_n)^{2-\beta},\qquad P_f=3|E|^2/R_f(f).\qquad (13)
$$

$$
 P_m^{\mathrm{pertes}}=P_{m0}\,[a\,x+(1-a)x^2],\qquad x=\Omega/\Omega_{sn}.\qquad (14)
$$

La répartition $a=0,5$ entre frottement et ventilation et l’exposant $\beta=1,5$ sont des hypothèses. Le banc ne sépare pas ces mécanismes. Les commandes permettent de désactiver les pertes mécaniques ou celles du convertisseur afin de quantifier leur influence.

<!-- page -->

# III.7  Fermer le bilan de puissance

La figure 10 utilise 80 couples et 60 vitesses du TD5. La zone blanche exclut les points irréalisables. Un point sans puissance utile au couple nul a, lui, un rendement nul. Cette distinction évite de transformer une limite physique en mauvaise efficacité.

![Figure 10 — Carte TD5 à pertes d’onduleur linéaires. Le cercle repère le meilleur point de la grille.](figures/eta.png)

## Recalcul du point repéré

Le maximum échantillonné intervient à 274,889 rad/s et 18,720 N·m. La fréquence vaut 94,697 Hz, la tension 230 V et le courant 10,102 A. On trouve $g=0,0760$ avec $p=2$. Le calcul multiplie le couple utile par la vitesse et rapporte cette puissance à celle demandée au bus.

$$
 \eta=\frac{P_u}{P_u+P_{J1}+P_{J2}+P_f+P_m^{\mathrm{pertes}}+P_{\mathrm{inv}}}.\qquad (15)
$$

**Tableau 5** — Fermeture au meilleur point de grille

| Poste | Puissance (W) | Origine |
|---|---|---|
| Arbre | 5 145,98 | Produit mécanique |
| Rotor | 423,28 | Effet Joule |
| Fer | 501,38 | Dérivation magnétisante |
| Onduleur | 171,41 | 50 W plus 2 % de l’entrée moteur |
| Total continu | 6 242,05 | Rendement de 82,44 % |

La résistance statorique et la perte mécanique sont nulles dans ce cas. Le maximum se trouve au bord du domaine calculé. Il dépend du maillage et du choix des pertes. L’écran permet de superposer les points du cycle et d’exporter la carte en PNG.

<!-- page -->

# IV.1  Le pont triphasé

## De six interrupteurs à huit états

L’onduleur de tension relie chaque borne à l’un des deux rails d’un bus continu idéal de tension $U$. Dans chaque bras, l’ordre haut $S_k$ vaut 0 ou 1. L’ordre bas est complémentaire. Le modèle omet le temps mort et la chute directe dans la construction de la tension. Les pertes font l’objet d’un calcul distinct [3].

![Figure 11 — Bras complémentaires et vecteurs actifs dans le plan fixe. En orange, la consigne à 20°.](figures/pont.png)

Le potentiel du pôle est $u_k=US_k$ par rapport au rail bas. Pour une étoile équilibrée à neutre flottant, il faut retrancher la moyenne. Ainsi, fermer les trois interrupteurs supérieurs crée une tension de mode commun sans tension entre phases.

$$
 v_a=\frac U3(2S_a-S_b-S_c),\qquad u_{ab}=U(S_a-S_b).\qquad (16)
$$

**Tableau 6** — États de la figure 11 et tensions normalisées par le bus

| ABC | $v_a/U$ | $v_b/U$ | $v_c/U$ | $u_{ab}/U$ | Angle |
|---|---|---|---|---|---|
| 000 | 0 | 0 | 0 | 0 | Nul |
| 100 | 2/3 | −1/3 | −1/3 | 1 | 0° |
| 110 | 1/3 | 1/3 | −2/3 | 0 | 60° |
| 010 | −1/3 | 2/3 | −1/3 | −1 | 120° |
| 011 | −2/3 | 1/3 | 1/3 | −1 | 180° |
| 001 | −1/3 | −1/3 | 2/3 | 0 | 240° |
| 101 | 1/3 | −2/3 | 1/3 | 1 | 300° |
| 111 | 0 | 0 | 0 | 0 | Nul |

<!-- page -->

# IV.2  Reconstruire une période MLI

La modulation de largeur d’impulsion (MLI) synthétise une tension moyenne. Le laboratoire, accessible par Ctrl+Maj+P, fixe une tension simple efficace, un angle électrique, un bus et une fréquence de découpage. Les trois références décalées de 120° valent $r_k=m\cos(\theta-\alpha_k)$ avec $m=2\sqrt{2}V/U$. En modulation sinusoïdale, le rapport cyclique est $(1+r_k)/2$.

Avec la modulation vectorielle symétrique, le programme soustrait $(\max r_k+\min r_k)/2$ à chaque référence. Cette translation commune conserve les tensions composées. Elle centre les impulsions dans le domaine disponible. Pour 600 V, les limites efficaces sont 212,13 V en SPWM et 244,95 V en SVPWM. La plaque 230 V exige donc la seconde ou une hausse du bus.

![Figure 12 — SPWM puis SVPWM à 180 V efficaces, 20°, 600 V et 10 kHz. Pistes verticalement décalées.](figures/pwm.png)

## Contrôle par les volt-secondes

Les fronts d’une impulsion de rapport $d$ se trouvent à $(1-d)T_s/2$ et $(1+d)T_s/2$. Le programme trie les instants distincts, évalue les états au milieu des intervalles et pondère les tensions par leurs durées. Les deux tracés de la figure 12 donnent la même moyenne sur la période.

$$
 \bar{\boldsymbol v}_{abc}=\frac{1}{T_s}\sum_\ell \boldsymbol v_\ell\,\Delta t_\ell=(239{,}207,\,-44{,}204,\,-195{,}003)\ \mathrm V.\qquad (17)
$$

La somme est nulle à l’arrondi près. La tension de phase instantanée n’a donc pas le même aspect que la référence maintenue, même lorsque sa moyenne est exacte.

<!-- page -->

# IV.3  Du secteur aux pertes

La figure 13 permet d’examiner un intervalle et son vecteur. Les deux vecteurs adjacents ont pour module $2U/3$. Dans le secteur d’angle local $\varphi$, la décomposition géométrique donne, pour une consigne crête $V_c$,

$$
 T_1=\sqrt3 T_s\frac{V_c}{U}\sin(\pi/3-\varphi),\quad T_2=\sqrt3 T_s\frac{V_c}{U}\sin\varphi.\qquad (18)
$$

![Figure 13 — Inspection d’une période dans l’instrument MLI. La consigne se règle indépendamment du cycle routier.](figures/visual_pwm.png)

En reprenant le cas à 20°, le premier secteur donne 47,235 µs et 25,133 µs. Le reste de la période de 100 µs, soit 27,632 µs, est consacré aux états nuls. Un courant positif ou négatif modifie le chemin réel de conduction entre transistor et diode. Le bit de grille seul ne permet pas d’identifier quel composant conduit.

## Portée fréquentielle

L’instrument reconstitue une période à consigne tenue. Il ne calcule pas un courant avec ondulation ni un taux de distorsion sur une période fondamentale. Une analyse de ce type exigerait une séquence de porteuses, la dynamique du circuit et une fenêtre cohérente. Le spectre du bobinage au chapitre VI est spatial.

<!-- page -->

# IV.4  Chiffrer la dissipation du pont

## Hypothèse de courant sinusoïdal

La carte offre une loi linéaire ou un calcul par composant. Dans le second cas, on pose $I_c=\sqrt{2}I_{\mathrm{eff}}$, $b=m\cos\phi$ et l’on moyenne une chute affine $V_0+r|i|$ sur les demi-alternances. Par transistor et par diode, les pertes de conduction s’écrivent

$$
 P_T=V_{CE0} I_c\left(\frac{1}{2\pi}+\frac b8\right)+r_{CE} I_c^2\left(\frac18+\frac b{3\pi}\right).\qquad (19)
$$

$$
 P_D=V_{F0} I_c\left(\frac{1}{2\pi}-\frac b8\right)+r_F I_c^2\left(\frac18-\frac b{3\pi}\right).\qquad (20)
$$

Le facteur de commutation $s=f_s I_c U/(\pi I_{\mathrm{ref}}U_{\mathrm{ref}})$ a pour dimension une fréquence. La multiplication par les énergies d’amorçage et de blocage cumulées $E_T$, et de recouvrement $E_D$, donne des watts.

$$
 P_{\mathrm{inv}}=6\,[P_T+P_D+s(E_T+E_D)].\qquad (21)
$$

**Tableau 7** — Exemple de calcul à 15 A efficaces, 180 V simples et facteur de puissance 0,85

| Contribution | Paramètres de démonstration | Pont (W) |
|---|---|---|
| Conduction IGBT | 0,8 V et 18 mΩ | 35,18 |
| Conduction diode | 0,9 V et 15 mΩ | 9,87 |
| Commutations | 8 mJ à 600 V et 50 A | 64,82 |
| Recouvrement | 3,5 mJ aux mêmes conditions | 28,36 |
| Somme à 10 kHz | Six couples transistor et diode | 138,23 |

Doubler la fréquence à courant et bus identiques fait passer l’estimation à 231,41 W. Les deux modulations de l’essai donnent la même estimation moyenne. Un avantage de la SVPWM sur les pertes ne peut donc pas être déduit de ces équations. Il faudrait connaître les commutations effectives et les caractéristiques thermiques des puces.

<!-- page -->

# V.1  La commande orientée rotor

La commande vectorielle à flux rotorique orienté (FOC) cherche à régler séparément l’aimantation et le couple. Cette séparation repose sur une estimation mobile de la direction du flux rotorique. La figure 14 retrace la chaîne du calcul à chaque échantillon [4]. La vitesse est celle du codeur simulé. L’angle électrique provient de l’observateur.

![Figure 14 — Commande en cascade, pont moyen et retour des états estimés. Les commandes circulent de droite à gauche au second niveau.](figures/regulation.png)

## Reproduire un essai

Ctrl+Maj+F ouvre le studio. L’essai de charge impose 12 N·m entre 0,8 et 1,1 s. La consigne finale est 1 000 tr/min. Les essais de vitesse, couple, freinage et inversion utilisent la même machine. Les sélecteurs donnent accès aux gains, à l’inertie, au partage des fuites, aux limites et aux conditions thermiques initiales.

La sélection d’un bloc associe quatre traces à sa fonction. Le menu des événements rejoint le premier échantillon d’une charge, d’une saturation ou d’un retour de puissance. Réduire l’affichage à une seule trace ne change pas la trajectoire. Après une modification, il faut relancer Simuler. Le CSV reste celui du dernier calcul terminé tant qu’un nouvel essai n’a pas abouti.

<!-- page -->

# V.2  Changer de repère

Pour une grandeur triphasée équilibrée $x$, Clarke donne un complexe dont le module suit la valeur crête. Dans la notation ci-dessous, $a$ est l’opérateur de rotation de 120° et $\hat\theta$ l’angle estimé du flux rotorique.

$$
 a=e^{j2\pi/3},\quad x_s=\tfrac23(x_a+a x_b+a^2x_c),\qquad x_d+jx_q=x_s e^{-j\hat\theta}.\qquad (22)
$$

L’inverse multiplie par $e^{j\hat\theta}$ puis projette sur les trois axes. On retrouve $x_a=\mathrm{Re}(x_s)$, $x_b=\mathrm{Re}(a^2 x_s)$ et $x_c=\mathrm{Re}(a x_s)$. Ce choix explique le coefficient 3/2 de la puissance instantanée, $P=1,5\,\mathrm{Re}(v_s i_s^*)$.

![Figure 15 — Même état à 830 ms dans le plan fixe puis tournant. Une unité graphique représente 10 A ou 1,5 Wb.](figures/reperes.png)

## Lecture physique

Dans la figure 15, le courant dépasse angulairement le flux. Dans le repère tournant, le flux est presque horizontal, tandis que la composante en quadrature du courant est positive. Le calcul donne 7,071 A sur d, 5,133 A sur q et 1,0351 Wb au rotor. La petite différence de direction entre flux vrai du modèle et axe commandé est conservée.

La composante homopolaire n’est pas reconstruite. Cette restriction est cohérente avec le neutre flottant adopté au chapitre IV.

<!-- page -->

# V.3  Du circuit aux états dynamiques

## Répartir une fuite mesurée globalement

Le circuit permanent livre $L_m=X_m/(2\pi f_n)$ et $L_\ell=X/(2\pi f_n)$. Avec une fraction statorique $\lambda$ réglable, on construit $L_s=L_m+\lambda L_\ell$, $L_r=L_m+(1-\lambda)L_\ell$, $k=L_m/L_r$ et $L_\sigma=L_s-L_m^2/L_r$. Cette répartition ne peut pas être déduite du seul essai bloqué.

$$
 i_s=\frac{\psi_s-k\psi_r}{L_\sigma},\qquad i_r=\frac{\psi_r}{L_r}-ki_s.\qquad (23)
$$

Les flux complexes statorique et rotorique sont exprimés dans le plan fixe. Le rotor étant court-circuité, sa tension externe est nulle. Le terme de rotation résulte du changement de repère.

$$
 \dot\psi_s=v_s-R_1i_s,\qquad \dot\psi_r=-R'_2i_r+jp\Omega\psi_r.\qquad (24)
$$

$$
 C_e=\tfrac32 pk\,\mathrm{Im}(\psi_r^*i_s),\qquad J\dot\Omega=C_e-C_L-B\Omega,\qquad\dot\theta_m=\Omega.\qquad (25)
$$

**Tableau 8** — Constantes du modèle dynamique TD5

| Grandeur | Valeur | Justification |
|---|---|---|
| Inductance mutuelle | 146,42 mH | Réactance de 46 Ω |
| Fuite agrégée | 12,73 mH | Réactance de 4 Ω |
| Fuite transitoire | 11,71 mH | Fraction statorique nulle |
| Constante rotorique | 79,58 ms | Rapport de 159,15 mH à 2 Ω |
| Inertie et frottement | 0,08 kg·m² et 0,012 N·m·s/rad | Hypothèses réglables |

Le modèle dynamique omet la branche de fer, les effets de peau et la saturation magnétique. Le couple $C_L$ est soustrait algébriquement. Une charge positive freine le sens positif. La puissance mécanique produite peut changer de signe même lorsque le rotor tourne encore en avant.

<!-- page -->

# V.4  Observer le flux

## Estimation sans accès à l’état calculé

L’observateur utilise le courant du stator et la vitesse mécanique. Sa constante $\hat T_r$ dépend de la résistance supposée. Le rotor calculé dans la simulation sert ensuite à mesurer l’erreur d’estimation.

$$
 \dot{\hat\psi}_r=(L_m i_s-\hat\psi_r)/\hat T_r+jp\Omega\hat\psi_r.\qquad (26)
$$

Sur la période de commande $T_c$, le code moyenne les mesures de début et de fin. En posant $a_c=T_c(jp\bar\Omega-1/\hat T_r)/2$, le point milieu donne

$$
 \hat\psi_{r,n+1}=\frac{(1+a_c)\hat\psi_{r,n}+T_c L_m\bar i_s/\hat T_r}{1-a_c}.\qquad (27)
$$

L’axe est maintenu sous 3 % du flux nominal pour éviter d’orienter la commande sur un vecteur presque nul. Le couple reste interdit jusqu’à la fin du préflux et à l’obtention d’une direction valide. Ensuite $\omega_g=L_m i_q/(\hat T_r|\hat\psi_r|)$ et $\omega_e=p\Omega+\omega_g$.

![Figure 16 — Studio à 830 ms. Les vecteurs, la coupe analytique et les valeurs numériques partagent le même curseur.](figures/professional_vectors.png)

Le cercle tireté de la figure 16 représente le plafond de courant. La norme du flux est graduée indépendamment. Lire la longueur des deux flèches sur une échelle commune produirait une comparaison sans dimension physique.

<!-- page -->

# V.5  Réguler vitesse et courant

Les deux boucles tournent à 10 kHz. Leurs bandes passantes diffèrent. La figure 17 résume les retours. Le régulateur externe compare la rampe à la vitesse du codeur. Avec $e_\Omega=\Omega^*-\Omega$, son action avant limitation est

$$
 C_0=B\Omega^*+J\frac{\Delta\Omega^*}{T_c}+K_{p\Omega}e_\Omega+z_\Omega.\qquad (28)
$$

L’anticipation inertielle est désactivée pour un échelon sans rampe. L’intégrale s’incrémente de $T_c K_{i\Omega}e_\Omega$ si $(C_0-C_{\mathrm{lim}})e_\Omega\leq0$. Cette condition empêche l’accumulation d’erreur dans le sens de la saturation.

![Figure 17 — Deux rétroactions. En haut, l’action est limitée en couple. En bas, le limiteur agit sur la norme de la tension.](figures/boucles.png)

## De la consigne de couple à la tension

En mode couple, l’utilisateur impose directement une consigne éventuellement limitée en pente. Elle remplace la sortie du PI de vitesse. Il n’y a pas de capteur de couple dans cette boucle.

$$
 i_q^*=\frac{C_{\mathrm{lim}}}{1{,}5pk|\hat\psi_r|},\qquad e_i=i_d^*+ji_q^*-(i_d+ji_q).\qquad (29)
$$

Les PI de courant ajoutent une anticipation qui compense la résistance, la dynamique du flux et la rotation. Pour $i=i_d+ji_q$,

$$
 v_{\mathrm{ant}}=R_1 i+k\frac{L_m i_d-|\hat\psi_r|}{\hat T_r}+j\omega_e(L_\sigma i+k|\hat\psi_r|).\qquad (30)
$$

Le vecteur brut $v_0$ est réduit radialement à la tension disponible. Chaque intégrale reçoit en plus un quart de l’écart $v_{\mathrm{lim}}-v_0$. L’angle de Park inverse avance de $\omega_e T_c/2$ pour centrer la commande maintenue.

<!-- page -->

# V.6  Régler et intégrer

## Gains de départ

Les pulsations choisies sont $\omega_i=2\pi\min(250,f_c/40)$ et $\omega_n=2\pi\min(8,\omega_i/(40\pi))$, où $f_c$ est la fréquence de commande en hertz. Le zéro du PI électrique est construit sur la dynamique transitoire. La boucle mécanique vise un amortissement voisin de 0,95.

**Tableau 9** — Gains automatiques à 10 kHz, machine TD5

| Boucle | Expression | Valeur | Unité |
|---|---|---|---|
| Courant d et q | $\omega_i L_\sigma$ | 18,400 | V/A |
| Intégrale d et q | $\omega_i(R_1+k^2R'_2)$ | 2 659,04 | V/(A·s) |
| Vitesse | $\max(0,1{,}9J\omega_n-B)$ | 7,628 | N·m·s/rad |
| Intégrale vitesse | $J\omega_n^2$ | 202,13 | N·m/rad |

## Ordre d’exécution

Le programme part du repos sans flux. Le flux demandé monte pendant les premiers 40 % du préflux de 250 ms. À chaque frontière de commande, il met à jour les résistances, mesure l’état et calcule une tension stationnaire maintenue pendant deux sous-pas de 50 µs.

Au milieu de chaque sous-pas, deux équations complexes linéaires donnent les flux pour une vitesse provisoire. L’équation mécanique corrige cette vitesse. La boucle s’arrête à convergence ou signale que le pas doit être réduit. Les puissances évaluées au milieu alimentent les intégrales d’énergie et l’échauffement.

## Limites et arrêt

La consigne directe est prioritaire dans un cercle de rayon $0,95\sqrt{2}I_{\max}$. Le reste détermine $|i_q^*|$. Le plafond de couple vaut 60 N·m au plus. Une surintensité constatée sur un échantillon interrompt la trace en conservant cet échantillon. La réserve de 5 % ne constitue donc pas une garantie entre deux lectures.

<!-- page -->

# V.7  Réponse à une charge

La rampe de 400 rad/s² atteint 1 000 tr/min en 261,80 ms. Pour un suivi idéal, le passage de 10 à 90 % exigerait 209,44 ms. La simulation donne 209,60 ms. L’écart de 0,16 ms montre que ce temps mesure surtout la rampe imposée. Il ne permet pas à lui seul d’identifier la bande passante du PI.

![Figure 18 — Créneau de 12 N·m entre 0,80 et 1,10 s. La première ligne agrandit les deux perturbations.](figures/charge.png)

## Rejet de perturbation

À l’application de la charge, la vitesse chute avant que la boucle externe n’augmente le courant de couple. Au retrait, le courant ne peut pas disparaître instantanément. Le dépassement de vitesse change alors de signe par rapport au creux initial. La figure 18 donne ces deux excursions sur la même échelle.

L’écart maximal absolu après 0,8 s atteint 10,808 tr/min, soit 1,081 % de la consigne. Le premier établissement à ±2 % intervient 256,5 ms après le préflux. Il exige au moins 20 ms de données dans la bande après la dernière sortie. Le dépassement avant la charge est de 0,216 %.

<!-- page -->

# V.8  Observer les axes au même instant

La figure 19 isole les 60 ms qui entourent l’accrochage de la charge. Le courant en quadrature augmente alors que la composante directe reste voisine du niveau magnétisant. Les courants de phase tournent continûment. Leurs variations reflètent à la fois l’amplitude et l’angle du courant statorique.

![Figure 19 — Courants de phase, tensions commandées et consignes de courant lors du passage en charge.](figures/dq.png)

## Recalcul du couple à 830 ms

L’écart d’angle vaut environ 0,00052 rad. Dans les axes de commande, on reconstruit $\psi_d+j\psi_q=|\psi_r|\exp[j(\theta_r-\hat\theta)]$. Avec $k=46/50$, les lectures de la figure 15 conduisent à

$$
 C_e=1{,}5pk(\psi_d i_q-\psi_q i_d)\simeq14{,}65\ \mathrm{N\,m}.\qquad (31)
$$

La valeur enregistrée vaut 14,6523 N·m. Elle dépasse 12 N·m car le moteur doit encore vaincre le frottement et corriger la vitesse. Pour contrôler la tension correspondante, le bouton MLI reconstruit une période à partir du vecteur stationnaire maintenu, sans réintégrer le moteur avec les commutations.

<!-- page -->

# V.9  Freiner puis inverser

Le passage à une consigne négative à 0,8 s sépare deux phénomènes que le seul signe du couple confond. Quand $\Omega>0$ et $C_e<0$, le rotor cède de l’énergie. Une fois la vitesse négative, un couple négatif peut de nouveau accélérer la machine et consommer de l’énergie.

![Figure 20 — Inversion de +1 000 à −1 000 tr/min. La puissance du bus redevient positive après le freinage.](figures/inversion.png)

## Énergie renvoyée à la source

La figure 20 montre un minimum de −3,249 kW. L’intégrale des puissances négatives, comptée positivement, vaut 351,71 J. L’essai de freinage jusqu’à l’arrêt donne 351,73 J. La proximité de ces deux valeurs s’explique par une première partie du ralentissement presque identique.

À 1 000 tr/min, l’énergie cinétique $J\Omega^2/2$ vaut 438,65 J. Le rapport de 351,71 à 438,65 vaut environ 80,2 %. Il sert à contrôler un ordre de grandeur. Il ne mesure pas le rendement de recharge du véhicule. Le pont moyen de cet essai est sans pertes et sa source est réversible. L’accélération inverse explique le prélèvement total de 1 167,1 J.

<!-- page -->

# V.10  Défluxage et désaccord rotorique

Le régulateur compare le flux demandé au budget de tension. La première réduction de la figure 21 survient à 0,5709 s, vers 1 226 tr/min. La vitesse de début dépend du glissement et de la réserve. Elle ne coïncide pas nécessairement avec le coude de l’enveloppe statique.

$$
 \psi_c=\min\left(\psi_n^*,\frac{0{,}83V_{\max}}{\max(|\omega_e|,10^{-6})}\right).\qquad (32)
$$

La demande directe utilise $\max(0,\psi_c-2\max(0,|\hat\psi_r|-\psi_c))/L_m$. À grande vitesse en traction, douze dichotomies peuvent réduire la demande en q afin de garder 4 % de tension disponible.

![Figure 21 — Essai à 2 400 tr/min. Le flux rotorique final descend à 0,5654 Wb.](figures/rapide.png)

## Une vitesse correcte peut masquer une erreur de flux

Avec un rotor initial à 120 °C, la correction de résistance ramène l’erreur quadratique vectorielle du flux de 128,03 à 0,402 mWb. Dans les deux essais à 1 000 tr/min, la vitesse finale atteint la cible. La boucle de vitesse peut donc compenser en couple une orientation imparfaite. Un essai de vitesse seul ne suffit pas pour valider l’observateur.

<!-- page -->

# VI.1  Construire le bobinage

Le dimensionnement part du nombre d’encoches $Z$, du nombre pair de pôles $2p$, de trois phases et d’un pas de bobine entier $y$. L’outil impose un nombre entier $q=Z/(6p)$ d’encoches par pôle et par phase et $1\leq y\leq\tau=Z/(2p)$. Il construit deux couches. Ce domaine exclut un bobinage fractionnaire quelconque.

![Figure 22 — Développement des couches, comparaison des pas et analyse spatiale dans le laboratoire de bobinage.](figures/06_bobinage.png)

## Du tableau de phases au cuivre

Le programme parcourt les ceintures A+, C−, B+, A−, C+, B−, chacune de largeur $q$. Il place le retour du côté supérieur $s$ dans la couche inférieure de l’encoche $(s+y)\bmod Z$ avec signe opposé. La figure 22 permet ainsi de vérifier la continuité d’une bobine à travers l’origine du développement.

Pour 36 encoches, 4 pôles et un pas de 7, un aller A+ en première encoche revient en huitième. Chaque phase compte douze bobines. À dix spires par bobine et une voie, on obtient 120 spires série. Avec $a$ voies, la relation complète est $N=ZN_c/(3a)$. Le signe du côté fixe celui des ampères-tours et non celui du courant instantané.

<!-- page -->

# VI.2  Choisir le pas de bobine

L’angle électrique entre deux encoches est $\alpha=2\pi p/Z$. La somme des tensions déphasées d’une ceinture forme une progression géométrique. Le raccourcissement de la bobine modifie la différence entre les tensions des deux côtés [2].

$$
 k_{d\nu}=\frac{\sin(q\nu\alpha/2)}{q\sin(\nu\alpha/2)},\quad k_{p\nu}=\sin\frac{\nu\pi y}{2\tau},\quad k_{w\nu}=k_{d\nu}k_{p\nu}.\qquad (33)
$$

![Figure 23 — Phase A, 36 encoches et 4 pôles. Bleu pour le pas 9 et orange pour le pas 7.](figures/pas.png)

## Coût sur le fondamental

La figure 23 compare les conducteurs signés des deux couches et le spectre d’une phase. Pour les rangs impairs, le rapport attendu vaut $|k_{w\nu}|/(\nu |k_{w1}|)$. Les rangs pairs s’annulent par antisymétrie. La somme triphasée équilibrée élimine en plus les composantes multiples de trois.

**Tableau 10** — Effet du raccourcissement à nombre de spires identique

| Pas | Facteur fondamental | Rang 5 relatif | Rang 7 relatif |
|---|---|---|---|
| 9 | 0,95980 | 4,534 % | 2,640 % |
| 7 | 0,90191 | 0,838 % | 2,152 % |

Pour un flux sinusoïdal par pôle $\Phi$, la tension simple efficace vaut $4,44 f N |k_{w1}|\Phi$. Raccourcir de deux encoches réduit donc la tension à flux égal de 6,03 %. Le gain sur le rang 5 est bien plus marqué que sur le rang 7. Ce choix exige de reconsidérer le nombre de spires ou la tension disponible.

<!-- page -->

# VI.3  Du courant à l’induction

## Force magnétomotrice tournante

Le code cumule les conducteurs signés autour de l’alésage et retire la moyenne spatiale de chaque fonction de bobinage $N_k(\theta)$. Il superpose ensuite trois courants équilibrés. La transformée discrète extrait le rang mécanique $p$ et suit sa phase. Le lecteur peut ralentir et arrêter l’animation pour comparer onde en escalier et fondamentale.

$$
 \mathcal F(\theta,t)=\sum_{k=a,b,c}N_k(\theta)i_k(t),\qquad \Omega_s=\frac{2\pi f}{p}.\qquad (34)
$$

À 50 Hz et deux paires de pôles, un cycle de 20 ms fait parcourir 180° mécaniques à un maximum. Cette vitesse concerne l’onde. Un rotor fournissant un couple moteur tourne en dessous.

## Correction d’ouverture d’encoche

Le modèle de Carter remplace l’entrefer géométrique $e$ par $k_c e$. On introduit la largeur d’ouverture $b_0$, le pas dentaire $\tau_s=2\pi R/Z$ et le rapport $u=b_0/(2e)$.

$$
 \gamma=\frac4\pi\left[u\arctan u-\tfrac12\ln(1+u^2)\right],\qquad k_c=\frac{\tau_s}{\tau_s-\gamma e}.\qquad (35)
$$

$$
 B_1^{\mathrm{Carter}}=\frac{\mu_0\mathcal F_1}{k_c e}.\qquad (36)
$$

L’archive à 7,07 A crête fournit une géométrie de rayon 65 mm, une ouverture de 2,5 mm et un entrefer de 0,5 mm. Avec $\tau_s=11,345$ mm, on trouve $k_c=1,12537$. L’amplitude de 365,35 A·t donne 0,9182 T à surface lisse et 0,8159 T après correction.

Cette approximation suppose une réluctance du fer négligeable. Une mesure de la fondamentale numérique à deux niveaux de courant permet de tester cette hypothèse.

<!-- page -->

# VI.4  Paramétrer la coupe FEMM

Le studio Ctrl+Maj+M présente la géométrie, le tableau d’encoches, les résultats statiques et les données de recherche. La figure 24 montre un exemple à 72 encoches. Pour l’étude quantitative qui suit, on revient au cas archivé à 36 encoches et quatre pôles.

![Figure 24 — Inspection liée de la coupe et des conducteurs. Exemple de géométrie distinct des deux archives.](figures/studio_cut.png)

## Construction du domaine

À chaque angle d’encoche, le générateur transforme les sommets locaux en coordonnées cartésiennes. Il trace les lèvres, les flancs, la séparation des deux couches et les arcs du stator et du rotor. Les étiquettes de cuivre portent le circuit A, B ou C et un nombre signé de spires. Les ouvertures et l’entrefer sont en air.

Le modèle illustré dans les archives a un rayon externe de 100 mm, un alésage de 65 mm, un rotor lisse de 64,5 mm et une longueur active de 150 mm. La profondeur du modèle plan pondère les grandeurs intégrées. Elle ne représente pas les têtes de bobines.

La comparaison de dessins permet d’épingler une géométrie avant de modifier l’entrefer. Appliquer au calcul statique transfère la configuration au solveur. La consultation d’une archive conserve les dimensions associées à cette archive.

<!-- page -->

# VI.5  Résoudre et enregistrer

## Problème magnétostatique plan

On prend $\boldsymbol A=A_z\boldsymbol e_z$, avec $A_z$ en Wb/m. Dans la tôle, la réluctivité $\nu_m=1/\mu$ peut dépendre de l’induction. Le modèle extérieur fixe $A_z=0$ sur la périphérie. Le courant volumique axial $J_z$ est imposé dans les encoches [5].

$$
 -\nabla\cdot(\nu_m\nabla A_z)=J_z,\qquad B_x=\partial_y A_z,\qquad B_y=-\partial_x A_z.\qquad (37)
$$

Pour une fonction test $w$ nulle sur la frontière imposée, la formulation faible assemble des contributions triangulaires.

$$
 \int_D\nu_m\nabla w\cdot\nabla A_z\,dS=\int_D wJ_z\,dS.\qquad (38)
$$

Le modèle linéaire impose $\mu_r=4\,000$. Le choix M-19 Steel utilise le matériau de la bibliothèque FEMM. L’application écrit la géométrie en millimètres, demande un problème plan de précision $10^{-8}$ et un angle minimal de 30°. La taille demandée dans l’entrefer vaut $e/n_c$ pour $n_c$ couches de maillage, soit 0,167 mm avec trois couches. Cette valeur n’est ni une erreur de solution ni un comptage des triangles.

## Procédure dans le temps électrique

Un instant correspond à trois courants imposés et à une résolution statique. Si la symétrie et le nombre d’images le permettent, l’avancement de $T/6$ revient à tourner la distribution de $\pi/(3p)$. Pour douze images, deux positions sont effectivement résolues dans les archives, aux indices 0 et 1. Les dix autres sont déduites par symétrie. Elles ne constituent pas dix essais indépendants.

Le solveur externe peut manquer. Le laboratoire vérifie la présence de pyfemm et de FEMM 4.2, ainsi que Wine et l’affichage sous Linux. Le travail est exécuté en arrière-plan. Une erreur d’écriture du cache déclenche un avertissement et conserve le résultat disponible en mémoire.

<!-- page -->

# VI.6  Lire une carte d’induction

L’ancienne fenêtre de calcul statique reste accessible depuis le studio. La figure 25 a été obtenue en chargeant la série de 7,07 A. Elle permet de distinguer deux sources d’information qui se superposent souvent dans une présentation du champ.

![Figure 25 — Carte de module conservée dans le calcul statique et évolution sur le cercle médian.](figures/06b_fem.png)

## Une image et une série numérique

La carte colorée représente le module de l’induction. Elle est enregistrée sous forme d’image. Sa palette ne permet pas de reconstruire les composantes complexes de chaque triangle. Le fichier de sondes contient séparément la composante radiale signée, dont les valeurs peuvent être exportées et comparées par analyse harmonique.

Le lecteur d’archives contrôle la cohérence du nombre de trames, des temps et des dimensions. Les enregistrements récents peuvent porter une empreinte de contrôle. Les deux séries historiques relues ici documentent le matériau et les indices résolus. Leur temps de calcul enregistré, par exemple 131,20 s pour la série à faible courant, décrit le calcul d’origine. Il ne s’agit pas d’une mesure du temps nécessaire pour ouvrir les images.

Le panneau permet de faire varier les paramètres d’une future résolution. Un changement du pas ou du courant ne peut transformer a posteriori un résultat archivé.

<!-- page -->

# VI.7  Mesurer l’entrefer enregistré

Le champ radial provient de la projection $B_r=B_x\cos\theta+B_y\sin\theta$. Le programme lit $N=720$ positions au milieu de l’entrefer, décalées d’un demi-pas pour éviter les axes des encoches. L’image de la figure 26 synchronise la coupe, le tracé et le repère spatial.

![Figure 26 — Sonde dans l’archive M-19 à 7,07 A. La couleur numérique est portée par le cercle de mesure.](figures/professional_gap.png)

## Exercice de lecture

Sélectionner Point 120 puis Image 1. L’indexation visuelle débute à 1. Pour le rayon $R-e/2=64,75$ mm, le résultat est −0,270838 T à $(120-0,5)360/720=59,75$°. La même lecture à 18 A donne −0,356363 T. La différence B moins A est donc −0,085525 T si A désigne la faible excitation.

Le changement d’image conserve le numéro du point. Le clic cherche l’angle échantillonné le plus proche en tenant compte de la périodicité. Le calcul de l’écart exige nombres de pôles, d’images et de points compatibles, puis des positions angulaires concordantes. Lorsque les rayons diffèrent, on compare les milieux de deux entrefers distincts.

<!-- page -->

# VI.8  Comparer le modèle et le champ

Les deux fichiers contiennent les valeurs radiales nécessaires à une vérification indépendante. Le calcul applique la transformée discrète aux échantillons bruts. Pour les rangs positifs inférieurs à Nyquist, l’amplitude crête est

$$
 B_h=\frac{2}{N}\left|\sum_{n=0}^{N-1} B_r(\theta_n)e^{-jh\theta_n}\right|.\qquad (39)
$$

![Figure 27 — Première image des deux enregistrements. Profil sur un demi-tour et spectre sur le tour entier.](figures/champ.png)

La figure 27 fait apparaître le rang 2 du champ principal et les bandes d’encoches $36-2$ et $36+2$. Pour 7,07 A, elles valent 0,13347 et 0,05188 T. Le rang 2 vaut 0,73463 T sur cette seule image. La moyenne des amplitudes sur le cycle diffère légèrement.

**Tableau 11** — Comparaison des amplitudes fondamentales moyennes en teslas

| Crête | Carter | Archive | Écart relatif à Carter | Vitesse (rad/s) |
|---|---|---|---|---|
| 7,07 A | 0,81593 | 0,73440 | −9,99 % | 157,079 |
| 18,00 A | 2,07732 | 0,96559 | −53,52 % | 157,064 |

Le courant est multiplié par 2,55 et l’induction utile seulement par 1,31. Cette perte de proportionnalité est cohérente avec la saturation du fer. La correction d’ouverture seule ne la reproduit pas. La vitesse issue de la phase reste proche de 157,080 rad/s, résultat à lire en tenant compte des images reconstruites.

<!-- page -->

# VI.9  Cage et solutions harmoniques

## Changer de problème physique

L’étude harmonique ajoute des barres conductrices à rotor bloqué. Les valeurs initiales sont 28 barres, un rayon de 3 mm, un pont de 1 mm et une conductivité de 34,45 MS/m. Le modèle peut majorer la résistance équivalente pour les anneaux. Le contrôle des centres empêche le chevauchement. Il faut distinguer cette géométrie des archives à rotor lisse.

Le balayage explore par défaut 0,1 à 64 Hz en dix fréquences. À chaque fréquence, la liaison de flux complexe de la phase A est divisée par le courant de cette phase. Le modèle ajusté possède trois inconnues positives.

$$
 \frac{\underline{\Psi}_A}{\underline I_A}=L_\ell+\frac{M}{1+j\omega M/R_r}.\qquad (40)
$$

Le maximum de la partie imaginaire opposée intervient à $\omega M/R_r=1$. Il initialise $M$ par deux fois la hauteur du pic et $R_r$ par $M\omega_{\mathrm{pic}}$. Le solveur ajuste les logarithmes des paramètres. Si le pic n’est pas encadré, la bande doit être étendue. Le fichier sweep.json conserve les échantillons et la configuration. Aucun jeu de constantes de cage n’a été injecté dans le moteur de cette étude.

## Du triangle au volume affiché

Le fichier field.npz rassemble nœuds, connectivité, groupes de matériau, métadonnées et valeurs complexes sans lissage au centroïde. La sonde indique le triangle, sa région et la grandeur choisie. Le potentiel est en Wb/m, l’induction en T, le champ en A/m et les densités de courant en MA/m². La phase est indéfinie pour un module nul.

La grille, les vecteurs et l’instantané à angle électrique choisi aident à examiner un champ plan. Une extrusion prolonge la coupe suivant l’axe sans calculer les effets de bout. Un jeu analytique de test vérifie l’affichage. Seule une solution documentée du solveur permet une interprétation électromagnétique quantitative.

<!-- page -->

# VII.1  Ramener la route à l’arbre

Le véhicule de démonstration a une masse de 600 kg, une surface de traînée de 0,60 m², un coefficient de roulement de 0,012 et des roues de rayon 0,27 m. Le rendement de transmission est de 0,95. Les auxiliaires demandent 200 W. La figure 28 décrit le cycle imposé après identification.

![Figure 28 — Trajet urbain synthétique. Les puissances moteur et batterie sont comparées à la demande de vitesse.](figures/04_vehicule.png)

Pour une pente d’angle $\alpha$ et une vitesse positive, l’effort aux roues suit le bilan longitudinal [6]. La densité de l’air est fixée à 1,2 kg/m³ et la pesanteur à 9,81 m/s².

$$
 F=Ma+\tfrac12\rho C_x S v^2+Mg_0(c_r\cos\alpha+\sin\alpha).\qquad (41)
$$

$$
 \Omega=\frac{Gv}{r},\qquad C_{\mathrm{arbre}}=\frac{Fr}{G}\begin{cases}1/\eta_g&F\ge0\\ \eta_g&F<0.\end{cases}\qquad (42)
$$

À 16 m/s stabilisés sur le plat, la traînée vaut 92,16 N et le roulement 70,63 N. Il faut 2,605 kW aux roues. Avec $G=4$, l’arbre tourne à 237,04 rad/s et fournit 11,57 N·m. La puissance en amont de la transmission est plus forte en traction, ce qui impose l’inversion du facteur de rendement au freinage.

<!-- page -->

# VII.2  Dimensionner sur un cycle imposé

## Choix du cycle et du rapport

Le sélecteur accepte une série temporelle importée et consulte les fichiers WLTC selon le rapport puissance sur masse. Les seuils internes sont 22 et 34 W/kg. Avec 9,01 kW pour 600 kg, le résultat de 15,0 W/kg oriente vers la classe 1. Son fichier officiel étant absent, le calcul présenté utilise cycle_demo.csv. L’étiquette de la figure 28 signale cette substitution.

La vitesse maximale du moteur fournit une borne sur $G$. Le programme parcourt 301 rapports, de 25 à 100 % de cette borne, puis maximise la plus petite marge de couple sur les intervalles de traction.

$$
 G_{\max}=0{,}95\,r\Omega_{\max}/v_{\max},\quad G^*=\arg\max_G\min_{k:C_k>0}\frac{C_{\mathrm{disponible}}(\Omega_k)}{C_k}.\qquad (43)
$$

Pour le moteur TP3, le plafond vaut 4,27 et le rapport proposé 3,53. Accroître $G$ réduit le couple demandé, mais peut placer le moteur dans une zone où sa limite décroît plus rapidement que la demande.

## Énergie de chaque intervalle

La vitesse varie linéairement entre deux échantillons. L’accélération est la différence divisée par la durée et la distance est $\bar v\Delta t$. Pour la traînée, le code intègre la puissance cubique au lieu d’utiliser le cube de la vitesse moyenne.

$$
 E_a=\frac{\rho C_x S\Delta t}{8}(v_0+v_1)(v_0^2+v_1^2).\qquad (44)
$$

La carte de pertes est interrogée au couple en valeur absolue. La récupération est limitée et le solde revient au frein mécanique. Le calcul conserve le profil demandé, même si un point excède l’enveloppe. Il donne ici 3,73 km, 281 Wh nets, 75,4 Wh/km et une récupération de 9,7 % de l’énergie positive. Le chiffre affiché de consommation utilise les données avant arrondi.

<!-- page -->

# VII.3  Batterie et puissance disponible

Le modèle de batterie relie son état de charge (SOC) à sa tension à vide. Le pack de référence regroupe 168 cellules en série et une branche parallèle. Une cellule représente 10 Ah, 3 mΩ, 50 A en décharge et 20 A en charge. Sa tension à vide varie de 3 à 4,2 V, par interpolation linéaire de onze valeurs. La fenêtre d’utilisation va de 5 à 95 % de charge.

![Figure 29 — Lecture du bilan de pack. Le courant, la tension et l’énergie refusée distinguent demande et livraison.](figures/pack_energy.png)

Avec $N_s$ cellules en série et $N_p$ branches, $R=N_sR_c/N_p$, $Q=3600N_p Q_{\mathrm{Ah}}$ en coulombs. La tension à vide $E$ dépend de l’état de charge $z$. La racine de faible courant de $P=(E-RI)I$ s’écrit sous une forme stable.

$$
 I=\frac{2P}{E+\sqrt{E^2-4RP}},\qquad z_{k+1}=z_k-\frac{I\Delta t}{Q}.\qquad (45)
$$

À 80 %, $E=672$ V et $R=0,504$ Ω. Sous 5 A, la tension vaut 669,48 V et la puissance délivrée 3 347,4 W. Les 12,6 W de différence chauffent le pack. Les plafonds incluent le discriminant, les courants autorisés et la place restante dans la fenêtre de charge.

Le bilan de la figure 29 sépare déficit en décharge et refus de régénération. Le modèle homogène ne résout ni les déséquilibres de cellules ni le vieillissement. La capacité ne doit donc pas être convertie en autonomie garantie.

<!-- page -->

# VII.4  Faire avancer le véhicule

## Résoudre une vitesse admissible

Le calcul direct repart de la vitesse atteinte, avec comme objectif la prochaine vitesse demandée. Il subdivise les intervalles selon un pas maximal de 1 s. Il évalue la force requise puis tente la pleine demande. À chaque essai de force, il résout la dynamique longitudinale et recalcule le point électrique.

Avec $A=M/\Delta t$, $D=\rho C_x S/4$, $F_0$ la somme des résistances de pente et de roulement, la discrétisation de la traînée donne

$$
 Dv_1^2+Av_1=c,\quad c=Av_0+F_{\mathrm{net}}-F_0-Dv_0^2,\quad v_1=\frac{2c}{A+\sqrt{A^2+4Dc}}.\qquad (46)
$$

Cette forme s’applique pour $c>0$. En cas d’arrêt en cours de pas, la fraction en mouvement corrige la distance. Le véhicule ne repart pas en marche arrière.

## Tester les contraintes dans le bon ordre

La carte interpole bilinéairement les pertes, le courant et la tension sur les deux colonnes de vitesse voisines. Le domaine admissible est leur partie valide commune, bornée aussi par l’enveloppe d’arbre. Une demande hors carte est rejetée. Le calcul vérifie ensuite la restriction thermique, la puissance batterie et la tension minimale de bus exigée par la modulation.

La fraction admissible de la demande est recherchée lorsque le plein effort échoue. En freinage, les freins mécaniques couvrent le solde. Si le moteur excité absorberait plus qu’il ne rend, la stratégie conserve le frein mécanique. Le bouton Limite suivante aide à localiser le premier obstacle plutôt qu’à attribuer chaque écart au seul moteur.

## Indicateur de suivi

Pour les erreurs de vitesse aux nœuds $e_k$, l’intégration du carré d’une erreur linéaire fournit

$$
 e_{\mathrm{rms}}^2=\frac{\sum_k\Delta t_k(e_k^2+e_ke_{k+1}+e_{k+1}^2)}{3\sum_k\Delta t_k}.\qquad (47)
$$

<!-- page -->

# VII.5  Comparer quatre limites

La demande de 60 s monte de 0 à 16 m/s en 10 s, se maintient 30 s puis revient à zéro en 20 s. Son intégrale vaut 720 m. Le moteur TD5 entraîne le quadricycle à $G=4$, sur le plat, depuis 80 % de charge. La carte de 80 par 60 points et le pas de 1 s sont identiques dans les quatre cas.

![Figure 30 — Vitesse cible en tirets, vitesse obtenue et puissance au pack. Chaque variante change une seule condition de départ.](figures/route.png)

**Tableau 12** — Résultats directs. Les deux cas chauds conservent le plafond nominal de 50 A

| Condition | Distance (m) | Écart RMS (m/s) | Retour (Wh) | Net (Wh/km) |
|---|---|---|---|---|
| Plafond 5 A | 519,10 | 4,320 | 6,46 | 66,11 |
| Plafond 50 A | 709,29 | 0,525 | 10,15 | 76,02 |
| Moteur à 140 °C | 519,11 | 4,848 | 8,90 | 73,40 |
| Pack à 52 °C | 674,68 | 1,561 | 9,54 | 73,72 |

La figure 30 révèle pourquoi le premier véhicule semble plus sobre. Son pic de 12,8 m/s reste 20 % sous la cible. Il parcourt près de 190 m de moins que la référence 50 A et dissipe moins d’énergie aérodynamique. Un classement par consommation seule récompenserait ici une dégradation du service.

Les départs moteur chaud et pack limité à 5 A donnent presque la même distance, mais des erreurs quadratiques et des énergies récupérées différentes. Le diagnostic doit intégrer la chronologie des limites.

<!-- page -->

# VII.6  Vérifier le bilan du trajet

Pour le cas de référence à 50 A, on obtient 230,654 kJ fournis et 36,529 kJ renvoyés aux bornes. La différence est de 194,125 kJ. En divisant par 3 600 puis par 0,70929 km, on retrouve 76,02 Wh/km. Le rapport retour sur prélèvement atteint 15,84 %.

**Tableau 13** — Reconstruction indépendante à partir des termes de la simulation directe

| Terme | Énergie (kJ) | Contrôle |
|---|---|---|
| Variation cinétique | 0,000 | Arrêt aux deux extrémités |
| Traînée | 53,080 | Intégrale de la puissance cubique |
| Roulement | 50,099 | Force constante fois distance |
| Pente | 0,000 | Route horizontale |
| Transmission | 11,388 | Rendement directionnel |
| Freins mécaniques | 0,164 | Puissance dissipée positive |
| Moteur et onduleur | 67,394 | Pertes de carte cumulées |
| Auxiliaires | 12,000 | 200 W durant 60 s |
| Total | 194,125 | Énergie nette aux bornes |

## Où s’arrête le bilan ?

L’énergie interne tirée des cellules inclut en plus l’effet Joule du pack. Inclure ce terme dans le tableau et l’ajouter encore à la puissance chimique compterait deux fois la même perte. La mise à jour du SOC donne 79,188 % au dernier nœud. Sa différence de 0,812 point représente une intégrale de courant et non un pourcentage direct d’énergie.

Le panneau direct permet de choisir un intervalle, de rejoindre son état en 3D et d’enregistrer les résultats en CSV ou Excel. Le PDF direct résume le trajet. Le rapport général conserve le calcul à vitesse imposée. Pour comparer les deux, il faut donc conserver le fichier du profil demandé et les réglages qui ont produit les limites.

<!-- page -->

# VIII.1  Du cycle à la température

L’étude thermique prend les pertes cuivre stator de la carte pour le premier nœud. Elle regroupe fer et cuivre rotor dans le second. On note $T_w$ la température moyenne du bobinage, $T_s$ celle de l’ensemble fer et bâti et $T_a$ l’ambiance. Les pertes du pont et de la batterie ne chauffent pas directement ces deux nœuds.

$$
 C_w\dot T_w=P_{J1}(T_w)-\frac{T_w-T_s}{R_{ws}}.\qquad (48)
$$

$$
 C_s\dot T_s=P_f+P_{J2}+\frac{T_w-T_s}{R_{ws}}-\frac{T_s-T_a}{R_{sa}}.\qquad (49)
$$

![Figure 31 — Réponse du réseau à deux capacités sur le cycle du moteur TP3 identifié.](figures/05_thermique.png)

## Sens des paramètres

Les capacités de 3 000 et 25 000 J/K fixent l’inertie de chaque masse. Les résistances de 0,10 et 0,04 K/W règlent respectivement le transfert interne et l’évacuation vers l’air à 25 °C. Le terme $(T_w-T_s)/R_{ws}$ se retrouve avec des signes opposés. Sa somme est nulle dans le bilan total.

La figure 31 indique 61,4 °C au maximum et 60,8 °C en moyenne sur le dernier cycle. Pour la classe F à 155 °C, la différence au maximum est de 93,6 K. Le choix de la classe A, E, B, F ou H change la marge et l’indicateur de vieillissement. Ce dernier divise 20 000 h par la moyenne temporelle de $2^{(T_w-T_{classe})/10}$ sur le dernier cycle. Un dépassement de 10 K double ainsi le taux de vieillissement. L’extrapolation à froid ne prédit pas la durée de vie réelle.

<!-- page -->

# VIII.2  Contrôler les transitoires

## Une solution indépendante

À pertes constantes et sans correction de résistance, les dérivées s’annulent à l’équilibre. Les deux équations précédentes donnent directement

$$
 T_{s,\infty}=T_a+R_{sa}(P_w+P_s),\qquad T_{w,\infty}=T_{s,\infty}+R_{ws}P_w.\qquad (50)
$$

Avec 300 W sur le bâti et 200 W sur le cuivre, on doit tendre vers 45 et 65 °C. À 400 W de cuivre, les limites deviennent 53 et 93 °C. Les deux essais de la figure 32 partent de 25 °C et utilisent un pas de 1 s.

![Figure 32 — Échauffement sous pertes imposées. Les deux températures ont des constantes de temps distinctes.](figures/chaleur.png)

Après 3 600 s, les températures de bobinage valent 63,68 °C et 91,05 °C. Elles restent sous leurs asymptotes. La lente montée du bâti continue d’influencer le cuivre alors que le gradient interne paraît presque établi.

## Intégration et identification thermique

Le schéma d’Euler implicite résout un système linéaire de taille deux à chaque pas. La loi affine du cuivre se traite dans ce système lorsque la température de référence est connue. La variante RK45 du noyau reprend aux discontinuités de charge. Les deux modes de décroissance sont liés aux valeurs propres de la matrice thermique.

Une fonction de calcul complémentaire convertit une résistance de refroidissement en température, puis ajuste le logarithme de l’excès sur l’ambiance. Une pente négative donne une constante apparente $-1/\text{pente}$. Elle ne suffit pas pour identifier séparément les quatre paramètres du réseau.

<!-- page -->

# VIII.3  Agir sur les limites

Le réseau du chapitre précédent évalue une histoire de pertes. Dans le calcul direct, les limites modifient à leur tour le courant admissible. Le cas de la figure 33 commence à 140 °C. Le moteur n’a donc que $15/35=42,86$ % de sa limite de courant initiale.

![Figure 33 — Protection moteur en dynamique directe. L’écart de vitesse est une conséquence possible de la réduction de courant.](figures/motor_feedback.png)

## Trois lois distinctes

En dynamique directe, le plus chaud des deux nœuds moteur réduit le plafond entre 120 et 155 °C. Après déclenchement à 155 °C, la reprise exige au plus 135 °C. Les deux capacités valent 3 500 et 5 000 J/K et leurs conductances 6 et 4 W/K. Les pertes cuivre sont corrigées à courants de carte figés.

Le pack possède une capacité de 40 kJ/K et une conductance de 6 W/K. La réduction linéaire des courants de charge et de décharge s’étend de 40 à 55 °C. À 52 °C, il reste 20 %. Le calcul met à jour ce nœud par la solution exponentielle sous $I^2R$ constant pendant l’intervalle.

Le studio FOC utilise son propre seuil initial de 110 °C, un arrêt à 155 °C et un bâti servant de température rotorique approchée. Il modifie les résistances dans les équations dynamiques. Ces trois expériences répondent donc à des questions différentes.

<!-- page -->

# VIII.4  Formuler l’optimisation

Le dimensionnement fait varier le rapport $G$, la compensation $V_0$, la marge de décrochage $m_c$ et le facteur de rebobinage $k_N$. L’hypothèse de remplissage constant multiplie les impédances par $k_N^2$. Cette similitude ne vérifie ni l’encombrement réel du fil ni l’isolant.

## Deux objectifs concurrents

L’énergie par distance vient du cycle prescrit. Le temps de 0 à 50 km/h provient de l’accélération à effort maximal, en intégrant l’inverse de l’accélération nette. Une accélération insuffisante peut rendre la cible inaccessible.

$$
 J_1=\frac{E_{\mathrm{net}}[\mathrm J]}{3{,}6\,d[\mathrm m]},\qquad J_2=\int_0^{50/3{,}6}\frac{M\,dv}{F_{\max}(v)-F_{\mathrm{rés}}(v)}.\qquad (51)
$$

Le premier quotient donne des Wh/km. L’évaluation utilise 150 points d’enveloppe et une carte de 40 par 30. La marge minimale doit atteindre un, le courant rester sous le plafond et le rapport de flux sous 1,10. La température du bobinage doit garder 20 K de réserve par rapport à la classe.

## Résolution et convergence

La population initiale est distribuée par hypercube latin. L’évolution différentielle [8] met à jour les générations de façon différée. Le nombre de membres vaut au moins cinq. Le budget de référence représente environ 1 500 évaluations par point. Le coût des solutions infaisables est majoré de $10^6$ et de la violation normalisée. Le journal conserve les candidats, y compris les échecs physiques.

L’outil calcule séparément les extrêmes puis minimise l’énergie sous différentes bornes de temps. Un point est dominé si un autre fait au moins aussi bien sur les deux objectifs et strictement mieux sur l’un. Le filtrage de Pareto ne prouve pas une optimalité globale. Il faut augmenter le budget et changer de graine pour évaluer la stabilité du front.

<!-- page -->

# VIII.5  Tester une décision de conception

Le balayage de la figure 34 fixe le moteur TP3 ajusté, le boost à zéro, la marge à 0,80 et le facteur de rebobinage à un. Les neuf rapports sont espacés de 0,5. Les croix indiquent les cas infaisables. Une absence de point temporel signifie que la vitesse visée ne peut pas être atteinte.

![Figure 34 — Consommation et accélération pour le cycle de démonstration. Les cercles bleus respectent toutes les contraintes.](figures/etude.png)

**Tableau 14** — Influence isolée de la réduction avec dix répétitions thermiques

| G | Wh/km | 0–50 (s) | Marge minimale | Conclusion |
|---|---|---|---|---|
| 3,0 | 78,00 | 13,96 | 0,980 | Couple insuffisant |
| 3,5 | 75,54 | 12,28 | 1,164 | Admissible |
| 4,0 | 74,15 | 11,43 | 1,078 | Admissible |
| 4,5 | 73,45 | 11,09 | 0,989 | Couple insuffisant |
| 5,0 | 73,34 | 11,05 | 0,000 | Vitesse hors domaine |

L’option 4,0 domine 3,5 sur les deux objectifs, mais réduit la réserve de couple. Le minimum apparent à 5,0 est inutilisable. La comparaison illustre l’intérêt de garder les lignes invalides dans les résultats.

Le balayage linéaire inclut les bornes et conserve la référence séparément. Le fichier JSON exporte aussi le profil, les entrées, les versions et les résultats non arrondis. Une reprise recharge les entrées pour recalculer. Une interruption peut laisser une série partielle dont la taille doit être contrôlée.

<!-- page -->

# VIII.6  Lire le front de Pareto

La figure 35 correspond au parcours de démonstration automatisé. La recherche rapide utilise trois points avec un budget voisin de 300 évaluations chacun. Le résultat affiché est comparé au dimensionnement précédemment proposé.

![Figure 35 — Sélection dans le front calculé. Le panneau compare les paramètres et les indicateurs avant application.](figures/07_optimisation.png)

## Comparer avant de transférer

Le dimensionnement sélectionné déplace $G$ de 3,53 à 4,21, le boost de 0 à 4,3 V, la marge de 80 à 88 % et $k_N$ de 1 à 1,026. Le calcul donne 73,4 au lieu de 75,4 Wh/km et 11,2 au lieu de 12,2 s. La réduction de consommation est modeste. Le temps d’accélération baisse de 8,0 % selon les données non arrondies de l’interface.

Le courant maximal passe de 16,1 à 14,1 A, mais la marge minimale de couple tombe de 1,18 à 1,03. Le rapport maximal de flux monte à 1,07. Le compromis est proche de deux contraintes. Avant de retenir la solution, il faudrait perturber la masse, la pente et la tension disponible.

La commande de transfert applique explicitement le dimensionnement choisi à la chaîne. Les résultats du nouvel ensemble doivent être recalculés avant de les rapprocher du premier essai.

<!-- page -->

# IX.1  Lire une machine en trois dimensions

Le laboratoire de l’espace 9 et l’inspection du studio électromagnétique proposent deux niveaux de détail. Le premier situe carter, ailettes, flasques, roulements, arbre, stator, conducteurs, cage et anneaux. Le second rattache une section à la géométrie de l’étude choisie. La figure 36 montre la séparation axiale destinée à rendre visibles les pièces imbriquées.

![Figure 36 — Assemblage en vue éclatée. Les déplacements de présentation ne modifient pas l’entrefer calculé.](figures/studio_exploded.png)

## Sélection et lecture

Le clic sur une pièce ou le sélecteur au clavier permet de lire sa fonction. Isoler un groupe préserve la visibilité individuelle des autres pièces. La projection orthographique facilite la comparaison des alignements. La vue en section retire des secteurs pour exposer le cuivre, les barres et les interfaces. Le changement de couleur distingue les phases ou la matière.

Un maillage d’affichage contient des positions, des normales et des indices de triangles. Ses triangles servent à calculer lumière et profondeur. Ils ne sont pas les éléments du solveur. Les têtes de bobine, l’épaisseur des roulements et les jeux de présentation sont illustratifs.

Dans la vue FOC, l’arbre suit l’angle mécanique intégré. Les bandes de couleur représentent la fondamentale du flux et les contributions des courants de phase. Leur normalisation peut masquer les différences d’amplitude. Pour les quantifier, il faut revenir aux traces en ampères et en webers.

<!-- page -->

# IX.2  Suivre le véhicule virtuel

Le laboratoire relie les composants à la chaîne d’énergie. Le mode extérieur donne l’orientation du véhicule. La transparence et la découpe révèlent batterie, convertisseur, moteur, réduction et roues. La figure 37 montre la sélection du pack au clavier.

![Figure 37 — Batterie sélectionnée dans le véhicule transparent. La position des composants est illustrative.](figures/professional_vehicle.png)

## Synchronisation du mouvement

L’angle cumulé des roues est la distance divisée par leur rayon. En l’absence de patinage, l’angle moteur est multiplié par la réduction $G$. Pour 709,29 m, un rayon de 0,27 m et $G=4$, on trouve environ 2 627 rad aux roues et 10 508 rad au moteur.

$$
 \theta_w(t)=\frac{1}{r}\int_0^t v(\tau)\,d\tau,\qquad \theta_m=G\theta_w.\qquad (52)
$$

Le ralentissement de présentation ne modifie pas le rapport cinématique. La lecture du sens de transfert doit utiliser la puissance signée du lien sélectionné. Au freinage, une partie peut être dissipée par friction sans rejoindre le pack.

Les températures appliquées aux groupes motorisés sont des valeurs nodales. Elles ne révèlent pas un point chaud local. Les préréglages de qualité changent le coût graphique. Lorsque le rendu accéléré manque, les données et vues planes constituent la voie d’inspection disponible.

<!-- page -->

# IX.3  Conduire une expérience guidée

Le cours est organisé suivant les sept domaines de calcul. Ses 56 lois s’appuient sur 201 valeurs d’exemple calculées. La navigation contextuelle F1, la recherche et les renvois permettent de revenir au paramètre qui donne un sens à l’équation. La figure 38 présente le cours après transfert du dessin précédent.

![Figure 38 — Page d’identification. Les données de la machine active accompagnent les exemples de référence.](figures/08_cours.png)

## Du contexte historique au calcul

Le parcours découverte comprend une introduction à l’histoire de la mobilité, le passage du continu au couple et le cas d’un autobus entre deux arrêts. Les choix de réponse conduisent à une explication et à un outil de calcul. Le contenu du cours peut être exporté en PDF indépendamment de la session.

L’atelier de glissement propose deux points A et B réglables entre −20 et 100 %. On peut comparer synchronisme et départ, chercher le couple maximal ou passer en génératrice. Les valeurs montrent vitesse, couple, courant, puissance absorbée, pertes et puissance interne. L’export conserve les deux points pour l’interprétation.

## Question à poser avant de calculer

Si l’on augmente très légèrement la vitesse au-dessus du synchronisme, le couple devient négatif. Le compteur placé à l’entrée du moteur indique-t-il immédiatement un retour de puissance ? L’expérience suivante sépare cette prédiction de sa vérification.

<!-- page -->

# IX.4  Prédire le sens de la puissance

L’atelier demande d’annoncer le sens du transfert avant de révéler le bilan. Sur le TD5 à 50 Hz, le terme de fer absorbe 690 W indépendamment du glissement. La puissance de la branche rotorique change, elle, de signe dès le synchronisme.

![Figure 39 — Défi de prédiction du flux de puissance. Les points A et B sont modifiables.](figures/08_defi_puissance.png)

## Vérification sur le TD5

Pour l’essai de la figure 39, on peut saisir deux glissements négatifs puis reconstruire l’indication avec les équations de la partie II.

$$
 P_1=690+\frac{3(230)^2\,2g}{4+16g^2}\quad[\mathrm W].\qquad (53)
$$

À −0,5 %, on obtient environ +293 W. À −5 %, le résultat est voisin de −3 238 W. Entre les deux, la racine proche de zéro vaut environ −0,87 %. Il existe donc une plage de freinage électromagnétique sans restitution nette aux bornes.

## Application au véhicule

Pour conclure à la recharge, il faudrait franchir aussi les pertes du pont et les auxiliaires, puis vérifier les contraintes de courant et de SOC. C’est pourquoi une zone de couple négatif dans la simulation directe n’a pas nécessairement la même durée que la recharge.

<!-- page -->

# IX.5  Architecture et traçabilité

## Séparer état scientifique et interface

Le répertoire core contient les modèles et contrats de calcul indépendants de Qt. Les modules io contrôlent les lecteurs de données, FEMM et l’édition des sorties. Les objets de gui assemblent l’état de session, les signaux et les travailleurs. Les studios de la barre latérale sont créés au premier accès. Les fenêtres contextuelles réemploient les mêmes classes avec leur propre expérience.

Le changement du moteur commun invalide des résultats dépendants. Un cycle antérieur peut rester visible avec une indication de décalage. Le studio signale un changement de source et attend confirmation avant de reprendre les données. Naviguer ailleurs suspend la lecture animée. La préférence de thème est sauvegardée par QSettings. Il faut exporter les essais avant de quitter.

**Tableau 15** — Choix du support de restitution

| Support | Portée | Information à préserver |
|---|---|---|
| PDF de session | Synthèse de la chaîne | Hypothèses et origine des entrées |
| Classeur de session | Tableaux par module | Grandeurs SI et unités |
| CSV FOC | Trace et paramètres | Gains, conventions, métriques |
| Trajet direct | CSV, Excel ou PDF | Cible, vitesse atteinte et limites |
| Balayage JSON | Expérience rejouable | Grille, cycle et version |
| Étude FEM | Images, archives, NPZ | Source et fréquence |
| Cours et atelier | PDF ou points comparés | Loi étudiée et contexte |

## Inspecter sans altérer les valeurs

La molette change l’échelle, le glisser déplace l’origine et le rétablissement remet les séries dans le cadre. Sur les graphiques standards, un double clic ou Ctrl+Entrée isole la vue. Les séries nommées peuvent être masquées temporairement. F11 dégage la zone d’inspection. Le menu Affichage agrandit les axes. Le panneau de version vérifie notamment la disponibilité de FEMM.

L’export FOC commence par une ligne JSON commentée de schéma evlab.rfoc.1. Le reste contient les canaux numériques. Une lecture de tableur qui ignorerait la première ligne perdrait les paramètres exacts de l’essai.

## Du calcul à la pièce justificative

Ctrl+P et Ctrl+E figent la session pour le PDF et le classeur. Si la carte manque ou dépend d’une autre enveloppe, le travailleur la reconstruit sur 80 × 60 points et signale ce choix. Il complète si possible le trajet et la thermique, sans relancer l’optimisation. La barre d’état indique le fichier produit ou l’erreur à corriger.

Les mentions de démonstration identifient les hypothèses. La virgule et l’arrondi concernent l’affichage. Un tiret représente une valeur absente ou non finie. L’assimiler à zéro fausserait la moyenne d’une série.

<!-- page -->

# X.1  Comparer deux modèles du moteur

## Essai à vitesse fixée

Le banc numérique fixe la vitesse mécanique pendant une seconde et applique une excitation de 50 Hz. À résistance statorique nulle, le flux statorique intègre directement la tension. Le banc initialise donc sa constante d’intégration à la valeur sinusoïdale et part d’un flux rotorique nul. Les 20 000 pas de 50 µs portent le rotor vers le régime forcé.

**Tableau 16** — Confrontation au calcul direct de la partie II

| Glissement | Vitesse (tr/min) | Gamma (N·m) | Dynamique (N·m) | Écart absolu relatif |
|---|---|---|---|---|
| +0,04 | 1 440 | 20,07781 | 20,08800 | 0,05075 % |
| −0,04 | 1 560 | −20,07781 | −20,06762 | 0,05075 % |

L’écart de l’ordre de 0,01 N·m est compatible avec une excitation discrète et une lecture en fin de pas. Le signe du couple et son amplitude sont correctement retrouvés dans ces deux cas. Pour le TD5, la dérivation de fer n’influence pas la tension rotorique car $R_1=0$. Cet accord en couple ne garantit donc pas la justesse de la puissance absorbée.

## Deux bilans pour un seul résidu

Pour les vecteurs crête, l’énergie magnétique et l’énergie cinétique valent

$$
 W_m=\tfrac34\left(L_\sigma |i_s|^2+\frac{|\psi_r|^2}{L_r}\right),\qquad W_c=\tfrac12 J\Omega^2.\qquad (54)
$$

L’intégrale du travail électromagnétique apparaît avec des signes opposés dans les bilans électrique et mécanique. Après addition, le résidu total est l’énergie nette prise au bus moins le cuivre, le frottement, le travail de charge et la variation de stockage. La pointe du résidu sur l’essai de charge vaut $9,65\,10^{-7}$ J pour 1 089,4 J prélevés. Cette fermeture atteste la cohérence de l’intégrateur au sein du modèle.

<!-- page -->

# X.2  Interpréter les écarts

## Convergence temporelle

En gardant la commande à 10 kHz, passer de deux à quatre sous-pas réduit le pas de la machine de 50 à 25 µs. Le maximum de différence entre les trajectoires de vitesse est de 0,0006715 tr/min. L’erreur quadratique de flux passe pourtant de 0,475 à 0,594 mWb. L’observateur reste échantillonné à 100 µs. Réduire le pas de l’état physique ne réduit donc pas nécessairement l’erreur entre deux discrétisations différentes.

**Tableau 17** — Indicateurs recalculés avec le programme foc_benchmark

| Essai de 1,6 s | Pic (A) | Énergie prise (J) | Retour (J) | Vitesse finale (tr/min) |
|---|---|---|---|---|
| Vitesse | 15,41 | 695,43 | 0,99 | 1 000 |
| Charge | 15,41 | 1 089,40 | 1,97 | 1 000 |
| Freinage | 15,41 | 593,76 | 351,73 | 0 |
| Inversion | 15,41 | 1 167,10 | 351,71 | −1 000 |
| Couple 8 N·m | 7,79 | 717,60 | 0,00 | 1 166,3 |
| Grande vitesse | 22,62 | 3 598,30 | 0,00 | 2 400 |

Le mode couple donne un temps de montée de 1,10 ms et un dépassement de 6,91 %. La grandeur mesurée est cette fois le couple. Comparer directement ce délai aux 209,6 ms de la commande de vitesse mélangerait deux sorties et deux consignes différentes.

## Ce que vérifient les essais

Le test de vitesse exige entre 180 et 260 ms de montée et moins de 5 % de dépassement. Le scénario de charge exige une excursion inférieure à 100 tr/min, puis moins de 20 tr/min après 1,3 s. L’écart résiduel maximal après 1,3 s est de 0,00126 tr/min. Ces seuils sont des critères de régression du logiciel. Une spécification industrielle devrait préciser la charge réelle, le codeur et la tolérance sur les paramètres.

<!-- page -->

# X.3  Qualifier le calcul et son coût

Les résultats ci-dessous proviennent de deux campagnes distinctes. Le script de contrôle rapproche les couples classe et nom de test dans les fichiers JUnit. Un cas repris remplace son résultat précédent, sans doubler le dénominateur.

**Tableau 18** — Résultats des essais logiciels par campagne

| Campagne | Cas | Réussis | Omis | Échecs |
|---|---|---|---|---|
| Historique complet de la branche | 859 | 844 | 9 | 6 |
| Reprise historique ciblée | 15 | 15 | 0 | 0 |
| Dernier état par identifiant | 859 | 850 | 9 | 0 |
| Sélection scientifique de cette étude | 499 | 489 | 8 | 2 |
| Reprise des chronométrages | 2 | 2 | 0 | 0 |
| Dernier état de la sélection | 499 | 491 | 8 | 0 |

La sélection de 19 fichiers a duré 302,29 s sous Linux, pendant la production des captures et des figures. La carte de 160 par 120 points a demandé 1,057 s pour un seuil de 1 s. Une évaluation d’optimisation a pris 224,6 ms en médiane pour un seuil de 200 ms. La reprise isolée de ces deux tests a réussi en 3,62 s au total. Cette sensibilité à la charge mérite un banc de performance dédié.

Cinq cas de la sélection exigent pyfemm ou FEMM et trois les cycles officiels des classes 1 et 3. La campagne historique inclut un contrôle supplémentaire de l’interface FEMM. Le rapprochement des journaux ne constitue pas une nouvelle exécution intégrale.

## Coût du modèle direct

Sur la rampe de 60 s, la médiane de cinq répétitions après préchauffage atteint 1,717 ms en calcul imposé avec pack et 33,24 ms en calcul direct isolé. Pendant les travaux concurrents, les mêmes mesures donnaient 4,021 et 52,113 ms. La carte est construite avant le chronométrage. Le suivi de vitesse est identique dans les deux exécutions.

<!-- page -->

# X.4  Évaluer l’instrument graphique

## Mesurer le travail effectué

La qualification jointe à la révision [1] distingue le coût de création de la fenêtre, la navigation à chaud et la fabrication des surfaces. Ces mesures proviennent d’une application installée sous Linux avec Qt xcb et Mesa OpenGL. Elles sont conservées séparément des chronométrages du noyau effectués pour ce rapport.

**Tableau 19** — Mesures de la campagne graphique de référence

| Opération | Résultat | Périmètre |
|---|---|---|
| Ouverture | 1,309 s | Après les imports, jusqu’aux premiers événements |
| Aller-retour FOC | 131,44 ms | Médiane de cinq passages à chaud |
| Mémoire maximale | 769 148 Kio | Processus comprenant les vues et captures |
| Surface éco | 37,955 ms | 38 824 triangles d’affichage |
| Surface normale | 66,997 ms | 134 860 triangles d’affichage |

Le passage au niveau normal multiplie le nombre de triangles par 3,47 et le temps de construction par environ 1,77. Ces rapports ne prédisent pas la cadence d’affichage. La scène doit encore transférer les données à la carte graphique et composer chaque image.

## Utilisation sur un poste d’enseignement

Les journaux historiques couvrent des tailles de 1 100 par 650 à 1 920 par 1 080 pixels logiques, avec des essais à 150 % sur les petites dispositions. Les captures nouvelles des espaces numérotés ont été obtenues en thème clair à 1 366 par 850. Les vues accélérées proviennent du dépôt. Cette distinction évite d’attribuer une qualification matérielle à une simple capture hors écran.

Pour préparer une séance, on peut contrôler le paquet installé, ouvrir le cours et charger la série FEMM enregistrée avant de tester les projections et la séparation des pièces. Un essai sous Windows avec circuit Intel intégré reste à effectuer en enregistrant la version du pilote, la charge et la cadence. Une résolution FEMM sur ce poste constituerait une opération distincte.

<!-- page -->

# XI.1  Synthèse et prolongements

## La limite utile dépend du problème

Le couple critique du TD5 à 50 Hz atteint 126,29 N·m. Avec le plafond de 20 A et la loi de tension retenue, le couple de départ de l’enveloppe tombe à 74,13 N·m. Ces valeurs répondent à deux questions différentes. La première localise une propriété de la caractéristique. La seconde décrit ce que l’alimentation peut demander au moteur.

Le même raisonnement vaut pour l’énergie. Lorsque le courant du pack est réduit, le véhicule finit par consommer moins par kilomètre, mais il n’assure plus le trajet imposé. Pour choisir un rapport de réduction, il faut donc contraindre le suivi avant de minimiser la consommation. Sur les neuf rapports étudiés, 4,0 est le choix le plus économe parmi les deux admissibles. Le rapport 3,5 préserve davantage de réserve de couple.

## Quel paramètre mesurer en premier ?

La commande suit sa vitesse malgré une forte erreur de flux quand le rotor est chaud. Côté champ, le calcul de Carter surestime fortement l’amplitude à 18 A. Ces résultats motivent deux essais complémentaires. Une campagne de résistances et de courant en charge à plusieurs températures permettrait de contraindre le modèle dynamique. Un balayage d’excitation à géométrie et maillage contrôlés permettrait de séparer saturation et discrétisation.

## Protocole de poursuite

Il faudrait d’abord mesurer sur un même moteur la tension, les trois courants, la vitesse, le couple et la température, avec des horodatages communs. Un lot d’essais serait réservé à l’identification et un autre à la prédiction. La comparaison devrait publier les incertitudes des capteurs et les résidus par régime.

En parallèle, il conviendrait de doubler la finesse d’entrefer dans FEMM à courant fixé et de comparer la fondamentale, les rangs 34 et 38 et le flux lié. Un passage de la cage harmonique au circuit dynamique deviendrait défendable après examen des conventions de phase et des fuites. La présente étude établit une référence numérique reproductible pour ces deux campagnes.

<!-- page -->

# A  Dérivations de contrôle

## Travail de traînée sur un intervalle

Pour $v(t)=v_0+(v_1-v_0)t/\Delta t$, le changement de variable de $t$ vers $v$ donne

$$
 \int_0^{\Delta t}v^3\,dt=\frac{\Delta t}{4}\frac{v_1^4-v_0^4}{v_1-v_0}=\frac{\Delta t}{4}(v_1+v_0)(v_1^2+v_0^2).\qquad (55)
$$

La dernière expression est valable aussi à vitesse constante. Entre 0 et 16 m/s en 10 s, la traînée dissipe $0,36\times10\times16^3/4=3\,686,4$ J. Employer la seule vitesse moyenne de 8 m/s sur cet intervalle unique donnerait 1 843,2 J. L’erreur serait de 50 %.

## Conservation de la puissance au changement d’axes

Pour deux vecteurs complexes $x$ et $y$, la rotation orthogonale commune laisse leur produit hermitien invariant.

$$
 (xe^{-j\theta})(ye^{-j\theta})^*=xy^*.\qquad (56)
$$

La partie réelle conserve la puissance et la partie imaginaire conserve le produit vectoriel utilisé par le couple. Ce contrôle n’exige pas un alignement parfait du flux. Il justifie la comparaison entre les deux représentations à 830 ms.

## Racine du courant de batterie

L’équation $RI^2-EI+P=0$ admet deux racines. Celle qui tend vers $P/E$ à faible puissance vaut $(E-\sqrt{E^2-4RP})/(2R)$. Multiplier par l’expression conjuguée évite la soustraction de deux nombres proches. En charge, $P<0$ donne $I<0$ et une tension terminale supérieure à la tension à vide. Le terme $RI^2$ reste positif.

<!-- page -->

# B  Paramètres et répétition

**Tableau 20** — Séparation des cas numériques utilisés dans les figures

| Cas | Fichier ou fonction | Réglage principal |
|---|---|---|
| TD5 | session.td5_ex1 | 230 V, 50 Hz, deux paires |
| Banc TP3 | bench_tests_demo.csv | DC, huit essais à vide, blocage |
| Charge | load_points_demo.csv | Douze points, bruit 2,5 % |
| Commande | tools/foc_benchmark.py | 1,6 s, 10 kHz, deux sous-pas |
| Cycle imposé | cycle_demo.csv | Profil urbain de synthèse |
| Rampe | tools/benchmark_forward.py | 0, 16, 16, 0 m/s |
| Bobinage | winding.Winding | 36 encoches, quatre pôles |
| Archives | data/fem_cache | M-19, 10 spires, pas 7 |

## Reproduire l’étude

À partir de la racine de la révision indiquée, utiliser Python 3.12, installer les dépendances épinglées de requirements.txt et rendre le répertoire src accessible par PYTHONPATH. Pour les chronométrages, limiter OpenBLAS à un fil. L’interface s’ouvre par python -m evlab. L’option --smoke suivie d’un dossier accessible déclenche les vérifications d’installation.

Les scripts etude.py et asservissement.py de l’annexe numérique reconstruisent les figures et impriment les valeurs intermédiaires. Le fichier controle.py confronte les solutions au calcul direct et rapproche les journaux. Les fichiers commande.json, route.json et route_seule.json conservent les sorties des bancs. Les fichiers interface.json et calculs.txt donnent respectivement les lectures des widgets et les résultats du noyau.

Les résultats bruts permettent de distinguer les arrondis d’affichage et les différences entre cas. Par exemple, la carte TP3 de l’interface culmine à 78,3 % à 2 273 tr/min et 20,8 N·m. La carte TD5 de la partie III utilise un autre circuit et une grille explicitement fixée. Soustraire les deux rendements ne mesure pas isolément l’effet du cuivre.

<!-- page -->

# C  Inventaire de l’application

**Tableau 21** — Correspondance entre accès, implémentation principale et partie du rapport

| Entrée | Module Python de l’interface | Partie |
|---|---|---|
| Vue d’ensemble | dashboard, main_window | I |
| 01 Identification | tab_identification | II et III |
| 02 Enveloppe | tab_envelope | II et III |
| 03 Rendement | tab_efficiency | III et IV |
| Onduleur MLI | pwm_lab | IV |
| Studio FOC | foc_studio, foc_vectors, foc_motor | V |
| 06 Bobinage | tab_winding | VI |
| Studio FEMM | em_studio, em_inspector, fem_view | VI |
| 04 Véhicule et pack | tab_vehicle, forward_panel | VII |
| 05 Thermique | tab_thermal | VIII |
| 07 Optimisation | tab_optimisation, sweep_view | VIII |
| 09 Labo 3D | tab_lab3d, scene3d_bridge | IX |
| 08 Cours | tab_cours, cours_glissement | IX |
| Recherche et vues | studios, widgets, theme | I et IX |

## Lire la matrice numérique

La matrice technical_traceability_matrix.csv détaille les fonctions secondaires avec leurs sources, leur principe, leur modèle, un moyen de vérification et la section correspondante. Le fichier figures.csv associe chaque illustration à son origine. Les images d’application proviennent soit des captures de cette étude, soit des ressources du dépôt de référence. Les schémas de calcul et les graphiques ont été produits pour ce rapport.

Les trois studios s’ouvrent par Ctrl+Maj+P, Ctrl+Maj+F et Ctrl+Maj+M. Ils conservent les réglages locaux tant que l’application reste ouverte. Le raccourci Ctrl+0 revient au tableau de bord. Les valeurs de référence du cours et celles du moteur actif doivent rester identifiées lors d’une démonstration.

<!-- page -->

# D  Références et provenance

## Logiciel et méthodes

[1] M. Zane. EV-LAB TRACTION, branche feature/ev-lab-visual-excellence, révision 8cd76d0b391ec33510f11c44e49a722e06437b60. Sources Python et QML, données, scripts et tests du dépôt GitHub mohammedzane-cell/EV-LAB-TRACTION-.

[2] A. E. Fitzgerald, C. Kingsley Jr. et S. D. Umans. Electric Machinery, 6e édition, McGraw-Hill, 2003. Circuits équivalents et enroulements distribués.

[3] D. G. Holmes et T. A. Lipo. Pulse Width Modulation for Power Converters. Principles and Practice. IEEE Press / Wiley, 2003. Modulation triphasée et représentation vectorielle.

[4] P. C. Krause, O. Wasynczuk, S. D. Sudhoff et S. Pekarek. Analysis of Electric Machinery and Drive Systems, 3e édition, Wiley-IEEE Press, 2013. Transformations et modèles dynamiques.

[5] D. Meeker. Finite Element Method Magnetics, Version 4.2, User’s Manual. Sections sur les problèmes magnétiques plans, le préprocesseur et les commandes Lua. Documentation du projet FEMM.

[6] L. Guzzella et A. Sciarretta. Vehicle Propulsion Systems. Introduction to Modeling and Optimization, 3e édition, Springer, 2013. Dynamique longitudinale et bilans de trajet.

[7] P. Virtanen et al. « SciPy 1.0. Fundamental Algorithms for Scientific Computing in Python ». Nature Methods, vol. 17, 2020, p. 261–272. DOI 10.1038/s41592-019-0686-2.

[8] R. Storn et K. Price. « Differential Evolution – A Simple and Efficient Heuristic for Global Optimization over Continuous Spaces ». Journal of Global Optimization, vol. 11, 1997, p. 341–359. DOI 10.1023/A:1008202821328.

## Édition et crédits

Le logo institutionnel est repris de la couverture du rapport TP01 fourni par l’auteur. Les deux rapports fournis servent de références de composition. Les données de calcul sont exclusivement celles du dépôt cité en [1] et des essais numériques de cette étude. La composition emploie Inter et Inter Display de Rasmus Andersson, sous licence SIL Open Font License 1.1, avec les mathématiques de la famille Computer Modern.
