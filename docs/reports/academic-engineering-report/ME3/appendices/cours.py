"""Confronter l’audit de la première édition et les preuves ME3."""

import ast
import csv
from pathlib import Path
import xlsxwriter

root = Path(__file__).resolve().parents[1]
tree = ast.parse((root.parent / "appendices/audit_cours.py").read_text())
old = next(
    ast.literal_eval(a.value)
    for a in tree.body
    if isinstance(a, ast.Assign) and getattr(a.targets[0], "id", None) == "topics"
)
new = [
    (
        "Partiel",
        "38–46, 64",
        "Anatomie en coupe et rotor à cage. Bagues et balais représentés par leur fonction électrique.",
    ),
    (
        "Partiel",
        "4–5, 10, 47, 75",
        "Rapport à vide et circulation du courant rotorique. Pas d’essai virtuel dédié à la tension secondaire à vide.",
    ),
    (
        "Partiel",
        "4–5, 10, 39–40",
        "Chute statorique, f.é.m. induite et report de résistance. Déduction par phase abrégée.",
    ),
    (
        "Partiel",
        "4, 8, 15–17",
        "Deux positions de la branche magnétisante. Réduction matricielle des enroulements abrégée.",
    ),
    (
        "Traité",
        "4–7, 14, 22–23",
        "Bilan de puissance, rendement et conventions de signe. Distinguer arbre, entrefer et bus.",
    ),
    ("Traité", "5, 7, 10–11", "Thévenin, glissement critique et sommet des courbes."),
    (
        "Traité",
        "7–8",
        "Cercle par homographie, construction auxiliaire et contrôle numérique du TD5.",
    ),
    (
        "Partiel",
        "7–9",
        "Axes et projections de puissance. Les hauteurs UTE restent approchées et ne décomposent pas toutes les pertes.",
    ),
    (
        "Partiel",
        "7–10",
        "Synchronisme, blocage, limite infinie et point critique. Le vide réel avec frottements reste distinct du synchronisme.",
    ),
    (
        "Traité",
        "9",
        "Droites et correction de centre. Résolution à 3,5 kW avec contrôle de cohérence.",
    ),
    (
        "Traité",
        "7–11",
        "Lecture du cercle et courbes synchronisées. La table analytique utilise le circuit exact.",
    ),
    (
        "Traité",
        "10–11, 75",
        "Résistance externe, température, effet de la tension et étude à trois fréquences.",
    ),
    (
        "Partiel",
        "15–19",
        "Régression à vide, sans entraînement externe au synchronisme.",
    ),
    ("Traité", "9, 15–16", "Essai réduit et report linéaire à la tension nominale."),
    (
        "Partiel",
        "17–19",
        "Tables éditables et résidus. Données de synthèse, sans banc instrumenté.",
    ),
    ("Traité", "5, 14, 18–19", "Signes et dépouillement à deux ou trois wattmètres."),
    (
        "Traité",
        "10, 12–13, 75",
        "Seuils, rapport de transformation, commutations et énergies en régime quasi stationnaire.",
    ),
    (
        "Partiel",
        "13",
        "Étoile-triangle et tension imposée réduite. Une résistance statorique série distincte demanderait de recalculer sa chute en charge.",
    ),
    (
        "Traité",
        "14",
        "Permutation à vitesse conservée, flux de puissance et point après inversion. Pas de transitoire de commutation.",
    ),
    (
        "Traité",
        "14",
        "Deux solutions, puissance nette, branche accessible près du synchronisme. Aucune qualification mécanique de survitesse.",
    ),
]
rows = [
    [
        "Section",
        "Cours (PDF)",
        "Objet",
        "Édition initiale",
        "Édition ME3",
        "Folio ME3",
        "Justification et domaine de validité",
    ]
]
rows += [r[:4] + list(v) for r, v in zip(old, new, strict=True)]
book = xlsxwriter.Workbook(root / "Verification_ME3.xlsx")
title = book.add_format(
    dict(
        font_name="Calibri Light",
        font_size=17,
        font_color="white",
        bg_color="#15385B",
        valign="vcenter",
        indent=1,
    )
)
head = book.add_format(
    dict(font_color="white", bold=True, bg_color="#186097", valign="vcenter", indent=1)
)
body = [
    book.add_format(
        dict(
            text_wrap=True,
            font_size=10,
            valign="vcenter",
            font_color="#182C40",
            bg_color=c,
            indent=1,
        )
    )
    for c in ["#FFFFFF", "#EDF5FB"]
]
for name, heading, data, widths in [
    (
        "Cours MAS",
        "ME3    /    K. Boughrara    ·    Machine asynchrone, p. 82–135",
        rows,
        [14, 15, 36, 17, 17, 19, 74],
    ),
    (
        "Travaux",
        "TD5, TP3 et extensions    /    Priorités et contrôles",
        list(
            csv.reader(
                (root / "cours_ME3.csv").open(encoding="utf-8-sig"), delimiter=";"
            )
        ),
        [21, 27, 26, 32, 22, 38, 46, 32, 10, 28, 38],
    ),
    (
        "Sources",
        "EV-LAB TRACTION    /    Registre des 96 fonctions étudiées",
        list(
            csv.reader(
                (root / "technical_traceability_matrix.csv").open(encoding="utf-8-sig")
            )
        ),
        [18, 37, 65, 28, 38, 36, 31, 34, 12],
    ),
]:
    sh = book.add_worksheet(name)
    sh.hide_gridlines(2)
    sh.freeze_panes(3, 2)
    sh.set_landscape()
    sh.set_paper(8)
    sh.fit_to_pages(1, 0)
    sh.repeat_rows(0, 2)
    sh.set_row(0, 39)
    sh.merge_range(0, 0, 0, len(widths) - 1, heading, title)
    sh.set_row(2, 30)
    sh.autofilter(2, 0, len(data) + 1, len(widths) - 1)
    for j, w in enumerate(widths):
        sh.set_column(j, j, w)
    for i, row in enumerate(data, 2):
        if i > 2:
            sh.set_row(i, 60 if name != "Sources" else 76)
        sh.write_row(i, 0, row, head if i == 2 else body[i % 2])
book.close()
