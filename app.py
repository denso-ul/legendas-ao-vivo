"""Live Subtitles: translated subtitles on top of the screen."""
import ctypes, ctypes.wintypes, json, os, sys, time
from paths import DATA_DIR
if sys.stdout is None or os.path.basename(sys.executable).lower().startswith("pythonw"):  # no console
    os.makedirs(DATA_DIR, exist_ok=True)
    sys.stdout = sys.stderr = open(os.path.join(DATA_DIR, "log.txt"), "w", encoding="utf-8", buffering=1)
import engine
import i18n
import migrate
from i18n import T
import setup_models
import translators
from engine import LANGUAGES, Engine
from settings import STYLES, SettingsWindow
from PySide6.QtCore import QAbstractNativeEventFilter, QLockFile, QObject, QPoint, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (QAction, QActionGroup, QColor, QCursor, QFont, QIcon, QPainter, QPen, QPixmap,
                           QTextBlockFormat, QTextCharFormat, QTextCursor, QTextDocument)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QDialog, QMenu, QSystemTrayIcon, QWidget

VERSION = "1.2"
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")
DEFAULTS = {**engine.DEFAULTS,
          # position and size
          "position": "bottom-center", "pos": None, "monitor": "", "margin": 60, "width": 60, "font_size": 26, "previous_lines": 1,
          "padding": 12, "locked": False, "click_through": False,
          # text
          "font_family": "Segoe UI", "bold": True, "italic": False, "align": "center", "uppercase": False,
          "line_height": 110, "color": "#ffffff", "outline": 0, "outline_color": "#000000", "shadow": True,
          # background
          "background": "box", "background_color": "#0a0c12", "opacity": 80, "corners": 12, "border": 0, "border_color": "#2563eb",
          # general
          "interface": None, "hide_after": 8, "save_text": False, "hotkeys": True, "start_in_tray": False, "tray_hint_shown": False, "my_styles": {},
          "voice_colors": ["#ffffff", "#ffd84d", "#5ad1ff", "#7dff8a", "#ff8fc7", "#ffa95c", "#c3a6ff", "#ff7b7b"]}
HOTKEYS = {1: (0x4C, "hide"), 2: (0x50, "pause"), 3: (0x26, "bigger"), 4: (0x28, "smaller"),
      5: (0x54, "language")}  # L, P, arrow up, arrow down, T
SAMPLE = [("This is a sample subtitle.", 0), ("And this is someone else speaking.", 1)]


def load_config():
    cfg, saved = json.loads(json.dumps(DEFAULTS)), {}
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            saved = {k: v for k, v in migrate.upgrade(json.load(f)).items() if k in DEFAULTS}
    except (OSError, ValueError, AttributeError):
        pass
    cfg.update(saved)
    if not isinstance(cfg["fixes"], dict):  # version 1.0 only stored the Portuguese ones
        cfg["fixes"] = {"pt": str(cfg["fixes"])}
    cfg["interface"] = i18n.set_language(cfg["interface"])
    if "target" not in saved:
        cfg["target"] = cfg["interface"]  # first run: subtitles in the Windows language
    cfg["paused"] = False
    return cfg


class Bridge(QObject):
    engine_event = Signal(dict)


class Hotkeys(QAbstractNativeEventFilter):
    """Ctrl+Alt+key from any program."""

    def __init__(self, action):
        super().__init__()
        self.action, self.u = action, ctypes.windll.user32
        QApplication.instance().installNativeEventFilter(self)

    def enable(self, sim):
        for i, (vk, _) in HOTKEYS.items():
            self.u.UnregisterHotKey(None, i)
            if sim:
                self.u.RegisterHotKey(None, i, 0x1 | 0x2, vk)

    def nativeEventFilter(self, kind, msg):
        if kind == b"windows_dispatcher_MSG":
            m = ctypes.wintypes.MSG.from_address(int(msg))
            if m.message == 0x0312 and m.wParam in HOTKEYS:
                self.action(HOTKEYS[m.wParam][1])
        return False, 0


def make_icon():
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#2563eb"))
    p.drawRoundedRect(2, 8, 60, 48, 12, 12)
    p.setBrush(QColor("white"))
    p.drawRoundedRect(12, 26, 40, 6, 3, 3)
    p.setBrush(QColor("#ffd84d"))
    p.drawRoundedRect(18, 40, 28, 6, 3, 3)
    p.end()
    return QIcon(pm)


