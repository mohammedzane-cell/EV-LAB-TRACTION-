"""Navigation and presentation policy. No physical data is stored in this layer."""
from PySide6 import QtWidgets as Q
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QAction

from evlab.gui import glyphs, theme
from evlab.gui.routes import CATEGORIES, DEFAULT, INDEX, ROUTES
from evlab.gui.studios import STUDIOS, embed, InstrumentLayout


def section(box, expanded):
    """Leave the original form, validators, visibility logic and signals intact."""
    parent = box.parentWidget().layout()
    pos = parent.indexOf(box)
    if not isinstance(parent, Q.QBoxLayout) or pos < 0:
        return None
    toggle = Q.QToolButton()
    toggle.setObjectName("disclosure")
    toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    toggle.setSizePolicy(Q.QSizePolicy.Policy.Expanding, Q.QSizePolicy.Policy.Fixed)
    title = box.title()
    toggle.setText(title)
    toggle.setAccessibleName(title)
    toggle.setToolTip("Afficher ou replier les réglages de ce groupe")
    toggle.setCheckable(True)
    parent.insertWidget(pos, toggle)
    box.setTitle("")

    def show(on):
        toggle.setArrowType(Qt.ArrowType.DownArrow if on else Qt.ArrowType.RightArrow)
        box.setVisible(on and not toggle.isHidden())

    box.toggle = toggle
    toggle.toggled.connect(show)
    toggle.setChecked(expanded)
    show(expanded)
    return toggle


def describe(root):
    for form in root.findChildren(Q.QFormLayout):
        for i in range(form.rowCount()):
            field = form.itemAt(i, Q.QFormLayout.ItemRole.FieldRole)
            label = form.itemAt(i, Q.QFormLayout.ItemRole.LabelRole)
            if not field or not label or not isinstance(label.widget(), Q.QLabel):
                continue
            widget = field.widget()
            if widget and not widget.accessibleName():
                widget.setAccessibleName(label.widget().text())
                label.widget().setBuddy(widget)
    for table in root.findChildren(Q.QTableWidget):
        table.setHorizontalScrollMode(Q.QAbstractItemView.ScrollMode.ScrollPerPixel)


