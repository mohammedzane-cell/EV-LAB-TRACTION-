"""Destinations shared by navigation, history, the dashboard and Ctrl+K."""
from dataclasses import dataclass

from evlab.gui.glyphs import WORKSPACE_GLYPHS


@dataclass(frozen=True)
class Route:
    key: str
    title: str
    category: str
    target: int | str
    keywords: str
    view: int | str | None = None  # None keeps the previous local selection

    @property
    def icon(self):
        if self.key in ("circle", "construction", "ute"):
            return "circle"
        if isinstance(self.target, int):
            return WORKSPACE_GLYPHS[self.target]
        return {"me3": WORKSPACE_GLYPHS[1], "home": "overview"}.get(self.target, self.target)


MAS = "Machine asynchrone"
ME3 = "Études ME3"
PWM = "Électronique de puissance"
FOC = "Commande vectorielle"
FEM = "Électromagnétisme"
EV = "Traction électrique"
OPT = "Études avancées"
LAB = "Laboratoire 3D"
EDU = "Académie"

ROUTES = (
    Route("home", "Accueil", "Session", "home", "tableau de bord historique favoris"),
    Route("id", "Identification", MAS, 0, "MAS essais CSV mesures banc schéma équivalent Γ Rs Lm"),
    Route("circuit", "Schéma équivalent", MAS, 0, "Γ stator rotor Rs R2 Lm paramètres", "circuit"),
    Route("circle", "Diagramme du cercle", MAS, "me3", "TD5 courant glissement g MAS", 0),
    Route("construction", "Construction du cercle", MAS, "me3", "droites glissement", "construction"),
    Route("ute", "Méthode UTE", MAS, "me3", "cercle essais puissance utile", 4),
    Route("envelope", "Enveloppe couple–vitesse", MAS, 1, "V/f défluxage variateur limites"),
    Route("efficiency", "Rendement et pertes", MAS, 2, "η pertes Joule carte"),
    Route("start", "Démarrage", ME3, "me3", "direct étoile triangle Y Δ paliers", 3),
    Route("rheostat", "Rhéostat rotorique", ME3, "me3", "résistance rotor bobiné Rh", "rh"),
    Route("brake", "Freinage et quadrants", ME3, "me3", "génératrice récupération contre courant", 2),
    Route("curves", "Influence des paramètres", ME3, "me3", "caractéristiques comparaison fréquence tension", 1),
    Route("tp3", "TP3 virtuel", ME3, "me3", "mesures identification essais rotor", 5),
    Route("pwm", "Onduleur MLI", PWM, "pwm", "pont triphasé PWM modulation"),
    Route("switch", "États de commutation", PWM, "pwm", "vecteur formes d’onde αβ", "step"),
    Route("modulation", "SPWM et SVPWM", PWM, "pwm", "modulation largeur impulsion", "modulation"),
    Route("foc", "Studio FOC", FOC, "foc", "architecture simulation dynamique scénarios"),
    Route("speed", "Vitesse et couple", FOC, "foc", "échelon charge régulation PI", 0),
    Route("currents", "Courants dq", FOC, "foc", "PI régulateurs id iq", 2),
    Route("flux", "Flux et observateur", FOC, "foc", "estimation rotor ψ", 6),
    Route("compare", "Comparer les commandes", FOC, "foc", "référence PI comparaison", "compare"),
    Route("vectors", "Vecteurs électriques", FOC, "foc", "Park Clarke αβ dq", "vectors"),
    Route("winding", "Bobinage", FEM, 5, "FMM harmoniques encoches"),
    Route("fem", "Studio FEMM", FEM, "fem", "étude champ conception"),
    Route("geometry", "Géométrie FEMM", FEM, "fem", "coupe stator rotor", 0),
    Route("material", "Matériaux", FEM, "fem", "fer cage", "material"),
    Route("solver", "Calcul et cartographie", FEM, "fem", "solveur statique configuration FEMM archives", "solver"),
    Route("gap", "Entrefer FEM", FEM, "fem", "sondes harmoniques spectre champ archives", 1),
    Route("mesh", "Maillage et sondes", FEM, "fem", "triangles carte B", 2),
    Route("fit", "Identification FEMM", FEM, "fem", "ajustement impédance", 3),
    Route("transfer", "Transfert vers FOC", FEM, "fem", "comparaison commande cage", "transfer"),
    Route("vehicle", "Véhicule et cycles", EV, 3, "configuration transmission WLTC"),
    Route("power", "Puissances", EV, 3, "cycle demande", 0),
    Route("motor", "Couple moteur", EV, 3, "traction", 1),
    Route("battery", "Batterie", EV, 3, "SOC courant pack", 2),
    Route("balance", "Bilan énergétique", EV, 3, "Wh énergie consommation", 3),
    Route("forward", "Dynamique directe", EV, 3, "limites vitesse atteinte", "forward"),
    Route("thermal", "Thermique", EV, 4, "échauffement température"),
    Route("optim", "Optimisation", OPT, 6, "front Pareto contraintes objectifs"),
    Route("sweep", "Analyse paramétrique", OPT, 6, "balayage", "sweep"),
    Route("lab", "Inspection 3D", LAB, 8, "composants vue coupe"),
    Route("machine", "Machine électrique", LAB, 8, "moteur MAS", 0),
    Route("explode", "Vue éclatée", LAB, 8, "assemblage", "explode"),
    Route("drive", "Groupe motopropulseur", LAB, 8, "chaîne véhicule", 1),
    Route("course", "Cours ME3", EDU, 7, "leçons théorie TD TP"),
    Route("discover", "Parcours découverte", EDU, 7, "histoire défis", "open_discovery"),
    Route("slip", "Expérience de glissement", EDU, 7, "machine asynchrone", "open_slip_lab"),
)
INDEX = {r.key: r for r in ROUTES}
DEFAULT = {r.target: r.key for r in ROUTES if r.view is None}
CATEGORIES = tuple(dict.fromkeys(r.category for r in ROUTES[1:]))
