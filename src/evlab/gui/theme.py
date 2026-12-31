"""EV-LAB theme: applies the palette of evlab.palette to Qt (style.qss) and pyqtgraph. Presentation only.

The colours themselves live in src/evlab/palette.py (no Qt), shared with io/figures.py;
this module keeps the current theme, builds the stylesheet, styles the plots and
remembers the choice with QSettings. style.qss uses the palette roles as @tokens.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from evlab import palette as _palette
from evlab.palette import (  # re-exported: the GUI and its tests use theme.<name>
    DARK,
    DEFAULT_THEME,
    DISPLAY_FAMILIES,
    FONT_FAMILIES,
    MONO_FAMILIES,
    LIGHT,
    PALETTES,
    SERIES,
    TEXT_PAIRS,
    THEMES,
    contrast,
)

THEME_LABELS = {LIGHT: "Thème clair", DARK: "Thème sombre"}  # « Studio clair », « Studio graphite »
FONT_POINT_SIZE = 10
SETTINGS_ORG, SETTINGS_APP, SETTINGS_KEY = "ENP Alger", "EV-Traction Lab", "theme"  # kept: remembered settings survive
PLOT_FONT_POINT_SIZE = 9.0  # tick labels and axis labels of the pyqtgraph plots
QSS = Path(__file__).with_name("style.qss")
ICONS = Path(__file__).with_name("icons")  # icons/<theme>/: spin and combo arrows, check mark

_current = DEFAULT_THEME


def _stack(families) -> str:
    return ", ".join(f'"{f}"' for f in families)


def palette(name: str | None = None) -> dict[str, str]:
    """Colours of a theme by role ("light" or "dark"; None: the current one)."""
    return _palette.palette(_current if name is None else name)


def current() -> str:
    """Name of the theme applied last (DEFAULT_THEME, « Studio graphite », before any apply)."""
    return _current


def color(role: str) -> str:
    """Colour of a role in the current theme, or of a data series (SERIES)."""
    return SERIES[role] if role in SERIES else palette()[role]


def stylesheet(name: str | None = None) -> str:
    """style.qss with every @role token replaced by its colour in the theme."""
    pal = palette(name)
    text = re.sub(r"/\*.*?\*/", "", QSS.read_text(encoding="utf-8"), flags=re.DOTALL)  # drop comments
    for role in sorted(pal, key=len, reverse=True):  # @primary_hover before @primary
        text = text.replace(f"@{role}", pal[role])
    text = text.replace("@font", _stack(FONT_FAMILIES))
    text = text.replace("@display", _stack(DISPLAY_FAMILIES))
    text = text.replace("@mono", _stack(MONO_FAMILIES))
    text = text.replace("@icons", (ICONS / (_current if name is None else name)).resolve().as_posix())
    leftover = sorted(set(re.findall(r"@\w+", text)))
    if leftover:
        raise ValueError(f"style.qss uses unknown theme roles: {leftover}")
    return text


def mpl_rc(name: str | None = None) -> dict:
    """matplotlib rcParams of a theme (None: the current one), from evlab.palette."""
    return _palette.mpl_rc(_current if name is None else name)


def pen(series: str, width: float = 2.0, dash: bool = False):
    """pyqtgraph pen of a data series (SERIES key) or palette role."""
    import pyqtgraph as pg
    from PySide6.QtCore import Qt

    kw = {"style": Qt.PenStyle.DashLine} if dash else {}
    return pg.mkPen(color(series), width=width, **kw)


def set_role(widget, role: str | None) -> None:
    """Give a widget a style role of style.qss (muted, error, success, note, warning, primary) and repolish."""
    widget.setProperty("role", role or "")
    st = widget.style()
    st.unpolish(widget)
    st.polish(widget)


def _style_plot(pw, pal: dict[str, str]) -> None:
    import pyqtgraph as pg
    from PySide6.QtGui import QFont

    pw.setBackground(pal["plot_bg"])
    item = pw.getPlotItem()
    tick_font = QFont()
    tick_font.setFamilies(list(MONO_FAMILIES))
    tick_font.setPointSizeF(PLOT_FONT_POINT_SIZE + (pw.property("tickExtra") or 0))
    label_font = QFont(tick_font)
    label_font.setFamilies(list(FONT_FAMILIES))
    for name in ("left", "bottom", "right", "top"):
        axis = item.getAxis(name)
        axis.setPen(pg.mkPen(pal["plot_axis"]))
        axis.setTickPen(pg.mkPen(pal["grid"]))
        axis.setTextPen(pg.mkPen(pal["plot_fg"]))
        axis.setTickFont(tick_font)
        if axis.label is not None:
            axis.label.setDefaultTextColor(pg.mkColor(pal["plot_fg"]))
            axis.label.setFont(label_font)
    if item.titleLabel.text:
        item.titleLabel.setText(item.titleLabel.text, size="10pt", color=pal["text"])  # panel-sized plot titles
    item.titleLabel.item.setDefaultTextColor(pg.mkColor(pal["text"]))
    if item.legend is not None:
        item.legend.setLabelTextColor(pal["plot_fg"])
        item.legend.setBrush(pg.mkBrush(pal["card"] + "E6"))
        item.legend.setPen(pg.mkPen(pal["border"]))


@lru_cache(maxsize=1)
@lru_cache(maxsize=1)
def register_fonts() -> None:
    """DejaVu Sans Mono from matplotlib's data: the monospace stack always has a member, on any system."""
    import matplotlib
    from PySide6.QtGui import QFontDatabase

    QFontDatabase.addApplicationFont(str(Path(__file__).parent / "fonts" / "Inter-Regular.ttf"))
    ttf = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSansMono.ttf"
    if ttf.exists():
        QFontDatabase.addApplicationFont(str(ttf))


