"""Tab 8 · Cours (pytest-qt, offscreen): pages, « ? » buttons, F1, Aide menu, links, answers, search, live values."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTabBar

from evlab.gui import main_window as mw
from evlab.gui import theme
from evlab.gui.main_window import MainWindow
from evlab.gui.tab_cours import TITLE, CoursTab
from evlab.io import cours

TIMEOUT = 60_000


@pytest.fixture
def win(qtbot):
    w = MainWindow(theme_name="light")
    qtbot.addWidget(w)
    w.resize(1280, 720)
    w.show()
    qtbot.waitExposed(w)
    return w


def _shown(qtbot, w, action, slug):
    with qtbot.waitSignal(w.course.page_shown, timeout=TIMEOUT, check_params_cb=lambda s: s == slug):
        action()
    assert w.course.current == slug and w.tabs.currentIndex() == mw.COURSE_INDEX


def test_tab_8_is_the_course(win):
    assert win.tabs.count() == 9 and win.tabs.widget(mw.COURSE_INDEX).title == TITLE == "8 · Cours"
    assert isinstance(win.course, CoursTab)
    assert [win.course.toc.topLevelItem(k).text(0) for k in range(win.course.toc.topLevelItemCount())] == \
        [p.title for p in cours.PAGES]
    assert win.course.browser.openLinks() is False and win.course.browser.openExternalLinks() is False


@pytest.mark.parametrize("k", range(7))
def test_each_help_button_opens_its_page(qtbot, win, k):
    assert len(win.help_buttons) == 7 and win.tabs.tabBar().tabButton(mw.COURSE_INDEX, QTabBar.ButtonPosition.RightSide) is None
    btn = win.help_buttons[k]
    assert btn.text() == "?" and win.tabs.widget(k).title in btn.toolTip()
    _shown(qtbot, win, btn.click, cours.page_for_tab(cours.TABS[k]).slug)
    assert win.statusBar().currentMessage() == f"Cours : {cours.page_for_tab(cours.TABS[k]).title}"


@pytest.mark.parametrize("k", (0, 3, 6))
def test_f1_opens_the_page_of_the_current_tab(qtbot, win, k):
    win.tabs.setCurrentIndex(k)
    qtbot.wait(50)
    _shown(qtbot, win, lambda: qtbot.keyClick(win, Qt.Key.Key_F1), cours.page_for_tab(cours.TABS[k]).slug)
    assert win.act_course_tab.shortcut().toString() == "F1"


def test_help_menu_opens_the_course(qtbot, win):
    menus = [a.text() for a in win.menuBar().actions()]
    assert menus == ["Fichier", "Affichage", "Aide"]
    aide = [a for a in win.menuBar().actions() if a.text() == "Aide"][0].menu()
    assert [a.text() for a in aide.actions()] == ["Cours", "Cours de l'onglet affiché"]
    _shown(qtbot, win, win.act_course.trigger, "introduction")
    assert win.course_for_current_tab() is False  # F1 on tab 8 itself stays where it is


def test_page_shows_the_examples_and_no_placeholder(qtbot, win):
    _shown(qtbot, win, lambda: win.open_course("identification"), "identification")
    text = win.course.browser.toPlainText()
    assert "{{" not in text and "???" not in text
    assert "Exemple — fichiers démo bruités (R1 = 0,40 Ω)." in text
    assert "1,77 Ω" in text and "2,000 Ω" in text  # noisy value and noise-free value


def test_answers_show_and_hide(qtbot, win):
    _shown(qtbot, win, lambda: win.open_course("identification"), "identification")
    c = win.course
    assert "on mesure 2·R_s" not in c.browser.toPlainText().replace("\n", " ")
    with qtbot.waitSignal(c.page_shown, timeout=TIMEOUT):
        assert c.follow("evlab://reponse/identification/1")
    assert "on mesure 2·R_s" in c.browser.toPlainText().replace("\n", " ")
    assert c.ouvertes["identification"] == {1}
    with qtbot.waitSignal(c.page_shown, timeout=TIMEOUT):
        c.follow("evlab://reponse/identification/1")
    assert "on mesure 2·R_s" not in c.browser.toPlainText().replace("\n", " ")


def test_every_link_routes_to_its_target(qtbot, win):
    c = win.course
    _shown(qtbot, win, lambda: win.open_course(None), "introduction")
    for p in cours.PAGES:
        for url in cours.liens(cours.rendre(p.slug, win.session.motor)):
            kind, target = url.removeprefix("evlab://").split("/", 1)
            if kind == "reponse":
                continue  # tested above
            _shown(qtbot, win, lambda: (win.tabs.setCurrentIndex(mw.COURSE_INDEX), c.show_page(p.slug)), p.slug)
            if kind == "onglet":
                assert c.follow(url)
                assert win.tabs.currentIndex() == cours.TABS.index(target)
            else:
                _shown(qtbot, win, lambda: c.follow(url), target)
    win.tabs.setCurrentIndex(mw.COURSE_INDEX)  # a tab's messages show only while it is visible
    assert not c.follow("evlab://page/nulle")
    assert "Lien sans cible" in win.statusBar().currentMessage()


def test_live_values_follow_the_identified_motor(qtbot, win):
    _shown(qtbot, win, lambda: win.open_course("identification"), "identification")
    text = win.course.browser.toPlainText()
    assert "Moteur utilisé par la chaîne : moteur de référence." in text
    assert win.motor_text == "Moteur : TD5 Ex 1"  # the status bar keeps the motor's own label
    t1 = win.tabs.widget(0)
    t1.load_demo()
    t1.radios["both"].setChecked(True)
    with qtbot.waitSignal(win.course.page_shown, timeout=TIMEOUT):
        with qtbot.waitSignal(t1.identification_done, timeout=TIMEOUT):
            t1.identify()
    text = win.course.browser.toPlainText()
    assert "Moteur utilisé par la chaîne : Identification" in text and "(démo)" in text
    assert "moteur de référence." not in text.split("Avec votre moteur")[1]


def test_search_ignores_accents_and_highlights(qtbot, win):
    c = win.course
    _shown(qtbot, win, lambda: win.open_course("enveloppe"), "enveloppe")
    c.search.setText("DECROCHAGE")  # typed: textChanged → apply_search
    shown = [c.toc.topLevelItem(k).data(0, 0x0101) for k in range(c.toc.topLevelItemCount())
             if not c.toc.topLevelItem(k).isHidden()]
    assert shown == [s for s, _ in cours.rechercher("décrochage")]
    assert "enveloppe" in shown and "glossaire" in shown and len(shown) < len(cours.PAGES)
    hidden = [c.toc.topLevelItem(k).data(0, 0x0101) for k in range(c.toc.topLevelItemCount())
              if c.toc.topLevelItem(k).isHidden()]
    assert set(hidden) == {p.slug for p in cours.PAGES} - set(shown)
    assert len(c.browser.extraSelections()) == c._highlight() > 0
    assert "occurrence(s)" in c.lbl_search.text()
    assert c.apply_search("motinexistant") == [] and c.lbl_search.text() == "Aucune page trouvée"
    c.search.clear()
    assert all(not c.toc.topLevelItem(k).isHidden() for k in range(c.toc.topLevelItemCount()))
    assert c.browser.extraSelections() == []


def test_table_of_contents_jumps_to_sections(qtbot, win):
    c = win.course
    _shown(qtbot, win, lambda: win.open_course("identification"), "identification")
    top = [c.toc.topLevelItem(k) for k in range(c.toc.topLevelItemCount())][1]
    titles = [top.child(k).text(0) for k in range(top.childCount())]
    assert titles == ["Ce que fait cet onglet", "Lois et explications", "Hypothèses", "Avec votre moteur",
                      "Questions pour s'entraîner"]
    groups = top.child(1)
    assert [groups.child(k).text(0) for k in range(groups.childCount())] == \
        ["Essais", "Schéma équivalent", "Couple et puissances", "Ajustement par moindres carrés"]
    with qtbot.waitSignal(c.page_shown, timeout=TIMEOUT):
        c._toc_clicked(groups.child(3))
    assert c.browser.verticalScrollBar().value() > 0
    assert c.browser.textCursor().block().text() == "Ajustement par moindres carrés"
    assert not c.scroll_to("titre absent")


def test_theme_switch_restyles_the_page(qtbot, win):
    _shown(qtbot, win, lambda: win.open_course("bobinage"), "bobinage")
    with qtbot.waitSignal(win.course.page_shown, timeout=TIMEOUT):
        win.set_theme("dark")
    assert theme.palette("dark")["card"] in win.course.browser.styleSheet()
    assert theme.palette("dark")["info"] in win.course.browser.document().defaultStyleSheet()
    with qtbot.waitSignal(win.course.page_shown, timeout=TIMEOUT):
        win.set_theme("light")
    assert theme.palette("light")["card"] in win.course.browser.styleSheet()


def test_sidebar_replaces_the_tab_bar_and_fits_the_minimum_window(qtbot):
    """EV-LAB shell: the tab bar is hidden, the sidebar navigates; at the minimum size it is compact and complete."""
    w = MainWindow(theme_name="light")
    qtbot.addWidget(w)
    w.resize(*mw.MIN_SIZE)
    w.show()
    qtbot.waitExposed(w)
    qtbot.wait(50)
    assert not w.tabs.tabBar().isVisible()
    assert len(w.nav_buttons) == w.tabs.count() == 9
    assert w.sidebar_compact() and w.sidebar.width() == mw.SIDEBAR_COMPACT
    bottom = w.centralWidget().height()
    for k, btn in enumerate(w.nav_buttons):
        assert btn.isVisible() and btn.mapTo(w.centralWidget(), btn.rect().bottomLeft()).y() <= bottom
        btn.click()
        assert w.tabs.currentIndex() == k and btn.isChecked()
        assert w.ws_title.text() == mw.workspace_label(w.tabs.widget(k).title)[1]
    w.resize(1600, 900)
    qtbot.wait(50)
    assert not w.sidebar_compact()  # wide window: the full sidebar comes back (automatic mode)
    w.btn_collapse.click()
    assert w.sidebar_compact()  # an explicit choice is kept
    w.resize(1700, 950)
    qtbot.wait(50)
    assert w.sidebar_compact()


# --- course PDF (Fichier → Exporter le cours en PDF) ----------------------------------------------

def test_course_pdf_menu_entry(win):
    fichier = [a for a in win.menuBar().actions() if a.text() == "Fichier"][0].menu()
    assert "Exporter le cours en PDF…" in [a.text() for a in fichier.actions()]
    assert mw.COURSE_PDF_NAME == "cours_EV-Traction_Lab.pdf"


def test_course_pdf_has_title_page_every_page_and_the_answers(qtbot, win, tmp_path):
    import datetime as dt

    pypdf = pytest.importorskip("pypdf")
    with qtbot.waitSignal(win.export_done, timeout=TIMEOUT) as b:
        out = win.export_course(tmp_path / mw.COURSE_PDF_NAME)
    assert b.args[0] == out and out.stat().st_size > 50_000
    assert win.statusBar().currentMessage() == f"Cours exporté : {out}"
    reader = pypdf.PdfReader(str(out))
    pages = [" ".join(p.extract_text().split()) for p in reader.pages]  # wrapped lines and tabs → one space
    assert len(pages) > len(cours.PAGES)
    first = pages[0]
    for s in ("EV-LAB", "ELECTRIC TRACTION RESEARCH STUDIO", "École Nationale Polytechnique, Alger", "ME3", dt.date.today().strftime("%d/%m/%Y"),
              "moteur de référence"):
        assert s in first, s
    text = " ".join(pages)
    for p in cours.PAGES:
        assert cours.rendre(p.slug, None).splitlines()[0].removeprefix("# ").split(" : ")[0][:20] in text, p.slug
    assert text.count("Réponse.") == sum(cours.n_reponses(p.slug) for p in cours.PAGES) == 21
    assert "{{" not in text and "evlab://" not in text and "Voir la réponse »" not in text.split("Sommaire")[0]
    fonts = set()
    for page in reader.pages:
        for f in (page.get("/Resources") or {}).get("/Font", {}).values():
            fonts.add(str(f.get_object().get("/BaseFont")))
    assert fonts and all("DejaVu" in f for f in fonts), fonts


def test_course_pdf_failure_is_reported(qtbot, win, tmp_path):
    with qtbot.waitSignal(win.export_failed, timeout=TIMEOUT):
        assert win.export_course(tmp_path / "absent" / "cours.pdf") is None
    assert "Échec de l'export du cours" in win.statusBar().currentMessage()


def test_lab_compares_slips_from_course_and_reproduces_export(win, qtbot, tmp_path):
    import json
    import math
    from dataclasses import replace

    from evlab.core import circuit
    from evlab.core.session import MotorParams

    _shown(qtbot, win, lambda: win.open_course(None), "introduction")
    win.course.btn_slip_lab.click()
    lab = win.course.slip_lab
    assert lab.isVisible() and win.course.current == "atelier"

    # The default reference machine at synchronism and locked rotor.
    assert lab.points[0].torque == 0.0
    assert lab.table.item(0, 0).text() == "1500,0"
    assert lab.points[1].omega_mech == 0.0
    assert lab.points[1].p_mech == 0.0
    assert lab.points[1].p_cu2 == pytest.approx(lab.points[1].p_gap)
    lab.procedure.setCurrentIndex(1)
    lab.slips[1].setValue(50)
    motor = win.session.motor
    td5_max = 3 * motor.v_phase**2 / (2 * motor.x_leak * (2 * math.pi * motor.f_rated / motor.pole_pairs))
    assert lab.points[1].torque == pytest.approx(td5_max)
    assert lab.markers[1].getData()[1] == pytest.approx([td5_max])

    lab.procedure.setCurrentIndex(2)
    assert lab.points[1].p_in < 0 < lab.points[0].p_in
    win.session.set_motor(replace(motor, r1=0.4, r2p=2.2, source="Essai A/B", is_demo=True))
    win.course.on_motor_changed()
    assert "Essai A/B (démo)" in lab.supply.text()
    assert lab.points[1].p_cu1 > 0
    lab.slips[0].setValue(-2.75)
    path = tmp_path / "deux_points.json"
    lab.save_points(str(path))
    data = json.loads(path.read_text(encoding="utf-8"))
    restored = MotorParams(**data["motor"])
    assert restored == win.session.motor
    assert data["schema"] == "evlab.slip-comparison.v1" and data["units"]["omega_mech"] == "rad/s"
    for key, expected_slip in (("A", -0.0275), ("B", -0.05)):
        op = data["points"][key]
        assert op["slip"] == expected_slip
        replay = circuit.operating_point(restored, op["slip"])
        assert op == pytest.approx(vars(replay))
        assert op["p_in"] == pytest.approx(op["p_cu1"] + op["p_fe"] + op["p_cu2"] + op["p_mech"])
    lab.close()
    win.course.btn_slip_lab.click()
    assert win.course.slip_lab is lab and lab.slips[0].value() == -2.75
    with pytest.raises(OSError):
        lab.save_points(str(tmp_path / "unavailable" / "x.json"))


def test_prediction_precedes_observation_and_exports_the_same_trial(qtbot, tmp_path):
    import json
    from dataclasses import replace

    from evlab.core.session import Session
    from evlab.gui.cours_glissement import SlipLab

    session = Session()
    lab = SlipLab(session)
    qtbot.addWidget(lab)
    lab.refresh_motor()
    lab.show()
    lab.procedure.setCurrentIndex(lab.procedure.findData("terminal_flow"))
    assert not lab.table.isVisible() and not lab.plot.isVisible()
    assert not lab.verify.isEnabled() and not lab.btn_export.isEnabled()
    with pytest.raises(ValueError):
        lab.save_points(str(tmp_path / "pending.json"))
    assert not (tmp_path / "pending.json").exists()
    # A negative torque can coexist with positive terminal electrical power.
    for slip_b, observed in ((-0.5, "absorbed"), (-5.0, "returned")):
        lab.slips[1].setValue(slip_b)
        assert lab.answer is None and not lab.reflection.text()
        lab.prediction.setCurrentIndex(lab.prediction.findData("returned"))
        lab.verify.click()
        assert lab.table.isVisible() and lab.plot.isVisible() and lab.btn_export.isEnabled()
        b = lab.points[1]
        assert b.torque < 0 and (b.p_in > 0) == (observed == "absorbed")
        assert b.p_in == pytest.approx(b.p_mech + b.p_fe + b.p_cu1 + b.p_cu2)
        lab.reflection.setText("Interprétation de l'étudiant")
        lab.refresh_motor()  # same motor, same trial when the dialogue is reopened
        path = tmp_path / f"trial_{slip_b}.json"
        lab.save_points(str(path))
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["points"]["B"]["slip"] == pytest.approx(slip_b / 100)
        assert data["guided_trial"] == {
            "question": "terminal_active_power_direction_at_B",
            "prediction": "returned", "observed": observed, "agrees": observed == "returned",
            "learner_explanation": "Interprétation de l'étudiant",
        }
    session.set_motor(replace(session.motor, r1=0.5))
    lab.refresh_motor()
    assert not lab.btn_export.isEnabled() and not lab.reflection.text()
    lab.procedure.setCurrentIndex(0)
    assert not lab.challenge.isVisible() and lab.table.isVisible()
    lab.save_points(str(path))
    assert "guided_trial" not in json.loads(path.read_text(encoding="utf-8"))


def test_visitor_discovery_answers_resume_and_open_real_labs(qtbot, win):
    from evlab.gui.cours_decouverte import EXHIBITS

    win.show_workspace(mw.COURSE_INDEX)
    win.course.btn_discovery.click()
    tour = win.course.discovery
    assert tour.isVisible() and tour.index == 0 and "1859" in tour.body.text()
    tour.choices.button(0).click()
    assert "À reconsidérer" in tour.feedback.text()
    tour.choices.button(1).click()
    assert tour.feedback.text().startswith("Exact")
    tour.next.click()
    assert tour.index == 1 and not tour.feedback.isVisible()
    tour.choices.button(0).click()
    assert "fréquence électrique" in tour.feedback.text()
    with qtbot.waitSignal(win.course.open_tab) as signal:
        tour.launch.click()
    assert signal.args == ["rendement"]
    assert win.tabs.currentIndex() == cours.TABS.index("rendement") and not tour.isVisible()
    win.show_workspace(mw.COURSE_INDEX)
    win.course.btn_discovery.click()
    assert tour.index == 1 and tour.choices.checkedId() == 0
    tour.next.click()
    tour.choices.button(1).click()
    assert tour.feedback.text().startswith("Exact") and "freins" in tour.feedback.text()
    assert all(stop.lab in cours.TABS for stop in EXHIBITS)
    tour.station_group.button(0).click()
    assert tour.choices.checkedId() == 1 and tour.feedback.text().startswith("Exact")
    win.set_theme("dark")
    assert not tour.strip.grab().isNull()
    tour.station_group.button(2).click()
    tour.next.click()
    assert not tour.isVisible() and win.tabs.currentIndex() == mw.COURSE_INDEX
    qtbot.waitUntil(lambda: win.course.ex is not None, timeout=TIMEOUT)
