"""EV-LAB shell. The nine course indices stay stable alongside lazy, persistent studios."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QThreadPool, Signal
from PySide6.QtGui import QAction, QActionGroup, QFont, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QProgressBar,
    QScrollArea,
    QMessageBox,
    QSizePolicy,
    QStackedWidget,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from evlab import __version__
from evlab.gui.experience import Experience
from evlab.gui.routes import DEFAULT, ROUTES
from evlab.core.session import Session
from evlab.gui.studios import StudioPage, STUDIOS, choose_destination
from evlab.gui import glyphs, theme
from evlab.gui.dashboard import Dashboard
from evlab.gui.tab_cours import CoursTab
from evlab.gui.tab_efficiency import EfficiencyTab
from evlab.gui.tab_envelope import EnvelopeTab
from evlab.gui.tab_identification import IdentificationTab
from evlab.gui.tab_lab3d import Lab3DTab
from evlab.gui.tab_optimisation import OptimisationTab
from evlab.gui.tab_thermal import ThermalTab
from evlab.gui.tab_vehicle import VehicleTab
from evlab.gui.tab_winding import WindingTab
from evlab.gui.widgets import ElidedLabel, chip, empty_state, external_legends, flexible_plots, inspect_plots
from evlab.gui.workers import CoreWorker, collect_garbage_in_gui_thread
from evlab.io import cours

PRODUCT = "EV-LAB TRACTION"
PRODUCT_SUBTITLE = "Electric Machines & Electric Mobility Research Studio"
# Keep the desktop window identifier used by existing launchers and smoke checks.
WINDOW_TITLE = "EV-LAB · Electric Traction Research Studio — ENP Alger, ME3"
MIN_SIZE = (1100, 650)  # logical px: every tab stays usable down to this size (left panels scroll)
DEFAULT_SIZE = (1280, 800)
SMALL_SCREEN = (1440, 900)  # available screen below this: open maximised (e.g. 1366×768, 1920×1080 at 150 %)

TAB_CLASSES = (
    IdentificationTab,
    EnvelopeTab,
    EfficiencyTab,
    VehicleTab,
    ThermalTab,
    WindingTab,
    OptimisationTab,
    CoursTab,
    Lab3DTab,
)
COURSE_PDF_NAME = "cours_EV-Traction_Lab.pdf"  # file name kept: links and scripts already use it
COURSE_INDEX = 7  # « 8 · Cours »; tab k < 7 is explained by cours.TABS[k]
LAB3D_INDEX = 8  # « 9 · Labo 3D »


CAPTIONS = (
    "Schéma équivalent en Γ identifié à partir des essais DC, à vide, rotor bloqué et en charge",
    "Enveloppe couple–vitesse du moteur identifié, sous loi V/f puis défluxage",
    "Carte de rendement η(C, n) et pertes du schéma équivalent, dans l'enveloppe",
    "Véhicule dimensionné pour ce moteur : effort à la roue, cycle WLTC, énergie et récupération",
    "Échauffement du bobinage et de la carcasse sur cycles enchaînés, durée de vie de l'isolant",
    "Bobinage triphasé : facteurs de bobinage, FMM et ses harmoniques, f.é.m., champ tournant",
    "Rapport, loi V/f, marge et rebobinage optimisés sur les modèles testés (front de Pareto)",
    "Les lois de chaque espace de travail, dans la notation du cours, avec les nombres de l'application",
    "Moteur et chaîne de traction en 3D, animés par le cycle simulé : vitesses, puissances, SOC, températures",
)
SIDEBAR_WIDTH = 260  # px, expanded
SIDEBAR_COMPACT = 60  # px, icons only
MOTOR_CONTEXT_WIDTH = 300  # px: the motor label of the header is elided beyond (full text in its tooltip)
AUTO_COMPACT_BELOW = 1320  # window width (px) under which the sidebar starts compact (laptops keep their workspace width)
# hint shown over a workspace's plots while they are empty: the next action (empty state)
EMPTY_HINTS = {
    0: "Chargez les essais (ou « Charger la démo »), puis « Identifier ».",
    1: "Calcul de l'enveloppe en cours, ou réglages du variateur invalides.",
    3: "« Simuler le cycle » trace la vitesse et la puissance batterie.",
    4: "« Calculer les températures » : le cycle de l'onglet 4 alimente le modèle.",
    5: "Choisissez un bobinage valide (Z, 2p, pas y).",
    6: "Simulez d'abord le cycle (onglet 4), puis « Lancer l'optimisation ».",
}


def workspace_label(title: str) -> tuple[str, str]:
    """« 4 · Véhicule & WLTC » → ("04", "Véhicule & WLTC")."""
    num, _, name = title.partition(" · ")
    return f"{int(num):02d}", name


class WorkspaceStack(QTabWidget):
    """The workspace pages: a QTabWidget whose bar is hidden (the sidebar navigates).

    Qt still counts a hidden tab bar in QTabWidget.minimumSizeHint; here the minimum is that of the
    pages alone, so the bar that is never shown does not raise the minimum window size.
    """

    def minimumSizeHint(self):  # noqa: N802 (Qt API)
        if self.tabBar().isVisibleTo(self):
            return super().minimumSizeHint()
        w = h = 0
        for k in range(self.count()):
            hint = self.widget(k).minimumSizeHint()
            w, h = max(w, hint.width()), max(h, hint.height())
        return QSize(w, h)


def opens_maximised(avail_width: int, avail_height: int) -> bool:
    """True on a small screen (available area below 1440 × 900 logical px): the window opens maximised."""
    return avail_width < SMALL_SCREEN[0] or avail_height < SMALL_SCREEN[1]


def tab_label(title: str) -> str:
    """Escape '&' so Qt shows it instead of treating it as a shortcut marker."""
    return title.replace("&", "&&")


class MainWindow(Experience, QMainWindow):
    """EV-Traction Lab main window."""

    export_done = Signal(object)  # Path of the written file
    export_failed = Signal(str)

    def __init__(self, session: Session | None = None, theme_name: str | None = None) -> None:
        """theme_name: "light" or "dark"; None: the theme remembered by QSettings (Affichage menu)."""
        super().__init__()
        theme.apply(QApplication.instance(), theme_name if theme_name is not None else theme.saved())
        collect_garbage_in_gui_thread()  # never in a worker thread: PySide would crash finalising Qt objects there
        self.session = session if session is not None else Session()
        self.setWindowTitle(WINDOW_TITLE)
        self.setWindowIcon(QIcon(glyphs.logo(theme.color("primary"), theme.color("text"), 64)))
        self.studios: dict[str, StudioPage] = {}
        self.studio_buttons = {}
        self._focused = False
        self.setMinimumSize(*MIN_SIZE)
        self.resize(*DEFAULT_SIZE)

        self.busy_bar = QProgressBar()
        self.busy_bar.setRange(0, 0)  # indeterminate
        self.busy_bar.setMaximumWidth(140)
        self.busy_bar.setMaximumHeight(8)
        self.busy_bar.setTextVisible(False)
        self.busy_bar.setVisible(False)
        self.statusBar().addPermanentWidget(self.busy_bar)
        self.statusBar().addPermanentWidget(QLabel("Python 3 · PySide6"))
        about = QToolButton()
        about.setText(f"EV-LAB  {__version__}    ·    ENP Alger  /  ME3")
        about.setAccessibleName("À propos d’EV-LAB TRACTION")
        about.setToolTip("À propos · version et disponibilité de FEMM")
        about.setAutoRaise(True)
        about.clicked.connect(self.about)
        self.statusBar().addPermanentWidget(about)

        self.tabs = WorkspaceStack()
        self.tabs.setDocumentMode(True)
        for cls in TAB_CLASSES:
            tab = cls(self.session)
            self.tabs.addTab(tab, tab_label(tab.title))
            if hasattr(tab, "status_message"):
                tab.status_message.connect(lambda msg, t=tab: self._status_from(t, msg))
            if hasattr(tab, "busy"):
                tab.busy.connect(self.busy_bar.setVisible)
            if hasattr(tab, "motor_published"):
                tab.motor_published.connect(self._on_motor_published)
        self.tabs.tabBar().hide()  # the sidebar navigates; the pages and their wiring stay as they were
        self.course = self.tabs.widget(COURSE_INDEX)
        self.course.open_tab.connect(self.open_tab)
        self._course_links: dict[int, QToolButton] = {}
        self.sidebar = self._build_sidebar()
        # Course APIs are indexed by lesson, independently of the visual grouping.
        self.help_buttons = [self._course_links[k] for k in range(COURSE_INDEX)]
        self.header = self._build_header()
        central = QWidget()
        central.setObjectName("central")
        row = QHBoxLayout(central)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self.sidebar)
        work = QWidget()
        work.setObjectName("workspace")
        col = QVBoxLayout(work)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        col.addWidget(self.header)
        pages = QWidget()
        pl = QVBoxLayout(pages)
        pl.setContentsMargins(10, 6, 10, 2)
        self.dashboard = Dashboard()
        self.dashboard.open_workspace.connect(self.show_workspace)
        inspect_plots(self.dashboard)
        self.dashboard.open_studio.connect(self.show_studio)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.tabs)
        self.pages.addWidget(self.dashboard)
        viewport = QScrollArea()
        viewport.setFrameShape(QFrame.Shape.NoFrame)
        viewport.setWidgetResizable(True)
        from evlab.gui.studios import InstrumentLayout
        surface = QWidget()
        fit = InstrumentLayout(surface)
        fit.setContentsMargins(0, 0, 0, 0)
        fit.addWidget(self.pages)
        viewport.setWidget(surface)
        pl.addWidget(viewport)
        col.addWidget(pages, 1)
        row.addWidget(work, 1)
        self.setCentralWidget(central)
        self.tabs.currentChanged.connect(self._on_workspace)
        self.tabs.currentChanged.connect(lambda _k: self._focus_page())
        external_legends(self.tabs)  # legends above the plots, never over a curve
        flexible_plots(self.tabs)
        inspect_plots(self.tabs)  # crosshair + readout in the axis units on every plot
        import pyqtgraph as pg

        for k, hint in EMPTY_HINTS.items():
            for pw in self.tabs.widget(k).findChildren(pg.PlotWidget):
                if pw is not self.tabs.widget(3).forward.plot:
                    empty_state(pw, hint)
        for pw in self.tabs.findChildren(pg.PlotWidget):
            theme.style_plot(pw)  # plots built after theme.apply: titles, ticks and axes of the design system
        self._build_menu()
        self._export_worker: CoreWorker | None = None
        self.group = "Groupe ME3"
        # tab 2 → tab 3: the efficiency map uses the drive settings and boundary of the envelope
        env_tab, eff_tab = self.tabs.widget(1), self.tabs.widget(2)
        if hasattr(env_tab, "envelope_done") and hasattr(eff_tab, "on_envelope"):
            env_tab.envelope_done.connect(eff_tab.on_envelope)
            if env_tab.envelope is not None:
                eff_tab.on_envelope(env_tab.envelope)
        # tabs 2, 3 → tab 4: the vehicle uses the envelope and the loss map; its cycle goes back to tab 3
        veh_tab = self.tabs.widget(3)
        veh_tab.simulation_done.connect(self._record_cycle)
        veh_tab.forward_done.connect(self.dashboard.record_forward)
        veh_tab.forward_invalidated.connect(self.dashboard.invalidate_forward)
        veh_tab.simulation_failed.connect(self.dashboard.status.setText)
        veh_tab.busy.connect(self.dashboard.set_busy)
        if hasattr(veh_tab, "on_envelope"):
            env_tab.envelope_done.connect(veh_tab.on_envelope)
            eff_tab.map_done.connect(veh_tab.on_map)
            veh_tab.loss_settings_provider = eff_tab.settings
            veh_tab.cycle_points.connect(eff_tab.set_cycle_points)
        # tab 4 → tab 5: the thermal model is fed by the cycle losses
        th_tab = self.tabs.widget(4)
        if hasattr(th_tab, "on_cycle") and hasattr(veh_tab, "simulation_done"):
            veh_tab.simulation_done.connect(th_tab.on_cycle)
        # tabs 4, 5, 6 → tab 9: the 3D scenes follow the winding, the cycle, the battery and the temperatures
        lab = self.tabs.widget(LAB3D_INDEX)
        win_tab = self.tabs.widget(5)
        if hasattr(lab, "on_cycle"):
            veh_tab.simulation_done.connect(lab.on_cycle)
            veh_tab.battery_done.connect(lab.on_battery)
            veh_tab.forward_done.connect(lab.on_forward)
            veh_tab.forward_invalidated.connect(lab.invalidate_forward)
            veh_tab.forward_inspect_requested.connect(lambda _index: self.show_workspace(LAB3D_INDEX))
            veh_tab.forward_inspect_requested.connect(lab.inspect_forward)
            th_tab.thermal_done.connect(lambda r: lab.on_thermal(r, th_tab.cycle[0] if th_tab.cycle else None))
            win_tab.winding_changed.connect(lab.on_winding)
            win_tab.winding_changed.connect(self.update_sources)
            env_tab.envelope_done.connect(self.update_sources)
            eff_tab.map_done.connect(self.update_sources)
            lab.foc_button.show()
            lab.foc_button.clicked.connect(lambda: eff_tab.open_foc(show_motor=True, winding=lab.winding))
            lab.thermal_request = th_tab.compute
            if win_tab.winding is not None:
                lab.on_winding(win_tab.winding)
            if veh_tab.result is not None:
                lab.on_battery(veh_tab.battery_result)
                lab.on_cycle(veh_tab.result)
        # tab 7: the optimisation problem is assembled from tabs 1–5; a chosen design goes back to them
        opt_tab = self.tabs.widget(6)
        if hasattr(opt_tab, "problem_provider"):
            opt_tab.problem_provider = self.optimisation_problem
            opt_tab.load_design.connect(self.load_design)
        self._compact_user: bool | None = None  # None: automatic (by window width)
        self._style_shell()
        self.setup_experience()
        self._routing = True
        self._on_workspace(self.tabs.currentIndex())
        self._routing = False
        self.refresh_status()
        self.tabs.setFocus()  # the window opens on the workspace, not on a sidebar button

    # --- shell: sidebar and header -------------------------------------------------

    def _build_sidebar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("sidebar")
        bar.setFixedWidth(SIDEBAR_WIDTH)
        lay = QVBoxLayout(bar)
        lay.setContentsMargins(0, 14, 0, 10)
        lay.setSpacing(0)
        brand = QHBoxLayout()
        brand.setContentsMargins(14, 0, 10, 6)
        brand.setSpacing(10)
        self.logo = QLabel()
        self.logo.setFixedSize(30, 30)
        brand.addWidget(self.logo, 0, Qt.AlignmentFlag.AlignTop)
        words = QVBoxLayout()
        words.setSpacing(0)
        self.wordmark = QLabel(PRODUCT)
        self.wordmark.setObjectName("wordmark")
        wf = self.wordmark.font()
        wf.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 97)
        self.wordmark.setFont(wf)
        self.subtitle = QLabel("MACHINES ÉLECTRIQUES\nET MOBILITÉ")
        self.subtitle.setObjectName("subtitle")
        f = self.subtitle.font()
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.2)
        self.subtitle.setFont(f)
        words.addWidget(self.wordmark)
        words.addWidget(self.subtitle)
        brand.addLayout(words, 1)
        lay.addLayout(brand)
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.btn_home = QToolButton()
        self.btn_home.setObjectName("navItem")
        self.btn_home.setText("Vue d’ensemble")
        self.btn_home.setAccessibleName("Vue d’ensemble de la session")
        self.btn_home.setToolTip("Vue d’ensemble de la session (Ctrl+0)")
        self.btn_home.setCheckable(True)
        self.btn_home.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.btn_home.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.btn_home.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.btn_home.setIconSize(QSize(18, 18))
        self.btn_home.clicked.connect(self.show_dashboard)
        self.nav_group.addButton(self.btn_home)
        lay.addWidget(self.btn_home)
        self.search_button = QToolButton()
        self.search_button.setObjectName("navItem")
        self.search_button.setText("Rechercher     Ctrl+K")
        self.search_button.setAccessibleName("Rechercher un espace ou une expérience")
        self.search_button.setToolTip("Rechercher un espace ou une expérience (Ctrl+K)")
        self.search_button.clicked.connect(self.search)
        self.search_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.search_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        lay.addWidget(self.search_button)
        self.navigation = QScrollArea()
        self.navigation.setWidgetResizable(True)
        self.navigation.setFrameShape(QFrame.Shape.NoFrame)
        self.navigation.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        entries = QWidget()
        entries.setObjectName("navEntries")
        self.navigation.setWidget(entries)
        lay.addWidget(self.navigation, 1)
        nav = QVBoxLayout(entries)
        nav.setContentsMargins(0, 0, 0, 0)
        nav.setSpacing(0)
        nav.setSizeConstraint(QVBoxLayout.SizeConstraint.SetNoConstraint)
        self.destinations(nav)
        nav.addStretch(1)
        self.chain_note = QLabel("F1  Cours   /   F11  Plein écran")
        self.chain_note.setObjectName("chainNote")
        self.chain_note.setWordWrap(True)
        lay.addWidget(self.chain_note)
        foot = QHBoxLayout()
        foot.setContentsMargins(10, 8, 10, 0)
        self.btn_collapse = QToolButton()
        self.btn_collapse.setObjectName("collapse")
        self.btn_collapse.setAccessibleName("Réduire ou déployer la navigation")
        self.btn_collapse.setToolTip("Réduire / déployer la barre latérale")
        self.btn_collapse.setIconSize(QSize(16, 16))
        self.btn_collapse.clicked.connect(lambda: self.set_sidebar_compact(not self.sidebar_compact(), user=True))
        foot.addWidget(self.btn_collapse)
        foot.addStretch(1)
        lay.addLayout(foot)
        return bar

    def _nav_row(self, k: int) -> QHBoxLayout:
        tab = self.tabs.widget(k)
        num, name = workspace_label(tab.title)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 8, 0)
        row.setSpacing(2)
        btn = QToolButton()
        btn.setObjectName("navItem")
        btn.setCheckable(True)
        btn.setText(f"{num}   {tab_label(name)}")  # « & » escaped: Qt would read it as a shortcut marker
        btn.setAccessibleName(name)
        btn.setToolTip(f"{tab.title} — {CAPTIONS[k]} (Ctrl+{k + 1})")
        btn.setFocusPolicy(Qt.FocusPolicy.TabFocus)  # keyboard focus ring, but a click does not leave one
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        btn.setIconSize(QSize(18, 18))
        btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        btn.clicked.connect(lambda _c=False, k=k: self.show_workspace(k))
        self.nav_group.addButton(btn, k)
        self.nav_buttons[k] = btn
        row.addWidget(btn, 1)
        if k < COURSE_INDEX:
            hb = QToolButton()
            hb.setObjectName("navHelp")
            hb.setText("?")
            hb.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            hb.setToolTip(f"Cours : les lois de l'onglet {tab.title} (F1)")
            hb.clicked.connect(lambda _checked=False, name=cours.TABS[k]: self.open_course(name))
            row.addWidget(hb)
            self._course_links[k] = hb
        act = QAction(self)
        act.setShortcut(QKeySequence(f"Ctrl+{k + 1}"))
        act.triggered.connect(lambda _c=False, k=k: self.show_workspace(k))
        self.addAction(act)
        return row

    def _build_header(self) -> QFrame:
        head = QFrame()
        head.setObjectName("header")
        lay = QHBoxLayout(head)
        lay.setContentsMargins(18, 7, 14, 7)
        lay.setSpacing(12)
        from PySide6.QtWidgets import QComboBox
        def tool(text, tip, slot):
            control = QToolButton()
            control.setObjectName("headerAction")
            control.setText(text)
            control.setAccessibleName(tip)
            control.setToolTip(tip)
            control.clicked.connect(slot)
            lay.addWidget(control)
            return control
        self.back = tool("←", "Précédent (Alt+Gauche)", lambda: self.travel(-1))
        self.next = tool("→", "Suivant (Alt+Droite)", lambda: self.travel(1))
        self.back.setEnabled(False)
        self.next.setEnabled(False)
        line = QHBoxLayout()
        line.setSpacing(10)
        self.ws_index = QLabel("")
        self.ws_index.setObjectName("wsIndex")
        self.ws_title = ElidedLabel("")
        self.ws_title.setObjectName("wsTitle")
        self.ws_caption = ElidedLabel("")
        self.ws_caption.setObjectName("wsCaption")
        # one line: the caption takes the room left and elides itself (full text in its tooltip), so the
        # header never imposes its width or a second line on the window
        line.addWidget(self.ws_index, 0, Qt.AlignmentFlag.AlignBaseline)
        line.addWidget(self.ws_title, 0, Qt.AlignmentFlag.AlignBaseline)
        line.addWidget(self.ws_caption, 1, Qt.AlignmentFlag.AlignBaseline)
        lay.addLayout(line, 1)
        self.motor_context = QLabel("")
        self.motor_context.setObjectName("motorContext")
        self.motor_context.setToolTip("Moteur utilisé par toute la chaîne (identifié à l'onglet 1)")
        self.motor_context.setMaximumWidth(MOTOR_CONTEXT_WIDTH)
        self.motor_demo = chip("démo")
        self.motor_demo.setToolTip("Le moteur vient de données synthétiques ou de démonstration")
        lay.addWidget(self.motor_context, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addWidget(self.motor_demo, 0, Qt.AlignmentFlag.AlignVCenter)
        self.settings_button = tool("Réglages", "Afficher ou masquer le panneau (Ctrl+Alt+P)", self.toggle_parameters)
        self.star = tool("☆", "Ajouter aux favoris ou retirer", self.favorite)
        self.star.setCheckable(True)
        self.star.toggled.connect(lambda on: self.star.setText("★" if on else "☆"))
        self.mode = QComboBox()
        self.mode.addItems(["Essentiel", "Expert"])
        self.mode.setAccessibleName("Niveau de détail")
        lay.addWidget(self.mode)
        self.btn_ws_course = QToolButton()
        self.btn_ws_course.setObjectName("headerAction")
        self.btn_ws_course.setText("Cours")
        self.btn_ws_course.setToolTip("Les lois de cet espace de travail, dans l'onglet Cours (F1)")
        self.btn_ws_course.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.btn_ws_course.clicked.connect(self.course_for_current_tab)
        self.btn_ws_report = QToolButton()
        self.btn_ws_report.setObjectName("headerAction")
        self.btn_ws_report.setText("Rapport PDF")
        self.btn_ws_report.setToolTip("Rapport de session 01 à 07 · études locales exclues (Ctrl+P)")
        self.btn_ws_report.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        for b in (self.btn_ws_course, self.btn_ws_report):
            b.setIconSize(QSize(16, 16))
            lay.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
        self.focus_button = QToolButton()
        self.focus_button.setObjectName("headerAction")
        self.focus_button.setToolTip("Plein écran / restaurer (F11)")
        self.focus_button.setAccessibleName("Plein écran ou restaurer")
        self.focus_button.clicked.connect(self.toggle_focus)
        lay.addWidget(self.focus_button)
        return head

    def _style_shell(self) -> None:
        """Icons of the shell in the colours of the current theme."""
        pal = theme.palette()
        pal = dict(pal, primary="#63E2DB", muted="#BFD5F2")
        self.logo.setPixmap(glyphs.logo(pal["primary"], "#FFFFFF", 30))
        self.wordmark.setText(f"EV<span style='color:{pal['primary']}'>-</span>LAB <span style='color:{pal['primary']};font-size:9pt'>TRACTION</span>")
        for k, btn in enumerate(self.nav_buttons):
            btn.setIcon(glyphs.icon(glyphs.WORKSPACE_GLYPHS[k], pal["muted"], 18, active=pal["primary"]))
        for name, button in self.studio_buttons.items():
            button.setIcon(glyphs.icon(name, pal["muted"], 18, active=pal["primary"]))
        self.search_button.setIcon(glyphs.icon("search", pal["muted"], 18))
        self.focus_button.setIcon(glyphs.icon("focus", theme.color("primary") if self._focused else pal["text"], 16))
        self.btn_home.setIcon(glyphs.icon("overview", pal["muted"], 18, active=pal["primary"]))
        self.btn_ws_course.setIcon(glyphs.icon("help", pal["text"], 16))
        self.btn_ws_report.setIcon(glyphs.icon("report", pal["text"], 16))
        self.btn_collapse.setIcon(glyphs.icon("expand" if self.sidebar_compact() else "collapse", pal["muted"], 16))

    def _on_workspace(self, k: int) -> None:
        """A workspace is shown: check its sidebar entry and write the header."""
        if k < 0:
            return
        self.pages.setCurrentWidget(self.tabs)
        tab = self.tabs.widget(k)
        num, name = workspace_label(tab.title)
        self.nav_buttons[k].setChecked(True)
        self.navigation.ensureWidgetVisible(self.nav_buttons[k], 0, 12)
        self.statusBar().showMessage(self.motor_text if hasattr(self, "motor_text") else "")
        self.ws_index.setText(num)
        self.ws_title.setText(name)
        self.ws_caption.setText(CAPTIONS[k])
        self.btn_ws_course.setVisible(k != COURSE_INDEX)
        self.landed(DEFAULT[k])

    def show_workspace(self, index: int) -> None:
        """Return from the overview even when the requested tab was already selected."""
        if self.tabs.currentIndex() == index:
            self._on_workspace(index)
        else:
            self.tabs.setCurrentIndex(index)
        self._focus_page()

    def update_sources(self):
        for key, page in self.studios.items():
            page.check_source(self.studio_source(key))

    def studio_source(self, key):
        efficiency = self.tabs.widget(2)
        winding = self.tabs.widget(5).winding
        if key == "foc":
            return efficiency.foc_source(winding)
        if key == "pwm":
            return efficiency.pwm_source()
        return self.session.motor, winding

    def show_studio(self, key):
        source = self.studio_source(key)
        fresh = key not in self.studios
        if fresh:
            if key == "fem" and source[1] is None:
                self.show_workspace(5)
                self.statusBar().showMessage("Bobinage invalide. Corrigez le nombre d’encoches, les pôles ou le pas.")
                return
            import logging
            log = logging.getLogger(__name__)
            log.info("Ouverture %s", key)
            try:
                page = StudioPage(key, self.session, source)
            except Exception as exc:
                log.exception("Initialisation du studio %s", key)
                self.statusBar().showMessage(f"Ouverture impossible · {exc}. Relancez en mode diagnostic.")
                return None
            log.info("Studio %s prêt", key)
            self.prepare(page.instrument)
            if key == "foc":
                page.instrument.flow.idClicked.connect(lambda i: self.foc_field(page.instrument, i))
            if key == "fem":
                page.instrument.fullscreen.hide()
            self.studios[key] = page
            self.pages.addWidget(page)
            if self.large_ticks.isChecked():
                self.plot_fonts()
            page.reset_requested.connect(lambda: self.reload_studio(key))
            page.completed.connect(self.dashboard.record_foc)
        page = self.studios[key]
        page.check_source(source)
        self.pages.setCurrentWidget(page)
        button = self.studio_buttons[key]
        button.setChecked(True)
        self.navigation.ensureWidgetVisible(button, 0, 12)
        title, note, _ = STUDIOS[key]
        self.ws_index.setText("LAB")
        self.ws_title.setText(title)
        self.ws_caption.setText(note)
        self.btn_ws_course.show()
        self.statusBar().showMessage("Étude locale · le rapport de session couvre les espaces 01 à 07.")
        if key == "fem" and not page.solver.available:
            self.statusBar().showMessage("Solveur indisponible · " + page.solver.reason +
                                         " · Ouvrez Entrefer FEM pour explorer les archives.")
        if fresh and key == "foc":
            page.instrument.start()
        self.landed(key)
        return page.instrument

    def reload_studio(self, key):
        page = self.studios[key]
        if page.busy():
            self.statusBar().showMessage("Calcul ou export en cours. Attendez sa fin avant de reprendre la session.")
            return
        if key == "fem" and self.studio_source(key)[1] is None:
            self.statusBar().showMessage("Corrigez le bobinage avant de reprendre la session.")
            return
        if QMessageBox.question(self, "Reprendre la session",
                "Remplacer les réglages et les résultats locaux du studio par un nouvel essai ? "
                "Les données non exportées seront perdues.", defaultButton=QMessageBox.StandardButton.No
                ) == QMessageBox.StandardButton.Yes:
            for box in list(self.folds):
                if page.isAncestorOf(box):
                    del self.folds[box]
            del self.studios[key]
            self.pages.removeWidget(page)
            page.deleteLater()
            self.show_studio(key)

    def toggle_focus(self):
        self._focused = not self._focused
        if self._focused:
            self._maximised = self.isMaximized()
            self.showFullScreen()
        elif self._maximised:
            self.showMaximized()
        else:
            self.showNormal()
        self.sidebar.setVisible(not self._focused)
        self.statusBar().setVisible(not self._focused)
        self._style_shell()

    def search(self):
        entries = [(r.title, r.category + " · " + r.keywords, lambda key=r.key: self.navigate(key))
                   for r in ROUTES]
        entries.extend([
            ("Batterie et bilan du pack", "SOC · énergie · cycle imposé", self.open_battery),
            ("Réduire les animations", "Apparence · préférences", self.reduce_motion.trigger),
            ("Thème clair", "Apparence", self.theme_actions["light"].trigger),
            ("Thème sombre", "Apparence", self.theme_actions["dark"].trigger),
            ("Rapport PDF", "Exporter la session · Ctrl+P", self.act_pdf.trigger),
            ("À propos", "EV-LAB TRACTION · version et disponibilité de FEMM", self.about),
            ("Classeur Excel", "Exporter la session · Ctrl+E", self.act_excel.trigger),
        ])
        choose_destination(self, entries)

    def open_battery(self):
        self.show_workspace(3)
        vehicle = self.tabs.widget(3)
        if vehicle.mode.isEnabled():
            vehicle.mode.setCurrentIndex(0)
        if vehicle.mode.currentIndex() == 0:
            vehicle.cycle_tabs.setCurrentWidget(vehicle.balance_table)
            vehicle.spin_soc0.setFocus()
        else:
            self.statusBar().showMessage("Essai direct en cours. Ouvrez le bilan après le calcul.")

    def open_recording(self):
        instrument = self.show_studio("fem")
        if instrument:
            self.studios["fem"].open_design()
            instrument.mode.setCurrentIndex(1)

    def _record_cycle(self, result: tuple) -> None:
        self.dashboard.record_run(result)
        if self.pages.currentWidget() is self.dashboard:
            self._refresh_dashboard()

    def _refresh_dashboard(self) -> None:
        vehicle_tab = self.tabs.widget(3)
        self.dashboard.set_configuration(self.group, self.session.motor, vehicle_tab.vehicle(), vehicle_tab.pack())


    def show_dashboard(self) -> None:
        """Open the session overview without triggering a simulation."""
        self._refresh_dashboard()
        self.statusBar().showMessage("Ctrl+K   Accès direct     ·     F11   Plein écran     ·     Double-clic sur une courbe pour l’inspecter")
        self.pages.setCurrentWidget(self.dashboard)
        self.btn_home.setChecked(True)
        self.ws_index.clear()
        self.ws_title.setText("Vue d’ensemble")
        self.ws_caption.setText("Configuration et résultats de la session")
        self.btn_ws_course.show()
        self.dashboard.machine_button.setFocus()
        self.landed("home")

    def _focus_page(self) -> None:
        """After a click in the sidebar, keyboard focus goes to the workspace shown (not the button)."""
        if self.pages.currentWidget() is self.dashboard:
            return
        fw = QApplication.focusWidget()
        if fw is None or (isinstance(fw, QToolButton) and fw.objectName() in ("navItem", "navHelp", "collapse")):
            self.tabs.currentWidget().setFocus()

    def sidebar_compact(self) -> bool:
        return self.sidebar.width() <= SIDEBAR_COMPACT

    def set_sidebar_compact(self, compact: bool, user: bool = False) -> None:
        """Icons-only sidebar (narrow windows) or full sidebar; `user`: an explicit choice, kept on resize."""
        if user:
            self._compact_user = compact
        self.sidebar.setFixedWidth(SIDEBAR_COMPACT if compact else SIDEBAR_WIDTH)
        style = Qt.ToolButtonStyle.ToolButtonIconOnly if compact else Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        for btn in [self.btn_home, self.search_button, *self.nav_buttons, *self.studio_buttons.values()]:
            btn.setToolButtonStyle(style)
        for w in (self.wordmark, self.subtitle, self.chain_note, *self.nav_group_labels, *self.help_buttons):
            w.setVisible(not compact)
        self.arrange()
        self._style_shell()

    def showEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().showEvent(event)
        from PySide6.QtCore import QTimer

        QTimer.singleShot(0, self._focus_page)  # after Qt has given the first focus: start in the workspace

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().resizeEvent(event)
        if hasattr(self, "header"):
            self.motor_context.setVisible(self.width() >= 1580)
            self.btn_ws_report.setVisible(self.width() >= 1390)
            self.btn_ws_course.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly if self.width() < 1320
                                                  else Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        if self._compact_user is None and hasattr(self, "sidebar"):
            compact = self.width() < AUTO_COMPACT_BELOW
            if compact != self.sidebar_compact():
                self.set_sidebar_compact(compact)

    def closeEvent(self, event) -> None:
        super().closeEvent(event)
        if event.isAccepted() and self.last and self.last != self.preferences.value("lastRoute", ""):
            self.preferences.setValue("lastRoute", self.last)

    def show_for_screen(self) -> None:
        """Show the window: maximised on a small screen (laptop), else at its default size."""
        self.show_dashboard()
        screen = self.screen() or QApplication.primaryScreen()
        avail = screen.availableGeometry() if screen is not None else None
        if avail is not None and (avail.width() < MIN_SIZE[0] or avail.height() < MIN_SIZE[1]):
            self.setMinimumSize(min(MIN_SIZE[0], avail.width()-16), min(MIN_SIZE[1], avail.height()-38))
        if avail is not None and opens_maximised(avail.width(), avail.height()):
            self.showMaximized()
        else:
            self.show()

    # --- theme ---------------------------------------------------------------------

    def set_theme(self, name: str) -> None:
        """Switch to the light or dark theme now and remember it (QSettings)."""
        theme.apply(QApplication.instance(), name)
        theme.save(name)
        self.theme_actions[name].setChecked(True)
        self.dashboard.restyle()
        self._style_shell()
        if self.lab_me3:
            self.lab_me3.rc.update(theme.mpl_rc())
            self.lab_me3.fig.set_facecolor(theme.color("plot_bg"))
            self.lab_me3.draw()
        for page in self.studios.values():
            page.instrument.on_theme_changed()
        for k in range(self.tabs.count()):
            tab = self.tabs.widget(k)
            if hasattr(tab, "on_theme_changed"):
                tab.on_theme_changed()

    # --- course (tab 8) -------------------------------------------------------------

    def open_course(self, tab: str | None = None) -> bool:
        """Show tab 8 at the page of a tab (identification … optimisation), or at the introduction (None)."""
        self.show_workspace(COURSE_INDEX)
        if tab is None:
            return self.course.show_page(cours.PAGES[0].slug)
        return self.course.show_tab_page(tab)

    def course_for_current_tab(self) -> bool:
        """F1: the course page of the tab on screen (tab 8 stays where it is)."""
        k = self.tabs.currentIndex()
        if self.lab_me3 and self.pages.currentWidget() is self.me_page:
            return self.open_course(cours.TABS[0])
        if isinstance(self.pages.currentWidget(), StudioPage):
            return self.open_course(cours.TABS[5 if self.pages.currentWidget().key == "fem" else 2])
        if self.pages.currentWidget() is self.dashboard or k == LAB3D_INDEX:
            return self.open_course()
        if k == COURSE_INDEX:
            return False
        return self.open_course(cours.TABS[k])

    def _export_course_dialog(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Exporter le cours", COURSE_PDF_NAME, "PDF (*.pdf)")
        if path:
            self.export_course(path)

    def export_course(self, path) -> Path | None:
        """Write the whole course (tab 8) as a PDF: title page and every page, with the motor of the chain."""
        from PySide6.QtCore import Qt

        from evlab.gui.cours_pdf import export_course_pdf

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            out = export_course_pdf(path, self.session.motor, ex=self.course.ex)
        except (OSError, ValueError) as exc:
            self.statusBar().showMessage(f"Échec de l'export du cours : {exc}")
            self.export_failed.emit(str(exc))
            return None
        finally:
            QApplication.restoreOverrideCursor()
        self.statusBar().showMessage(f"Cours exporté : {out}")
        self.export_done.emit(out)
        return out

    def open_tab(self, name: str) -> None:
        """Switch to a tab by its name in io.cours.TABS (a link « → Ouvrir l'onglet N » of the course)."""
        self.show_workspace(cours.TABS.index(name))

    # --- reports -------------------------------------------------------------------

    def _build_menu(self) -> None:
        menu = self.menuBar().addMenu("Fichier")
        self.act_pdf = QAction("Exporter PDF…", self)
        self.act_pdf.setShortcut(QKeySequence("Ctrl+P"))
        self.act_pdf.triggered.connect(lambda: self._export_dialog("pdf"))
        self.act_excel = QAction("Exporter Excel…", self)
        self.act_excel.setShortcut(QKeySequence("Ctrl+E"))
        self.act_excel.triggered.connect(lambda: self._export_dialog("xlsx"))
        self.act_course_pdf = QAction("Exporter le cours en PDF…", self)
        self.act_course_pdf.triggered.connect(self._export_course_dialog)
        act_quit = QAction("Quitter", self)
        act_quit.setShortcut(QKeySequence.StandardKey.Quit)
        act_quit.triggered.connect(self.close)
        menu.addAction(self.act_pdf)
        menu.addAction(self.act_excel)
        menu.addAction(self.act_course_pdf)
        menu.addSeparator()
        menu.addAction(act_quit)
        view = self.menuBar().addMenu("Affichage")
        find = view.addAction("Rechercher un espace…")
        find.setShortcut("Ctrl+K")
        find.triggered.connect(self.search)
        focus = view.addAction("Plein écran / restaurer")
        focus.setShortcut("F11")
        focus.triggered.connect(self.toggle_focus)
        self.reduce_motion = view.addAction("Réduire les animations")
        self.reduce_motion.setCheckable(True)
        view.addAction("Schéma de la machine active…", self.inspect_machine)
        self.large_ticks = view.addAction("Agrandir les axes des courbes")
        self.large_ticks.setCheckable(True)
        self.large_ticks.toggled.connect(self.plot_fonts)
        self.act_home = view.addAction("Vue d’ensemble")
        self.act_home.setShortcut(QKeySequence("Ctrl+0"))
        self.act_home.triggered.connect(self.show_dashboard)
        view.addSeparator()
        aide = self.menuBar().addMenu("Aide")
        self.act_course = QAction("Cours", self)
        self.act_course.setToolTip("Onglet 8 · Cours : les lois de chaque onglet, dans la notation du cours")
        self.act_course.triggered.connect(lambda: self.open_course(None))
        self.act_course_tab = QAction("Cours de l'onglet affiché", self)
        self.act_course_tab.setShortcut(QKeySequence(QKeySequence.StandardKey.HelpContents))  # F1
        self.act_course_tab.triggered.connect(self.course_for_current_tab)
        aide.addAction(self.act_course)
        aide.addAction(self.act_course_tab)
        group = QActionGroup(self)
        group.setExclusive(True)
        self.theme_actions: dict[str, QAction] = {}
        for name in theme.THEMES:
            act = QAction(theme.THEME_LABELS[name], self, checkable=True)
            act.setChecked(name == theme.current())
            act.triggered.connect(lambda _checked=False, n=name: self.set_theme(n))
            group.addAction(act)
            view.addAction(act)
            self.theme_actions[name] = act
        self.btn_ws_report.clicked.connect(self.act_pdf.trigger)
        tab1 = self.tabs.widget(0)
        if hasattr(tab1, "btn_pdf"):
            tab1.btn_pdf.setEnabled(True)
            tab1.btn_pdf.setToolTip("Rapport PDF de toute la session (menu Fichier)")
            tab1.btn_pdf.clicked.connect(self.act_pdf.trigger)

    def plot_fonts(self):
        import pyqtgraph as pg
        for plot in self.findChildren(pg.PlotWidget):
            plot.setProperty("tickExtra", 2 if self.large_ticks.isChecked() else 0)
            theme.style_plot(plot)

    def about(self):
        from PySide6 import __version__ as qt_version
        from evlab.io import femm_model
        available, reason = femm_model.femm_available()
        msg = QMessageBox(self)
        msg.setWindowTitle("À propos")
        msg.setIconPixmap(glyphs.logo(theme.color("primary"), theme.color("text"), 64))
        msg.setText(f"<b>{PRODUCT} · {__version__}</b><br>{PRODUCT_SUBTITLE}")
        msg.setInformativeText("École Nationale Polytechnique, Alger · ME3\nMachines électriques · projet pédagogique"
            f"\n\nPySide6 {qt_version} · FEMM " + ("détecté, calcul à vérifier" if available else reason)
            + f"\n{len(femm_model.cached_runs())} enregistrements disponibles hors ligne."
            "\n\nCtrl+K   Rechercher    ·    F11   Plein écran    ·    F1   Cours")
        msg.exec()

    def _export_dialog(self, kind: str) -> None:
        group, ok = QInputDialog.getText(self, "Rapport", "Groupe / auteurs :", text=self.group)
        if not ok:
            return
        self.group = group or self.group
        name = f"ev_traction_{dt.date.today():%Y%m%d}.{kind}"
        filt = "PDF (*.pdf)" if kind == "pdf" else "Excel (*.xlsx)"
        path, _ = QFileDialog.getSaveFileName(self, "Exporter", name, filt)
        if path:
            self.export(kind, path, self.group)

    def snapshot(self, group: str):
        """io.snapshot.Snapshot of the current tabs (results not computed yet are left None)."""
        from evlab.core import winding as wd
        from evlab.io.snapshot import Snapshot

        t1, t2, t3, t4, t5, t6, t7 = (self.tabs.widget(i) for i in range(7))
        motor = self.session.motor
        dset, lset = t2.settings(), t3.settings()
        env = t2.envelope if t2.envelope is not None and t2.envelope.settings == dset else None
        emap = t3.emap if t3.emap is not None and t3.emap.envelope is env and t3.emap.settings == lset else None
        sizing = res = cycle = None
        if getattr(t4, "result", None) is not None:
            sizing, res, cycle, _, cycle_vehicle = t4.result
        thermal = t5.result if t5.result is not None and t5.cycle is not None and t5.cycle[0] is res else None
        return Snapshot(
            group=group, date=dt.date.today(), motor=motor, drive_settings=dset, loss_settings=lset,
            thermal_params=t5.params(), winding=t6.winding or wd.Winding(36, 4, 3, 7),
            identification=t1.result, envelope=env, emap=emap,
            vehicle=cycle_vehicle if cycle is not None else None, sizing=sizing, drive_result=res, cycle=cycle,
            thermal=thermal, insulation_class=t5.combo_class.currentData(), n_thermal_cycles=t5.spin_cycles.value(),
            pareto=t7.result,
        )

    def export(self, kind: str, path, group: str) -> bool:
        """Write the PDF report ("pdf") or the Excel workbook ("xlsx") in a worker thread."""
        from evlab.io import excel, report
        from evlab.io.snapshot import complete

        try:
            snap = self.snapshot(group)
        except ValueError as exc:
            self.statusBar().showMessage(f"Export impossible : {exc}")
            self.export_failed.emit(str(exc))
            return False
        build = report.build_report if kind == "pdf" else excel.build_workbook
        worker = CoreWorker(lambda progress: build(complete(snap), Path(path)))
        worker.signals.finished.connect(self._export_ok)
        worker.signals.failed.connect(self._export_ko)
        self._export_worker = worker
        self.busy_bar.setVisible(True)
        self.statusBar().showMessage(f"Export {kind.upper()} en cours…")
        QThreadPool.globalInstance().start(worker)
        return True

    def _export_ok(self, path) -> None:
        self.busy_bar.setVisible(False)
        self.statusBar().showMessage(f"Exporté : {path}")
        self.export_done.emit(path)

    def _export_ko(self, message: str) -> None:
        self.busy_bar.setVisible(False)
        self.statusBar().showMessage(f"Échec de l'export : {message}")
        self.export_failed.emit(message)

    def optimisation_problem(self):
        """core.optimise.Problem from the current state of tabs 1 to 5 (raises ValueError)."""
        from evlab.core import optimise

        env_tab, eff_tab, veh_tab, th_tab = (self.tabs.widget(i) for i in (1, 2, 3, 4))
        if getattr(veh_tab, "result", None) is None:
            raise ValueError("simulez d'abord le cycle dans l'onglet 4 · Véhicule & WLTC")
        _sizing, _res, cycle, _emap, _veh = veh_tab.result
        return optimise.Problem(
            motor=self.session.motor, drive=env_tab.settings(), loss_settings=eff_tab.settings(),
            vehicle=veh_tab.vehicle(), cycle=cycle, thermal=th_tab.params(),
            insulation_class=th_tab.combo_class.currentData(), n_thermal_cycles=th_tab.spin_cycles.value(),
        )

    def load_design(self, base_motor, design) -> None:
        """Load an optimised design into every tab: rewound motor, V/f law of tab 2, gear ratio of tab 4."""
        from evlab.core import optimise

        env_tab, veh_tab = self.tabs.widget(1), self.tabs.widget(3)
        motor = optimise.rewound(base_motor, design.k_n)
        env_tab.spin_boost.setValue(design.boost)
        env_tab.spin_margin.setValue(100.0 * design.margin)
        veh_tab.spin_g.setValue(design.gear_ratio)  # kept as the user's ratio, not re-proposed
        self.session.set_motor(motor)
        self._on_motor_published(motor)

    def _status_from(self, tab, message: str) -> None:
        """Show a tab's message only if that tab is visible (background recomputes stay quiet)."""
        if self.pages.currentWidget() is self.tabs and self.tabs.currentWidget() is tab:
            self.statusBar().showMessage(message)

    def _on_motor_published(self, _motor) -> None:
        """Tab 1 published a motor: update the status bar and let the other tabs recompute."""
        self.refresh_status(keep_message=True)
        self.update_sources()
        for i in range(self.tabs.count()):
            tab = self.tabs.widget(i)
            if hasattr(tab, "on_motor_changed"):
                tab.on_motor_changed()
        if self.pages.currentWidget() is self.dashboard:
            self._refresh_dashboard()

    def refresh_status(self, keep_message: bool = False) -> None:
        """Show which motor the whole chain is using (window title and status bar)."""
        m = self.session.motor
        demo = " (démo)" if m.is_demo else ""
        self.motor_text = f"Moteur : {m.source}{demo}"
        self.setToolTip(self.motor_text)
        if hasattr(self, "motor_context"):
            full = f"Moteur · {m.source}"
            fm = self.motor_context.fontMetrics()
            self.motor_context.setText(fm.elidedText(full, Qt.TextElideMode.ElideRight, MOTOR_CONTEXT_WIDTH - 22))
            self.motor_context.setToolTip(f"{full}{demo} — moteur utilisé par toute la chaîne (onglet 1)")
            self.motor_demo.setVisible(m.is_demo)
        if not keep_message:
            self.statusBar().showMessage(self.motor_text)
