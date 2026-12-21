"""Two projections of the same sampled state, with independent A and Wb scales."""
from __future__ import annotations

from cmath import rect
from math import degrees, hypot

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from evlab.core import induction
from evlab.gui import theme


class VectorScope(QWidget):
    """The controller's held axis is used even when the estimated flux is small."""

    def __init__(self):
        super().__init__()
        self.setAccessibleName("Courant et flux rotorique dans les repères fixe et tournant")
        self.setMinimumSize(420, 214)
        self.sample = None

    def bind(self, result):
        d = result.data
        # Fixed for the whole record, including any overcurrent trip.
        self.amps = max(float(d["limit_A"].max()), float(d["peak_A"].max()), 1.e-9)
        self.weber = max(result.settings.machine.nominal_flux, float(d["rotor_Wb"].max()))
        self.sample = None

    def seek(self, result, j):
        d = result.data
        current = complex(induction.clarke([d[key][j] for key in ("ia_A", "ib_A", "ic_A")]))
        flux = rect(d["rotor_Wb"][j], d["rotor_rad"][j])
        angle = d["estimate_rad"][j]
        dq = complex(induction.park(current, angle))
        rotor = complex(induction.park(flux, angle))
        self.sample = ((current, flux), (dq, rotor))
        self.limit = d["limit_A"][j]
        self.orientation = angle
        self.oriented = bool(d["oriented"][j])
        self.mechanical = d["mechanical_rad"][j]
        self.torque = result.settings.machine.torque(rotor, dq)
        self.setAccessibleDescription(
            f"iα {current.real:.4g} A, iβ {current.imag:.4g} A, id {dq.real:.4g} A, iq {dq.imag:.4g} A, "
            f"ψd {rotor.real:.4g} Wb, ψq {rotor.imag:.4g} Wb, couple {self.torque:.4g} N·m")
        self.update()

    def paintEvent(self, event):
        if self.sample is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width()/2, self.height()
        radius = min(w/2-26, (h-110)/2)
        center = (h-42)/2
        p.fillRect(self.rect(), QColor(theme.color("plot_bg")))

        def pen(role, width=1, dash=False):
            p.setPen(QPen(QColor(theme.color(role)), width, Qt.PenStyle.DashLine if dash else Qt.PenStyle.SolidLine))

        def text(left, y, width, string, role="text"):
            pen(role)
            p.drawText(QRectF(left, y, width, 18), Qt.AlignmentFlag.AlignCenter, string)

        def arrow(start, end, role):
            pen(role, 2.6)
            dx, dy = end.x()-start.x(), end.y()-start.y()
            length = hypot(dx, dy)
            p.drawLine(start, end)
            if length > 5:
                v = QPointF(dx, dy)/length
                side = QPointF(-v.y(), v.x())*3
                p.setBrush(QColor(theme.color(role)))
                p.drawPolygon(QPolygonF([end, end-v*7+side, end-v*7-side]))
                p.setBrush(Qt.BrushStyle.NoBrush)

        pen("border")
        p.drawLine(QPointF(w, 10), QPointF(w, h-33))
        for side, (i, flux) in enumerate(self.sample):
            a, b = ("d", "q") if side else ("α", "β")
            left = w*side
            x = left+w/2
            o = QPointF(x, center)
            def pos(z):
                return o + QPointF(z.real, -z.imag)*radius
            text(left, 2, w, "PARK    /    Axe d estimé" if side else "CLARKE    /    Stator fixe")
            pen("grid")
            p.drawEllipse(o, radius, radius)
            p.drawEllipse(o, radius/2, radius/2)
            p.drawLine(pos(-1.), pos(1.))
            p.drawLine(pos(-1j), pos(1j))
            text(x+radius+1, center-10, 22, a, "muted")
            text(x+3, center-radius-10, 22, b, "muted")
            pen("muted", 1, True)
            r = radius*self.limit/self.amps
            p.drawEllipse(o, r, r)
            if not side:
                pen("muted", 1.3, True)
                axis = rect(1., self.orientation)
                p.drawLine(pos(-axis), pos(axis))
                p.drawEllipse(pos(axis), 3, 3)
            pen("primary", 1, True)
            point = pos(i/self.amps)
            p.drawLine(point, pos(i.real/self.amps))
            p.drawLine(point, pos(1j*i.imag/self.amps))
            arrow(o, pos(flux/self.weber), "note" if theme.current() == theme.LIGHT else "orange")
            arrow(o, point, "primary")
            text(left, h-65, w, f"i{a} {i.real:+.2f}    i{b} {i.imag:+.2f} A", "primary")
            text(left, h-46, w, f"ψ{a} {flux.real:+.3f}    ψ{b} {flux.imag:+.3f} Wb",
                 "note" if theme.current() == theme.LIGHT else "orange")
        text(0, h-22, 2*w, f"Rayon   {self.amps:.2f} A  /  {self.weber:.3f} Wb     ·     - -  I max {self.limit:.2f} A", "muted")
        p.end()

    def explanation(self):
        axis = "axe d estimé" if self.oriented else "axe d maintenu · flux faible"
        return (f"θ mécanique {degrees(self.mechanical):+.1f}°   ·   {axis} {degrees(self.orientation):+.1f}°"
                f"   ·   Cₑ = 1,5 p (Lm/Lr) (ψd iq − ψq id) = {self.torque:+.3f} N·m")