def mono_font(point_size: float = 9.0):
    """QFont of the monospace stack (precision readouts: indices, crosshair values)."""
    from PySide6.QtGui import QFont

    f = QFont()
    f.setFamilies(list(MONO_FAMILIES))
    f.setPointSizeF(point_size)
    f.setStyleHint(QFont.StyleHint.Monospace)
    return f


def apply(app, name: str = DEFAULT_THEME) -> None:
    """Apply a theme to the application: font, style.qss, pyqtgraph defaults, existing plots."""
    global _current
    import pyqtgraph as pg
    from PySide6.QtGui import QFont

    if app is None:
        raise ValueError("theme.apply needs a QApplication (create it first)")
    pal = palette(name)
    _current = name
    register_fonts()
    font = QFont()
    font.setFamilies(list(FONT_FAMILIES))
    font.setPointSize(FONT_POINT_SIZE)  # tabular figures only in readouts (widgets.ReadoutLabel): app-wide they
    if app.font() != font:
        app.setFont(font)
    css = stylesheet(name)
    if app.styleSheet() != css:
        app.setStyleSheet(css)
    pg.setConfigOptions(antialias=True, background=pal["plot_bg"], foreground=pal["plot_fg"])
    for w in app.allWidgets():
        if isinstance(w, pg.PlotWidget):
            _style_plot(w, pal)


def style_plot(pw) -> None:
    """Style one pyqtgraph PlotWidget with the current theme (axes, title, legend, background)."""
    _style_plot(pw, palette())


def _settings():
    from PySide6.QtCore import QSettings

    return QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, SETTINGS_ORG, SETTINGS_APP)


def saved() -> str:
    """Theme remembered by QSettings (DEFAULT_THEME, « Studio graphite », if none or unknown)."""
    name = _settings().value(SETTINGS_KEY, DEFAULT_THEME)
    return name if name in THEMES else DEFAULT_THEME


def save(name: str) -> None:
    """Remember the theme with QSettings."""
    palette(name)  # validates
    s = _settings()
    s.setValue(SETTINGS_KEY, name)
    s.sync()
