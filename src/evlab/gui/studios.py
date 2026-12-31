"""Persistent studio pages. Standalone dialogs and the shell use the same instruments."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea,
                               QStackedWidget, QVBoxLayout, QWidget)

from evlab.gui import theme

# Title, explanation, shortcut. The historical indices 0–8 remain the course/session API.
STUDIOS = {
    "foc": ("Studio FOC", "Commande vectorielle · moteur et réglages copiés à l’ouverture", "Ctrl+Shift+F"),
    "pwm": ("Onduleur MLI", "Une période de commutation · référence locale, pont idéal", "Ctrl+Shift+P"),
    "fem": ("Studio FEMM", "Coupe et champ 2D · étude locale indépendante du circuit identifié", "Ctrl+Shift+M"),
}


def embed(dialog):
    """Retain each dialog's controls and state. Only its top-level window behaviour changes."""
    dialog.setWindowModality(Qt.WindowModality.NonModal)
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
    dialog.setWindowFlags(Qt.WindowType.Widget)
    dialog.setObjectName("workspace")
    dialog.layout().setContentsMargins(0, 2, 0, 2)
    return dialog


class InstrumentLayout(QVBoxLayout):
    # A chart's preferred canvas size is not a minimum height for the scroll area.
    def hasHeightForWidth(self):
        return False


class StudioPage(QWidget):
    reset_requested = Signal()
    completed = Signal(object)

    def __init__(self, key, session, source):
        super().__init__()
        self.key = key
        self.origin = source
        self.solver = None
        self.stack = QStackedWidget()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.warning = QLabel("Sources modifiées · étude conservée avec ses paramètres d’origine.")
        self.warning.setWordWrap(True)
        theme.set_role(self.warning, "note")
        self.warning.hide()
        row.addWidget(self.warning, 1)
        row.addStretch()
        self.reset = QPushButton("Reprendre la session…")
        self.reset.clicked.connect(self.reset_requested)
        self.reset.hide()
        row.addWidget(self.reset)
        if key == "foc":
            from evlab.gui.foc_studio import FocStudio
            _, bridge, limit, winding = source
            self.instrument = FocStudio(session, bridge, limit, winding=winding)
            self.instrument.completed.connect(self.completed)
        elif key == "pwm":
            from evlab.gui.pwm_lab import PwmLab
            _, bridge, volts = source
            self.instrument = PwmLab(bridge, volts)
        else:
            from evlab.gui.em_studio import Studio
            from evlab.gui.fem_view import FemDialog
            motor, winding = source
            self.solver = FemDialog(None, winding, motor, lazy=True)
            self.instrument = Studio(self.solver)
            self.instrument.static_requested.connect(self.open_solver)
            self.solver.studio_requested.connect(self.open_design)
            self.solver.fem_done.connect(self.instrument.set_source_result)
            self.instrument.solve.setToolTip(self.solver.reason or "Calcul harmonique natif sous Windows")
        for dialog in (self.instrument, self.solver):
            if dialog is not None:
                scroll = QScrollArea()
                scroll.setFrameShape(QFrame.Shape.NoFrame)
                scroll.setWidgetResizable(True)
                holder = QWidget()
                inner = InstrumentLayout(holder)
                inner.setContentsMargins(0, 0, 0, 0)
                inner.addWidget(embed(dialog))
                scroll.setWidget(holder)
                self.stack.addWidget(scroll)
        layout.addWidget(self.stack, 1)

    def open_design(self):
        self.solver.btn_play.setChecked(False)
        self.stack.setCurrentIndex(0)
        if self.instrument.timer.isActive():
            self.instrument.redraw()

    def open_solver(self):
        self.instrument.play.setChecked(False)
        self.solver.prepare_archives()
        self.stack.setCurrentIndex(1)
        if self.solver.result and self.solver.result.frames:
            self.solver._draw()

    def check_source(self, current):
        changed = self.origin != current
        self.warning.setVisible(changed)
        self.reset.setVisible(changed)
        return changed

    def busy(self):
        return bool(getattr(self.instrument, "worker", None) or getattr(self.solver, "_worker", None)
                    or getattr(self.instrument, "writing", False))

    def hideEvent(self, event):
        if self.key == "foc":
            self.instrument.pause()
            if self.instrument.pwm_view:
                self.instrument.pwm_view.hide()
        elif self.solver:
            self.instrument.play.setChecked(False)
            self.solver.btn_play.setChecked(False)
        super().hideEvent(event)


def choose_destination(parent, entries):
    """A small, keyboard-first search across both new and historical entry points."""
    from unicodedata import normalize
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QDialog, QLineEdit, QListWidget, QListWidgetItem

    def fold(text):
        return "".join(ch for ch in normalize("NFD", text.casefold()) if ch.isalnum() or ch == " ")

    class Finder(QDialog):
        def eventFilter(self, obj, event):
            if obj is query and event.type() == QEvent.Type.KeyPress and event.key() in (
                    Qt.Key.Key_Down, Qt.Key.Key_Up):
                step = 1 if event.key() == Qt.Key.Key_Down else -1
                results.setCurrentRow(max(0, min(results.count()-1, results.currentRow()+step)))
                return True
            return super().eventFilter(obj, event)

    dialog = Finder(parent)
    dialog.setWindowTitle("EV-LAB    /    Accès direct")
    screen = parent.screen().availableGeometry()
    dialog.resize(min(730, screen.width()-40), min(490, screen.height()-72))
    layout = QVBoxLayout(dialog)
    query = QLineEdit()
    query.setAccessibleName("Rechercher un espace ou une expérience")
    query.setPlaceholderText("Rechercher une expérience, une grandeur, un export…")
    layout.addWidget(query)
    results = QListWidget()
    layout.addWidget(results)
    layout.addWidget(QLabel("↑ ↓   Sélectionner       Entrée   Ouvrir       Échap   Fermer"))

    def refresh(text):
        results.clear()
        for i, (title, hint, _) in enumerate(entries):
            if all(word in fold(title+" "+hint) for word in fold(text).split()):
                item = QListWidgetItem(f"{title}     /     {hint}")
                item.setToolTip(hint)
                item.setData(Qt.ItemDataRole.UserRole, i)
                results.addItem(item)
        results.setCurrentRow(0)

    query.textChanged.connect(refresh)
    query.returnPressed.connect(lambda: dialog.accept() if results.currentItem() else None)
    results.itemActivated.connect(dialog.accept)
    query.installEventFilter(dialog)
    refresh("")
    query.setFocus()
    if dialog.exec() and results.currentItem():
        entries[results.currentItem().data(Qt.ItemDataRole.UserRole)][2]()
    dialog.deleteLater()
