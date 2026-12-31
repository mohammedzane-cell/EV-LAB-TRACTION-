"""Valide les ancrages du rapport dans la révision étudiée."""

import ast
import csv
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

A = Path(__file__).resolve().parent
D = A.parent
repo = D.parents[3]
src = repo / "src/evlab"
symbols = {}
with (A / "inventaire_sources.csv").open("w", encoding="utf-8-sig", newline="") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(
        ["Source", "Lignes", "Classes, fonctions et méthodes définies (ligne)"]
    )
    for path in sorted(src.rglob("*")):
        if (
            path.suffix not in (".py", ".qml", ".md", ".svg", ".ktx", ".qss")
            or not path.is_file()
        ):
            continue
        text = path.read_text(encoding="utf-8-sig") if path.suffix != ".ktx" else ""
        refs = defaultdict(list)
        if path.suffix == ".py":
            for obj in ast.walk(ast.parse(text)):
                if isinstance(
                    obj, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                ):
                    refs[obj.name].append(obj.lineno)
        symbols[path] = refs
        out.writerow(
            [
                path.relative_to(repo),
                len(text.splitlines()) if text else "",
                " · ".join(
                    f"{n} ({i})"
                    for i, n in sorted((i, n) for n in refs for i in refs[n])
                ),
            ]
        )


def read(path, sep=","):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.reader(f, delimiter=sep))


def save(path, rows, sep=","):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, delimiter=sep, lineterminator="\n").writerows(rows)


def headings(path):
    return [part.splitlines()[0].split("|") for part in path.read_text().split("@")[1:]]


old = headings(D.parent / "appendices/texte.txt")
new = headings(A / "texte.txt")
sections = {}
numbers = Counter()
for n, (k, title) in enumerate(new, 1):
    numbers[k] += 1
    sections[n] = (
        k
        + ("" if k in "ABCD" and numbers[k] == 1 else "." + str(numbers[k]))
        + "  "
        + title
    )

rows = read(D.parent / "technical_traceability_matrix.csv")
rows[0][2] = "Implémentation · socle 8cd76d0 ou extension ME3 58c5b45"
for row in rows[1:]:
    n = 1 + new.index(old[int(row[-1]) - 1])
    row[-2:] = [sections[n], n]
extra = [
    (
        7,
        "core/me3:Circle",
        "Lieu complexe et règle, I et facteur de puissance",
        "me3",
        "Contrôlé sur deux schémas",
    ),
    (
        9,
        "core/me3:slip_for_output",
        "Essais à tension réduite et recherche de Pu",
        "me3",
        "Approximation graphique, écart de bilan visible",
    ),
    (
        10,
        "core/me3:optimum",
        "Rapport de phase et optimalité du départ",
        "me3",
        "Rotor bobiné, modèle linéaire",
    ),
    (
        12,
        "core/me3:stages",
        "Seuils de couple et trapèzes en vitesse",
        "me3",
        "Quasi stationnaire, voir aussi II.10",
    ),
    (
        11,
        "core/me3:curves",
        "V/f plafonné et pertes séparées",
        "me3",
        "Linéaire, température imposée",
    ),
    (
        14,
        "core/me3:td5_generator",
        "Quadratique avec pertes fer et champ inversé",
        "me3",
        "Puissance nette, admissibilité mécanique à contrôler",
    ),
    (
        18,
        "gui/me3_lab:BenchEditor",
        "Tables et validation graphique du TP3",
        "gui_me3",
        "Démonstration synthétique, résidus III.5",
    ),
    (
        48,
        "io/transfer:preview",
        "Ajustement complexe et comparaison des commandes",
        "transfer",
        "Étalon, pas de calcul natif. VI.11–14",
    ),
    (
        47,
        "io/cage:sweep",
        "tools/me3_mesh.py et projection spatiale",
        "transfer",
        "Extraction testée, convergence native en attente",
    ),
]
course = read(repo / "docs/me3_traceability.csv", ";")
course[0] += ["Source extension", "Repère", "Page", "Preuve", "Portée"]
for gap, (n, loc, title, test, status) in zip(course[1:], extra, strict=True):
    path, func = loc.split(":")
    path = src / (path + ".py")
    ref = f"{path.relative_to(repo)} · {func} (l. {symbols[path][func][0]})"
    tc = f"tests/test_{test}.py"
    cases = [
        x
        for x in ET.parse(A / "regression.xml").findall(".//testcase")
        if x.get("classname") == "tests.test_" + test
    ]
    assert cases and all(len(x) == 0 for x in cases)
    rows.append(
        [
            "ME3",
            gap[0],
            ref,
            gap[1],
            title,
            tc,
            f"{len(cases)} réussis · {status}",
            sections[n],
            n,
        ]
    )
    gap.extend([ref, sections[n], n, tc, status])
save(D / "technical_traceability_matrix.csv", rows)
save(D / "cours_ME3.csv", course, ";")