class SubtitleWindow(QWidget):
    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.cfg = load_config()
        self.history, self.current, self.voice = [], "", None  # history: [id, text, voice]
        self.drag_offset = self.resizing = self.text_file = self.settings_window = self.text = None
        self.moved = False
        self.menu = self._build_menu()
        self.tray = QSystemTrayIcon(make_icon(), self)
        self.tray.setToolTip(f"{T("Live Subtitles")} {VERSION}")
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(lambda r: self.toggle_window() if r == QSystemTrayIcon.Trigger else None)
        self.tray.show()
        self.hide_timer = QTimer(self, singleShot=True)
        self.hide_timer.timeout.connect(self.clear_text)
        self.setWindowFlag(Qt.WindowTransparentForInput, self.cfg["click_through"])
        self.hotkeys = Hotkeys(self.on_hotkey)
        self.hotkeys.enable(self.cfg["hotkeys"])
        for signal in (QApplication.instance().screenAdded, QApplication.instance().screenRemoved):
            signal.connect(lambda *_: QTimer.singleShot(500, self.redraw))
        self.display(T("Starting…"))
        self.show()
        self.bridge = Bridge()
        self.bridge.engine_event.connect(self.on_event)
        self.engine = Engine(self.bridge.engine_event.emit, self.cfg, sys.argv[1] if len(sys.argv) > 1 else None)
        self.engine.start()

    # ------------------------------------------------------------ menu and actions
    def _build_menu(self):
        m = QMenu()
        a = m.addAction(T("Open the app"), self.open_settings)
        m.setDefaultAction(a)
        a = QAction(T("Show subtitles"), m, checkable=True)
        m.aboutToShow.connect(lambda a=a: a.setChecked(self.isVisible()))
        a.triggered.connect(lambda v: self.setVisible(v))
        m.addAction(a)
        self.pause_action = QAction(T("Pause subtitles"), m, checkable=True, checked=self.cfg["paused"])
        self.pause_action.toggled.connect(lambda v: self.set_option("paused", v))
        m.addAction(self.pause_action)
        m.addSeparator()
        sub = m.addMenu(T("Style"))
        sub.aboutToShow.connect(lambda: self._fill_styles_menu(sub))
        for heading, key, op in (
            ("Position on screen", "position", [("Top", "top-center"), ("Middle", "middle-center"), ("Bottom", "bottom-center")]),
            ("Text size", "font_size", [("Small", 20), ("Medium", 26), ("Large", 36), ("Huge", 50)]),
            ("Video language", "source", [("Detect automatically", None)] + [(n, k) for k, (n, _) in LANGUAGES.items()]),
            ("Translate to", "target", [(n, k) for k, (n, _) in LANGUAGES.items()]),
            ("Translate with", "translator", [(x["name"], k) for k, x in translators.SERVICES.items()]),
        ):
            sub2, g = m.addMenu(T(heading)), QActionGroup(m)
            g.setExclusionPolicy(QActionGroup.ExclusionPolicy.ExclusiveOptional)
            for name, v in op:
                a = QAction(T(name), g, checkable=True)
                a.triggered.connect(lambda _=False, c=key, v=v: self.set_from_menu(c, v))
                sub2.addAction(a)
                sub2.aboutToShow.connect(lambda a=a, c=key, v=v: a.setChecked(self.cfg[c] == v))
        m.addAction(T("Forget voices (new video)"), self.forget_voices)
        m.addSeparator()
        m.addAction(T("Quit"), self.quit_app)
        return m

    def _fill_styles_menu(self, sub):
        sub.clear()
        for name, style in {**STYLES, **self.cfg["my_styles"]}.items():
            sub.addAction(T(name), lambda e=style: self.apply_style(e))

    def apply_style(self, style):
        colors = list(self.cfg["voice_colors"])
        colors[0] = style.get("color", colors[0])  # the first voice follows the style color
        self.set_options({**{k: v for k, v in style.items() if k in DEFAULTS}, "voice_colors": style.get("voice_colors", colors)})

    def set_interface(self, code):
        changes = {"interface": code}
        if self.cfg["target"] == self.cfg["interface"]:
            changes["target"] = code  # subtitles follow the app language
        i18n.set_language(code)
        self.set_options(changes)
        old, self.menu = self.menu, self._build_menu()
        self.tray.setContextMenu(self.menu)
        self.tray.setToolTip(f"{T("Live Subtitles")} {VERSION}")
        old.deleteLater()

    def cycle_target(self):
        order = ["pt", "en", "es"]
        d = self.cfg["target"]
        fresh = order[(order.index(d) + 1) % 3] if d in order else self.cfg["interface"]
        self.set_option("target", fresh)
        self.display(T("Translating to: {}").format(T(LANGUAGES[fresh][0])))

    def toggle_subtitles(self):
        self.setVisible(not self.isVisible())

    def on_hotkey(self, which):
        if which == "hide":
            self.toggle_subtitles()
        elif which == "pause":
            self.pause_action.toggle()
        elif which == "language":
            self.cycle_target()
        else:
            self.set_option("font_size", min(90, max(12, self.cfg["font_size"] + (2 if which == "bigger" else -2))))

    def set_from_menu(self, key, v):
        self.set_option(key, v)
        if self.settings_window and self.settings_window.isVisible():
            self.settings_window.build()

    def toggle_window(self):
        if self.settings_window and self.settings_window.isVisible():
            self.settings_window.to_tray()
        else:
            self.open_settings()

    def open_settings(self):
        if not self.settings_window:
            self.settings_window = SettingsWindow(self)
        self.settings_window.build()
        self.settings_window.showNormal()
        self.settings_window.raise_()
        self.settings_window.activateWindow()
        self.redraw()

    def set_option(self, key, v):
        self.set_options({key: v})

    def set_options(self, changes):
        self.cfg.update(changes)  # the engine reads this same dictionary
        self.store()
        if {"translator", "models", "urls"} & changes.keys():
            self.reset_translator()
        if "click_through" in changes:
            self.apply_click_through()
        if "hotkeys" in changes:
            self.hotkeys.enable(changes["hotkeys"])
        if "paused" in changes:
            self.display(T("Subtitles paused" if changes["paused"] else "Listening…"))
        self.redraw()

    def reset_translator(self):
        if getattr(self.engine, "reviser", None):
            self.engine.reviser.reset()

    def forget_voices(self):
        if getattr(self.engine, "voices", None):
            self.engine.voices.reset()

    def restore_defaults(self):
        changes = json.loads(json.dumps(DEFAULTS))
        for k in ("models", "urls", "my_styles"):  # keep what the user created
            changes[k] = self.cfg[k]
        changes["interface"] = changes["target"] = self.cfg["interface"]
        self.pause_action.setChecked(False)
        self.set_options(changes)
        self.clear_text()

    def apply_click_through(self):
        if bool(self.windowFlags() & Qt.WindowTransparentForInput) != self.cfg["click_through"]:
            was_visible = self.isVisible()
            self.setWindowFlag(Qt.WindowTransparentForInput, self.cfg["click_through"])
            self.setVisible(was_visible)

    def store(self):
        os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
        with open(CONFIG_FILE + ".new", "w", encoding="utf-8") as f:
            json.dump(self.cfg, f, ensure_ascii=False, indent=1)
        os.replace(CONFIG_FILE + ".new", CONFIG_FILE)

    # ------------------------------------------------------------ engine events
    def on_event(self, e):
        kind = e["kind"]
        if kind in ("status", "error"):
            self.display(("⚠ " if kind == "error" else "") + e["text"])
        elif kind == "notice":  # doesn't clear the subtitle
            self.tray.showMessage("Live Subtitles", e["text"], QSystemTrayIcon.Warning, 6000)
        elif kind == "revision":  # online translation replaces the local one
            for h in self.history:
                if h[0] == e["id"]:
                    h[1] = e["text"]
                    self.redraw()
                    self.restart_timer()
            if self.cfg["save_text"]:
                self.save_line(e)
        elif kind == "partial":
            self.current, self.voice = e["text"], e["voice"]
            self.redraw()
            self.restart_timer()
        elif kind == "final":
            self.history = (self.history + [[e["id"], e["text"], e["voice"]]])[-6:]
            self.current = ""
            self.redraw()
            self.restart_timer()
            if self.cfg["save_text"] and not e["provisional"]:
                self.save_line(e)

    def save_line(self, e):
        if not self.text_file:
            folder = os.path.join(DATA_DIR, "translations")
            os.makedirs(folder, exist_ok=True)
            self.text_file = os.path.join(folder, time.strftime("%Y-%m-%d_%Hh%M.txt"))
        voice = "" if e["voice"] is None else T("Voice {}: ").format(e["voice"] + 1)
        with open(self.text_file, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%H:%M:%S')}] {voice}{e["text"]}\n")

    def restart_timer(self):
        self.hide_timer.start(int(self.cfg["hide_after"] * 1000))

    def display(self, txt):
        self.history, self.current, self.voice = [], txt, None
        self.redraw()
        self.restart_timer()

    def clear_text(self):
        self.history, self.current = [], ""
        self.redraw()

    # ------------------------------------------------------------ appearance
    def voice_color(self, v):
        cs = self.cfg["voice_colors"]
        return self.cfg["color"] if v is None or not self.cfg["voices"] else cs[v % len(cs)]

    def lines(self):
        n = int(self.cfg["previous_lines"])
        if not self.current:
            n = max(n, 1)
        older = self.history[-n:] if n else []
        ls = [(t[-220:], v) for _, t, v in older] + ([(self.current, self.voice)] if self.current else [])
        if not ls and self.settings_window and self.settings_window.isVisible():
            ls = [(T(t), v) for t, v in SAMPLE]
        return [(t.upper() if self.cfg["uppercase"] else t, v) for t, v in ls if t]

    def _document(self, ls, width_px, color=None, outline=0):
        """Text ready to paint. color: forces a single color (shadow and outline)."""
        c = self.cfg
        d = QTextDocument()
        d.setDocumentMargin(0)
        font = QFont(c["font_family"])
        font.setPixelSize(int(c["font_size"]))
        font.setWeight(QFont.DemiBold if c["bold"] else QFont.Normal)
        font.setItalic(c["italic"])
        d.setDefaultFont(font)
        b = QTextBlockFormat()
        b.setAlignment({"left": Qt.AlignLeft, "right": Qt.AlignRight}.get(c["align"], Qt.AlignHCenter))
        b.setLineHeight(float(c["line_height"]), QTextBlockFormat.LineHeightTypes.ProportionalHeight.value)
        cur = QTextCursor(d)
        for i, (t, v) in enumerate(ls):
            f = QTextCharFormat()
            f.setForeground(QColor(color or self.voice_color(v)))
            if outline:
                f.setTextOutline(QPen(QColor(color), outline * 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            if i:
                cur.insertBlock()
            cur.setBlockFormat(b)
            cur.insertText(t, f)
        d.setTextWidth(width_px)
        return d

    def redraw(self):
        c, ls = self.cfg, self.lines()
        pad = int(c["padding"])
        self.setFixedWidth(max(200, int(self.area().width() * c["width"] / 100)))
        width_px = self.width() - pad * 4
        if ls:
            self.text = self._document(ls, width_px)
            while len(ls) > 1 and self.text.size().height() + pad * 2 > self.area().height():
                ls = ls[1:]  # doesn't fit the screen: drop the oldest sentence
                self.text = self._document(ls, width_px)
            fit_width = min(width_px, int(self.text.idealWidth()) + 1) + pad * 4
            self.layers = []  # painted before the text: (document, dx, dy)
            if c["shadow"]:
                s = max(1, c["font_size"] / 16)
                doc = self._document(ls, width_px, "#000000", 1)
                self.layers.append((doc, s, s))
            if c["outline"]:
                self.layers.append((self._document(ls, width_px, c["outline_color"], c["outline"]), 0, 0))
            height_px = int(self.text.size().height()) + pad * 2
            x = {"left": 0, "right": self.width() - fit_width}.get(c["align"], (self.width() - fit_width) // 2)
            self.box_rect = QRectF(x, 0, fit_width, height_px) if c["background"] == "fit" else QRectF(0, 0, self.width(), height_px)
        else:
            self.text, height_px = None, 20
        self.setFixedHeight(max(20, height_px))
        if self.drag_offset is None:
            self.reposition()
        self.update()

    def paintEvent(self, _):
        if not self.text:
            return
        c, p = self.cfg, QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        # almost invisible background: keeps the mouse working over the whole subtitle
        p.fillRect(self.rect(), QColor(0, 0, 0, 1))
        if c["background"] != "none":
            color = QColor(c["background_color"])
            color.setAlpha(int(255 * c["opacity"] / 100))
            p.setBrush(color)
            b = c["border"]
            p.setPen(QPen(QColor(c["border_color"]), b) if b else Qt.NoPen)
            p.drawRoundedRect(self.box_rect.adjusted(b / 2, b / 2, -b / 2, -b / 2), c["corners"], c["corners"])
        pad = int(c["padding"])
        for doc, dx, dy in self.layers + [(self.text, 0, 0)]:
            p.save()
            p.translate(pad * 2 + dx, pad + dy)
            doc.drawContents(p)
            p.restore()

    # ------------------------------------------------------------ position on screen
    def _free_screen(self):
        """Monitor where the subtitle was dropped, if it still exists."""
        if self.cfg["position"] == "free" and self.cfg["pos"]:
            return QApplication.screenAt(QPoint(*self.cfg["pos"]) - QPoint(0, 5))

    def area(self):
        """Chosen monitor, without the taskbar."""
        t = self._free_screen() or next((s for s in QApplication.screens() if s.name() == self.cfg["monitor"]), None)
        return (t or QApplication.primaryScreen()).availableGeometry()

    def reposition(self):
        a, w, h, mg = self.area(), self.width(), self.height(), int(self.cfg["margin"])
        if self._free_screen():
            x, y = self.cfg["pos"][0] - w // 2, self.cfg["pos"][1] - h  # grows upwards
        else:
            position = self.cfg["position"] if "-" in self.cfg["position"] else "bottom-center"
            vert, horiz = position.split("-")
            x = {"left": a.left() + mg, "right": a.right() - mg - w}.get(horiz, a.center().x() - w // 2)
            y = {"top": a.top() + mg, "middle": a.center().y() - h // 2}.get(vert, a.bottom() - mg - h)
        # never leaves the screen
        self.move(max(a.left(), min(x, a.right() - w + 1)), max(a.top(), min(y, a.bottom() - h + 1)))

    # ------------------------------------------------------------ mouse
    def _on_edge(self, x):
        return x < 12 or x > self.width() - 12

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and not self.cfg["locked"]:
            self.moved = False
            if self._on_edge(e.position().x()):
                self.resizing = True
            else:
                self.drag_offset = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if self.resizing:
            middle = self.frameGeometry().center().x()
            width_px = 2 * abs(QCursor.pos().x() - middle) / self.area().width() * 100
            self.cfg["width"] = int(max(20, min(100, width_px)))
            self.redraw()
        elif self.drag_offset is not None:
            self.moved = True
            self.move(e.globalPosition().toPoint() - self.drag_offset)
        else:
            lock = self.cfg["locked"]
            self.setCursor(Qt.ArrowCursor if lock else Qt.SizeHorCursor if self._on_edge(e.position().x())
                           else Qt.SizeAllCursor)

    def mouseReleaseEvent(self, _):
        if self.drag_offset is not None and self.moved:
            b = self.pos() + QPoint(self.width() // 2, self.height())
            self.cfg.update(position="free", pos=[b.x(), b.y()])
        if self.resizing or self.moved:
            self.store()
            if self.settings_window and self.settings_window.isVisible():
                self.settings_window.build()
        self.drag_offset = self.resizing = None
        self.moved = False

    def wheelEvent(self, e):
        if self.cfg["locked"]:
            return
        d = 1 if e.angleDelta().y() + e.angleDelta().x() > 0 else -1
        if e.modifiers() & Qt.ShiftModifier:
            self.set_option("width", max(20, min(100, self.cfg["width"] + 2 * d)))
        else:
            self.set_option("font_size", max(12, min(90, self.cfg["font_size"] + d)))

    def mouseDoubleClickEvent(self, _):
        self.open_settings()

    def contextMenuEvent(self, e):
        self.menu.popup(e.globalPos())

    def quit_app(self):
        self.tray.hide()
        self.engine.stop.set()
        os._exit(0)


def main():
    q = QApplication(sys.argv)
    q.setQuitOnLastWindowClosed(False)
    q.setWindowIcon(make_icon())
    os.makedirs(DATA_DIR, exist_ok=True)
    cfg = load_config()  # sets the language of the messages
    lock = QLockFile(os.path.join(DATA_DIR, "app.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):  # already open: just bring the window forward
        s = QLocalSocket()
        s.connectToServer("LegendasAoVivo")
        s.waitForConnected(1000)
        return 0
    missing = setup_models.missing_files()
    if missing and setup_models.SetupDialog(missing).exec() != QDialog.Accepted:
        return 1
    j = SubtitleWindow()
    server = QLocalServer()
    QLocalServer.removeServer("LegendasAoVivo")
    server.newConnection.connect(lambda: (server.nextPendingConnection().close(), j.open_settings()))
    server.listen("LegendasAoVivo")
    if not cfg["start_in_tray"]:
        j.open_settings()
    return q.exec()


if __name__ == "__main__":
    sys.exit(main())