class Experience:
    def destinations(self, layout):
        self.nav_buttons = [None] * self.tabs.count()
        self.nav_group_labels = []
        self.route_buttons = {}
        self.groups = {}
        for category in CATEGORIES:
            head = Q.QToolButton()
            head.setObjectName("domain")
            head.setCheckable(True)
            head.setText(category)
            head.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            head.setSizePolicy(Q.QSizePolicy.Policy.Expanding, Q.QSizePolicy.Policy.Fixed)
            head.toggled.connect(self.arrange)
            layout.addWidget(head)
            self.groups[category] = head
            for route in ROUTES:
                if route.category != category:
                    continue
                k = route.target
                if isinstance(k, int) and route.view is None:
                    layout.addLayout(self._nav_row(k))
                    button = self.nav_buttons[k]
                    button.setText(route.title)
                else:
                    button = Q.QToolButton()
                    button.setObjectName("navItem")
                    button.setCheckable(True)
                    button.setText(route.title)
                    button.setAccessibleName(route.title)
                    button.setToolTip(f"{category}  /  {route.title}")
                    button.setIconSize(QSize(18, 18))
                    button.setSizePolicy(Q.QSizePolicy.Policy.Expanding, Q.QSizePolicy.Policy.Fixed)
                    button.setIcon(glyphs.icon(route.icon, "#BFD5F2", 18, active="#68E1DE"))
                    self.nav_group.addButton(button)
                    button.clicked.connect(lambda _, key=route.key: self.navigate(key))
                    layout.addWidget(button)
                    if route.view is None:
                        self.studio_buttons[k] = button
                        self.shortcut(STUDIOS[k][2], button.click)
                self.route_buttons[route.key] = button


    def shortcut(self, keys, fn):
        action = QAction(self)
        action.setShortcut(keys)
        action.triggered.connect(lambda: fn())
        self.addAction(action)

    def arrange(self):
        compact = self.sidebar_compact()
        for category, head in self.groups.items():
            head.setVisible(not compact)
            head.setArrowType(Qt.ArrowType.DownArrow if head.isChecked() else Qt.ArrowType.RightArrow)
        for key, button in self.route_buttons.items():
            r = INDEX[key]
            opened = self.groups[r.category].isChecked()
            button.setVisible((r.view is None or key == "circle") if compact else opened)
            width = Q.QSizePolicy.Policy.Ignored if compact else Q.QSizePolicy.Policy.Expanding
            button.setSizePolicy(width, Q.QSizePolicy.Policy.Fixed)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly if compact
                                      else Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            if r.view is None and r.target in self._course_links:
                self._course_links[r.target].setVisible(opened and not compact)

        layout = self.navigation.widget().layout()
        layout.invalidate()
        layout.activate()

    def setup_experience(self):
        self.groups[CATEGORIES[0]].setChecked(True)
        self._trail = []
        self.machine_panel = None
        self._cursor = -1
        self._routing = False
        self.lab_me3 = None
        self.folds = {}
        self.preferences = theme._settings()
        self.favourites = [k for k in self.preferences.value("favorites", "circle,foc,fem").split(",") if k in INDEX]
        self.last = self.preferences.value("lastRoute", "")
        self.reduce_motion.setChecked(self.preferences.value("motion", "0") == "1")
        self.reduce_motion.toggled.connect(lambda on: self.preferences.setValue("motion", str(int(on))))
        self.shortcut("Alt+Left", lambda: self.travel(-1))
        self.shortcut("Alt+Right", lambda: self.travel(1))
        self.shortcut("Escape", lambda: self.toggle_focus() if self._focused else None)
        self.tabs.widget(0).btn_me3.setShortcut("")
        self.shortcut("Ctrl+Shift+D", lambda: self.navigate("circle"))
        for i in range(self.tabs.count()):
            self.prepare(self.tabs.widget(i))
        self.dashboard.quick.connect(self.navigate)
        self.refresh_links()
        self.mode.currentIndexChanged.connect(self.change_mode)
        self.mode.setCurrentIndex(int(self.preferences.value("expert", "0") == "1"))
        self.shortcut("Ctrl+Shift+E", self.inspect_machine)
        self.shortcut("Ctrl+Alt+P", self.toggle_parameters)

    def inspect_machine(self):
        from evlab.gui.machine_panel import MachinePanel
        if not self.machine_panel:
            self.machine_panel = MachinePanel(self)
        panel = self.machine_panel
        if panel.base != self.session.motor and panel.draft == panel.base:
            panel.reset()
        panel.show()
        panel.raise_()
        panel.activateWindow()

    def toggle_parameters(self):
        if self.pages.currentWidget() is self.tabs:
            panel = self.tabs.currentWidget().findChild(Q.QScrollArea, "leftPanel")
            if panel:
                panel.setVisible(panel.isHidden())
                if panel.isVisible():
                    panel.setFocus()

    def prepare(self, root):
        describe(root)
        for box in root.findChildren(Q.QGroupBox):
            if box.title().startswith(("Sensibilités", "Grille et", "Budget", "Balayage",
                                      "Force électromotrice", "Animation", "Batterie",
                                      "Lecture du cycle", "02   /", "03   /", "04   /", "05   /",
                                      "Réseau thermique", "Rotor et alimentation")):
                toggle = section(box, self.mode.currentIndex() == 1)
                if toggle:
                    self.folds[box] = toggle

    def reveal(self, field):
        parent = field
        while parent:
            if parent in self.folds:
                self.folds[parent].setChecked(True)
            if isinstance(parent, Q.QScrollArea):
                parent.show()
                parent.ensureWidgetVisible(field)
            parent = parent.parentWidget()
        field.setFocus()

    def foc_field(self, inst, index):
        fields = (inst.auto, inst.fields["flux_fraction"], inst.auto, inst.fields["control_hz"],
                  inst.modulation, inst.fields["inertia"], inst.fields["observer_ratio"])
        self.reveal(fields[index])

    def change_mode(self, index):
        self.preferences.setValue("expert", str(index))
        for toggle in self.folds.values():
            toggle.setChecked(bool(index))
        self.statusBar().showMessage("Présentation modifiée · réglages et résultats conservés", 3500)

    def refresh_links(self):
        d = self.dashboard
        d.resume.setEnabled(self.last in INDEX and self.last != "home")
        d.resume.setToolTip(INDEX[self.last].title if self.last in INDEX else "")
        d.resume.setProperty("route", self.last)
        d.favorites.clear()
        for key in self.favourites:
            d.favorites.addItem(INDEX[key].title, key)
        d.favorites.setCurrentIndex(-1)
        d.favorites.setEnabled(bool(self.favourites))

    def favorite(self):
        key = self._trail[self._cursor]
        if key in self.favourites:
            self.favourites.remove(key)
        else:
            self.favourites.append(key)
        self.preferences.setValue("favorites", ",".join(self.favourites))
        self.star.setChecked(key in self.favourites)
        self.refresh_links()

    def landed(self, key):
        if self._routing:
            return
        if self._cursor < 0 or self._trail[self._cursor] != key:
            del self._trail[self._cursor + 1:]
            self._trail.append(key)
            self._cursor += 1
        self.back.setEnabled(self._cursor > 0)
        self.next.setEnabled(self._cursor + 1 < len(self._trail))
        self.star.setVisible(key != "home")
        self.star.setChecked(key in self.favourites)
        self.settings_button.setVisible(self.pages.currentWidget() is self.tabs)
        if key == "home":
            return
        r = INDEX[key]
        if not self.groups[r.category].isChecked():
            for category, head in self.groups.items():
                head.setChecked(category == r.category)
        button = self.route_buttons[key]
        button.setChecked(True)
        self.navigation.ensureWidgetVisible(button, 0, 8)
        if r.view is not None:
            self.ws_title.setText(r.title)
            self.ws_caption.setText(r.category)
        self.last = key
        self.refresh_links()

    def travel(self, step):
        pos = self._cursor + step
        if 0 <= pos < len(self._trail):
            self._cursor = pos
            self.navigate(self._trail[pos])

    def me3(self, view):
        if not self.lab_me3:
            from evlab.gui.me3_lab import Laboratory
            lab = self.lab_me3 = Laboratory(self.tabs.widget(0))
            lab.top.itemAt(0).widget().hide()
            lab.full.setShortcut("")
            lab.full.hide()
            lab.tabs.hide()
            lab.operation = Q.QComboBox()
            lab.operation.setAccessibleName("Étude ME3")
            lab.operation.addItems([lab.tabs.tabText(i) for i in range(lab.tabs.count())])
            lab.operation.activated.connect(lambda i: self.navigate(("circle", "curves", "brake", "start", "ute", "tp3")[i]))
            lab.tabs.currentChanged.connect(lab.operation.setCurrentIndex)
            lab.top.insertWidget(0, lab.operation)
            lab.top.addWidget(Q.QPushButton("Réglages", clicked=lambda: lab.parameters.setVisible(lab.parameters.isHidden())))
            self.me_page = Q.QScrollArea()
            self.me_page.setWidgetResizable(True)
            holder = Q.QWidget()
            row = InstrumentLayout(holder)
            row.setContentsMargins(0, 0, 0, 0)
            row.addWidget(embed(lab))
            lab.setMinimumSize(760, 420)
            self.me_page.setWidget(holder)
            self.pages.addWidget(self.me_page)
            self.prepare(lab)
            lab.groups[1].toggle.setVisible(True)
            lab.tabs.currentChanged.connect(lambda i: lab.groups[1].toggle.setVisible(i < 4))
        lab = self.lab_me3
        self.pages.setCurrentWidget(self.me_page)
        lab.tabs.setCurrentIndex({"construction": 0, "rh": 3}.get(view, view))
        if view in (0, "construction"):
            lab.detail.setCurrentIndex(int(view == "construction"))
        if view == "rh":
            lab.start_kind.setCurrentIndex(4)
            self.reveal(lab.wound)
        elif view == 3 and lab.start_kind.currentIndex() == 4:
            lab.start_kind.setCurrentIndex(0)
        self.ws_index.setText("ME3")
        self.btn_ws_course.show()
        self.statusBar().showMessage("Étude locale · le cas TD5 et les essais TP3 ne remplacent pas la machine active.")
        return lab

    def navigate(self, key):
        r = INDEX[key]
        target, view = r.target, r.view
        self._routing = True
        try:
            if target == "home":
                self.show_dashboard()
            elif key == "circuit":
                self.inspect_machine()
                return
            elif target == "me3":
                self.me3(view)
            elif isinstance(target, int):
                tab = self.tabs.widget(target)
                # Select the experiment before showEvent can start the default job.
                if target == 3 and view is not None and tab.mode.isEnabled():
                    tab.mode.setCurrentIndex(int(view == "forward"))
                self.show_workspace(target)
                if view is not None:
                    if target == 3:
                        if view != "forward" and tab.mode.currentIndex() == 0:
                            tab.cycle_tabs.setCurrentIndex(view)
                            if view == 2:
                                self.reveal(tab.spin_soc0)
                        elif (view == "forward") != bool(tab.mode.currentIndex()):
                            self.statusBar().showMessage("Calcul en cours · attendez la fin pour changer d’essai.")
                            key = "vehicle"
                    elif target == 6:
                        self.reveal(tab.sweep_variable)
                    elif target == 7:
                        getattr(tab, view)()
                    elif target == 8:
                        tab.combo_scene.setCurrentIndex(0 if view == "explode" else view)
                        if view == "explode":
                            tab.slider_explode.setValue(70)
            else:
                inst = self.show_studio(target)
                if inst is None:
                    key = "winding" if self.pages.currentWidget() is self.tabs else self._trail[self._cursor]
                elif view is not None:
                    if target == "pwm":
                        self.reveal(getattr(inst, view))
                    elif target == "foc":
                        if view == "compare":
                            self.reveal(inst.pin_button)
                        elif view == "vectors":
                            inst.scope.setCurrentIndex(1)
                        else:
                            inst.flow.button(view).click()
                    elif view == "solver":
                        self.studios[target].open_solver()
                    else:
                        page = self.studios[target]
                        if page.stack.currentIndex():
                            page.open_design()
                        inst.mode.setCurrentIndex(view if isinstance(view, int) else 0)
                        if view in ("transfer", "material"):
                            self.reveal(inst.transfer_button if view == "transfer" else inst.material)
                            if view == "transfer":
                                inst.status.setText("Activez la cage harmonique, puis ouvrez le transfert des paramètres FEMM.")
        finally:
            self._routing = False
        self.landed(key)
        return self.pages.currentWidget()
