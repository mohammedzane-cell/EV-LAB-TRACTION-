# Atelier de glissement

Choisissez **Expérimenter le glissement** dans le panneau du cours. Deux points
A et B utilisent le moteur de la session sous la même alimentation triphasée
sinusoïdale. Le graphique donne le couple électromagnétique en régime établi.

## Découverte · À l'arrêt et au synchronisme

**Prérequis.** Le champ statorique tourne à la vitesse de synchronisme. Le
glissement est l'écart de vitesse du rotor par rapport au champ, rapporté à la
vitesse du champ.

1. Choisissez **Du synchronisme au démarrage**. Prévoyez le courant et le couple
   aux deux extrémités avant de lire le tableau.
2. Au point A, le rotor tourne avec le champ. Relevez le couple et le courant
   de ligne. Quelle branche du circuit absorbe encore du courant ?
3. Au point B, le rotor est bloqué. Comparez la puissance mécanique interne à
   la perte cuivre rotor. Expliquez comment un couple peut exister à vitesse nulle.

## Études · Repérer le couple maximal

**Prérequis.** Savoir lire une courbe couple-glissement et repérer un maximum.

1. Choisissez **Recherche du couple maximal**. Gardez A fixe. Augmentez le
   glissement de B et observez la pente de la courbe.
2. Relevez le glissement du maximum sur l'intervalle moteur accessible. Comparez
   votre estimation à la valeur analytique indiquée ci-dessous. Si cette valeur
   dépasse 100 %, expliquez pourquoi aucun sommet intérieur n'apparaît.
3. Comparez les pertes cuivre rotor en A et B. Expliquez pourquoi le couple
   maximal et le meilleur rendement peuvent se produire à des vitesses différentes.

## Recherche · Sens des puissances

**Prérequis.** Une puissance électrique positive entre dans la machine.
Une puissance mécanique interne positive correspond à une conversion vers le rotor.

1. Choisissez **Passage en génératrice**. À partir de zéro, diminuez le glissement
   de B. Relevez le signe du couple puis celui de la puissance électrique absorbée.
2. Comparez la puissance électrique et la somme des pertes et de la puissance
   mécanique interne avec les valeurs SI du fichier exporté. Tenez compte des
   arrondis du tableau.
3. Un couple négatif suffit-il à renvoyer de l'énergie au bus continu ?
   Discutez les pertes fer, les pertes cuivre et les composants extérieurs à la machine.

## Avec votre moteur

Source du circuit : {{moteur:source}}. Alimentation nominale à {{moteur:f_n}} Hz et
{{moteur:v_n}} V efficaces par phase. Le synchronisme vaut {{moteur:n_s}} tr/min.
La solution analytique du couple maximal donne un glissement de {{moteur:g_c}} en
valeur relative.

## Défi · Freiner et restituer de l’énergie

Choisissez **Freiner et restituer de l'énergie**. Gardez les réglages de départ.
Le rotor tourne au-dessus du synchronisme aux deux points. Prédisez le sens de la
puissance active aux bornes de la machine en B, puis choisissez **Vérifier au
point B**. Lisez le signe du couple, la puissance mécanique interne et les trois
pertes. Quelle quantité détermine le sens du transfert aux bornes ?

Saisissez votre explication et exportez le premier essai en JSON. Réglez ensuite
B à −5 % et faites une nouvelle prédiction. Comparez vos deux fichiers. Sur le
moteur de référence, le couple freine dans les deux cas. Les pertes électriques
expliquent le changement de signe de la puissance aux bornes. Pour étudier la
charge de la batterie, il faut aussi prendre en compte le variateur et le pack.

## Consigner une conclusion

Exportez les deux points en JSON depuis l'atelier. Indiquez la source du moteur,
les glissements choisis et une observation chiffrée. Interprétez le résultat en
précisant la portée du circuit équivalent en régime établi. Une comparaison au
démarrage décrit le rotor bloqué sous tension nominale. Calculer le courant
d'appel transitoire demanderait un modèle dynamique. Les puissances s'arrêtent
aux bornes de la machine et à la conversion mécanique interne.

[Étudier l'enveloppe du variateur](evlab://page/enveloppe)
