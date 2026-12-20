"""Analytical overlays on the existing Lab 3D assembly. No finite-element data."""
from dataclasses import replace

import numpy as np

from evlab.core import winding
from evlab.gui.em_inspector import Inspector
from evlab.io import cage, femm_model as fm


def ring(angles, inner, outer):
    edge = np.r_[angles, 2*np.pi]
    circle = np.column_stack((np.cos(edge), np.sin(edge)))
    return np.stack([inner*circle[:-1], outer*circle[:-1], outer*circle[1:], inner*circle[1:]], axis=1)


class FocMotor(Inspector):
    def __init__(self, motor, selected):
        p = motor.pole_pairs
        if p not in (2, 4):
            raise ValueError("Coupe FOC disponible pour 4 ou 8 pôles")
        super().__init__()
        self.view.setMinimumSize(225, 120)
        w = (selected if selected and (selected.z, selected.pole_pairs) == (18*p, p)
             else winding.Winding(18*p, 2*p, 3, 7))
        g = fm.StatorGeometry(slot_width=4. if p == 4 else 6.)
        self.w = w
        self.case = fm.FemCase(w, g, material="linear")
        self.theta = np.arange(180)*(2*np.pi/180)
        self.phasors = winding.fundamental_phasors(w, 1)
        table = winding.slot_table(w)
        layers = [side for s in table for side in (s.top, s.bottom)]
        self.indices = [winding.PHASES.index(ph) for ph, sign in layers]
        self.signs = np.array([sign for ph, sign in layers])
        slots = np.asarray(list(fm.slot_sections(self.case)))[:, [[2, 3, 6, 7], [3, 4, 5, 6]]]
        faces = np.concatenate([ring(self.theta, 43, 51), ring(self.theta, 88, 96),
                                slots.reshape(-1, 4, 2)])
        tri = faces[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3, 2)
        self.surface_mm = np.dstack((tri, np.full(tri.shape[:2], g.stack/2+.08)))
        self.sample_state = None
        self.camera.setCurrentIndex(3)
        self.present(self.case, cage.Cage(bars=44 if p == 4 else 28))
        for widget in (self.group, self.state, self.copper, self.opening, self.opening_label,
                       self.cut, self.cut_label, self.field_mode):
            widget.hide()
        self.component.connect(self.explain)
        self.bridge.locationPicked.connect(self.select_side)
        self.last_key = ""

    def parts(self, *key):
        return [replace(part, spin="motor") if part.group in ("rotor", "bars") else part
                for part in super().parts(*key) if part.group in ("rotor", "bars", "stator", "top", "bottom")]

    def refresh(self):
        super().refresh()
        if self.data:
            for control in (self.opening, self.opening_label, self.cut, self.cut_label):
                control.hide()
            if self.sample_state:
                self.display(*self.sample_state)

    def select_side(self, x, y):
        angle = np.arctan2(y, x)
        slot = round(angle*self.w.z/(2*np.pi)) % self.w.z
        local = x*np.cos(slot*2*np.pi/self.w.z)+y*np.sin(slot*2*np.pi/self.w.z)
        g = self.case.geometry
        if g.r_bore+g.lip <= local <= g.r_bore+g.lip+g.slot_depth:
            layer = "top" if local < g.r_bore+g.lip+g.slot_depth/2 else "bottom"
            self.explain(f"{layer}_{slot}")

    def explain(self, key):
        self.last_key = key
        if self.sample_state:
            self.display(*self.sample_state)

    def display(self, result, j):
        if not self.available:
            return
        self.sample_state = result, j
        d = result.data
        angle = d["mechanical_rad"][j]
        self.bridge.set_angles(angle, 0., 0.)
        self.bridge.mark(33*np.cos(angle), 33*np.sin(angle), self.half+.25)
        currents = np.array([d[key][j] for key in ("ia_A", "ib_A", "ic_A")])
        peak = result.settings.current_rms*np.sqrt(2)
        spatial = np.exp(1j*self.w.pole_pairs*(self.theta+np.pi/len(self.theta)))
        mmf = currents @ self.phasors
        distribution = (mmf*spatial).real/(1.5*abs(self.phasors[0])*peak)
        # Refer rotor flux to the spatial axis of phase A in this slot table.
        phi = d["rotor_rad"][j]-np.angle(self.phasors[0])
        rotor = (spatial*np.exp(-1j*phi)).real*d["rotor_Wb"][j]/result.settings.machine.nominal_flux
        sides = currents[self.indices]*self.signs
        signal = np.clip(np.r_[rotor, distribution, sides/peak], -1, 1)
        base = np.array([.12, .18, .24])
        rgba = np.ones((len(signal), 4))
        positive = np.where(signal[:, None] > 0, [.19, .95, .98], [1., .51, .19])
        rgba[:, :3] = base + (positive-base)*abs(signal[:, None])
        self.bridge.set_overlay(self.surface_mm, np.repeat(rgba, 2, axis=0))
        detail = "Flux / FMM / i"
        layer, _, number = self.last_key.partition("_")
        if layer in ("top", "bottom"):
            value = sides[2*int(number)+(layer == "bottom")]
            detail = f"Encoche {int(number)+1} · {'haut' if layer == 'top' else 'bas'} · {value:+.3f} A"
        status = "Réduction thermique" if d["derating"][j] else "Limite nominale"
        self.note.setText(f"Z {self.w.z} · analytique, sans FEMM · jaune = rotor\n"
                          f"{detail} · cyan + / cuivre −\n{status} · {d['limit_A'][j]:.2f} A crête")
