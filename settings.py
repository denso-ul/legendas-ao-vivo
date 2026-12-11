"""Settings window: everything applies instantly, except where noted."""
import os, threading

import i18n
import translators
from i18n import T
from paths import DATA_DIR
from engine import LANGUAGES, list_outputs
from PySide6.QtCore import QEvent, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QComboBox, QFontComboBox, QFormLayout, QFrame,
                               QGridLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QPlainTextEdit, QPushButton,
                               QScrollArea, QSlider, QTabWidget, QVBoxLayout, QWidget)

# what a style stores
STYLE_KEYS = ["font_family", "bold", "italic", "uppercase", "align", "line_height", "color", "outline",
                 "outline_color", "shadow", "background", "background_color", "opacity", "corners", "border", "border_color", "padding"]
_classic = dict(font_family="Segoe UI", bold=True, italic=False, uppercase=False, align="center", line_height=110,
             color="#ffffff", outline=0, outline_color="#000000", shadow=True, background="box", background_color="#0a0c12",
             opacity=80, corners=12, border=0, border_color="#2563eb", padding=12)
STYLES = {
    "Classic": _classic,
    "Cinema": {**_classic, "font_family": "Arial", "color": "#ffe066", "outline": 2, "background": "none"},
    "YouTube": {**_classic, "font_family": "Arial", "bold": False, "shadow": False, "background": "fit",
                "background_color": "#000000", "opacity": 75, "corners": 3, "padding": 5},
    "Subtle": {**_classic, "bold": False, "color": "#e6e6e6", "background": "fit", "opacity": 40, "corners": 16},
    "Light": {**_classic, "color": "#111111", "shadow": False, "background_color": "#ffffff", "opacity": 92,
              "voice_colors": ["#111111", "#a16207", "#0369a1", "#15803d", "#be185d", "#c2410c", "#6d28d9", "#b91c1c"]},
    "Neon": {**_classic, "color": "#7df9ff", "background_color": "#0b0220", "opacity": 85, "border": 2, "border_color": "#ff2bd6"},
}
_palette = ["#ffffff", "#ffd84d", "#5ad1ff", "#7dff8a", "#ff8fc7", "#ffa95c", "#c3a6ff", "#ff7b7b"]
for _e in STYLES.values():
    _e.setdefault("voice_colors", [_e["color"]] + _palette[1:])
STYLES["Cinema"]["voice_colors"][1] = "#ffffff"
POSITIONS = [["top-left", "top-center", "top-right"],
           ["middle-left", "middle-center", "middle-right"],
           ["bottom-left", "bottom-center", "bottom-right"]]


class SettingsWindow(QWidget):
    tested = Signal(str)
    models_found = Signal(list)

    def __init__(self, subtitle):
        super().__init__(None, Qt.Window)
        self.subtitle, self.cfg = subtitle, subtitle.cfg
        self.resize(660, 600)
        self.box = QVBoxLayout(self)
        self.tabs = None
        self.tested.connect(lambda t: self.status.setText(t))
        self.models_found.connect(self.show_models)

    def build(self):
        self.setWindowTitle(T("Live Subtitles"))
        open_tab = self.tabs.currentIndex() if self.tabs else 0
        while self.box.count():
            w = self.box.takeAt(0).widget()
            if w:
                w.hide()
                w.deleteLater()
        self.tabs = QTabWidget()
        self.box.addWidget(self.tabs)
        languages = [(n, k) for k, (n, _) in LANGUAGES.items()]

        # ---- the essentials, on a single page
        f = self.add_tab("Subtitle")
        self.note(f, "Feel free to experiment: the sample subtitle on screen changes instantly.")
        self.style_buttons(f)
        self.position_grid(f)
        self.slider(f, "Text size", "font_size", 12, 90, " px")
        self.slider(f, "Subtitle width", "width", 20, 100, "% of screen")
        self.dropdown(f, "Background", "background", [("Full box", "box"), ("Behind text only", "fit"), ("No background", "none")])
        self.color_button(f, "Background color", "background_color")
        self.slider(f, "Background opacity", "opacity", 0, 100, "%")
        # with one color per voice, the first voice is the main color
        self.color_button(f, "Text color", ("voice_colors", 0) if self.cfg["voices"] else "color")
        self.note(f, "Right on the subtitle: drag to move, pull the sides to widen, scroll the mouse wheel "
                     "to change the text size, and double-click to open this window.")

        # ---- details
        f = self.add_tab("More options")
        self.heading(f, "Text")
        font_combo = QFontComboBox()
        font_combo.setCurrentFont(QFont(self.cfg["font_family"]))
        font_combo.currentFontChanged.connect(lambda x: self.subtitle.set_option("font_family", x.family()))
        f.addRow(T("Font"), font_combo)
        self.checkbox(f, "Bold", "bold")
        self.checkbox(f, "Italic", "italic")
        self.checkbox(f, "ALL CAPS", "uppercase")
        self.dropdown(f, "Align", "align", [("Left", "left"), ("Center", "center"), ("Right", "right")])
        self.slider(f, "Line spacing", "line_height", 80, 200, "%")
        self.checkbox(f, "Shadow", "shadow")
        self.slider(f, "Outline", "outline", 0, 8, " px")
        self.color_button(f, "Outline color", "outline_color")
        self.heading(f, "Background")
        self.slider(f, "Rounded corners", "corners", 0, 40, " px")
        self.slider(f, "Padding around text", "padding", 2, 40, " px")
        self.slider(f, "Border", "border", 0, 10, " px")
        self.color_button(f, "Border color", "border_color")
        self.heading(f, "Screen")
        monitors = [("Main monitor", "")] + [(f"Monitor {i + 1} ({s.size().width()}×{s.size().height()})", s.name())
                                               for i, s in enumerate(QApplication.screens())]
        self.dropdown(f, "Monitor", "monitor", monitors)
        self.slider(f, "Distance from screen edge", "margin", 0, 400, " px")
        self.slider(f, "Previous lines shown", "previous_lines", 0, 4, "")
        self.slider(f, "Hide after", "hide_after", 2, 30, " s of silence")
        self.checkbox(f, "Lock (mouse can't move or resize it)", "locked")
        self.checkbox(f, "Let clicks pass through the subtitle", "click_through")

        f = self.add_tab("Voices")
        self.checkbox(f, "One color per voice", "voices", rebuild_after=True)
        self.slider(f, "Voice separation", "voice_sensitivity", 0, 100, "%")
        self.slider(f, "Maximum voices", "max_voices", 1, 8, " voices")
        for k in range(len(self.cfg["voice_colors"])):
            self.color_button(f, T("Voice {} color").format(k + 1), ("voice_colors", k))
        self.button(f, "Forget voices (new video)", self.subtitle.forget_voices)
        self.note(f, "If different voices get the same color, raise “Voice separation”; if one person "
                     "keeps changing color, lower it.")

        f = self.add_tab("Languages")
        c = QComboBox()
        for n, k in i18n.INTERFACES:
            c.addItem(n, k)
        c.setCurrentIndex(c.findData(self.cfg["interface"]))
        c.currentIndexChanged.connect(lambda k: (self.subtitle.set_interface(i18n.INTERFACES[k][1]), self.rebuild()))
        f.addRow(T("App language"), c)
        self.dropdown(f, "Translate to", "target", languages, rebuild_after=True)
        self.dropdown(f, "Video language", "source", [("Detect automatically", None)] + languages)
        self.note(f, "Speech already in the subtitle language gets no subtitle. If you know the video's language, "
                     "choosing it avoids detection errors.")
        self.checkbox(f, "Keep names of games, movies, people etc. untranslated", "keep_names")
        self.text_box(f, "Names and terms in the video", "terms", "E.g.: Minecraft, Elon Musk, Roblox Studio")
        self.text_box(f, "Translation fixes", ("fixes", self.cfg["target"]), "One per line:  wrong = right")
        self.note(f, "Fixes apply only to the language chosen in “Translate to”.")

        self.translator_tab()

        f = self.add_tab("Audio and more")
        self.dropdown(f, "Priority", "pace", [("Faster", "fast"), ("Balanced", "balanced"),
                                              ("More accurate", "accurate")])
        self.slider(f, "Silence that ends a sentence", "pause", 3, 15, " s", 10)
        self.checkbox(f, "Show a preview while the person speaks", "preview")
        try:
            outputs = [(n.replace(" [Loopback]", ""), n) for n in list_outputs()]
        except Exception:
            outputs = []
        self.dropdown(f, "Listen to", "audio_device", [("Windows default output", None)] + outputs)
        self.dropdown(f, "Recognize speech using*", "speech_device", [("Automatic (graphics card)", "auto"),
                                                               ("Processor (much slower)", "cpu")])
        self.dropdown(f, "Free translator using*", "translation_device", [("Automatic", "auto"), ("Graphics card", "gpu"),
                                                                 ("Processor (spares the graphics card)", "cpu")])
        self.checkbox(f, "Start in the tray", "start_in_tray")
        self.checkbox(f, "Keyboard shortcuts", "hotkeys")
        self.note(f, "Ctrl+Alt+L show or hide · Ctrl+Alt+P pause · Ctrl+Alt+T switch subtitle language "
                     "(Portuguese, English, Spanish) · Ctrl+Alt+↑ or ↓ text size")
        self.checkbox(f, "Save translations as text", "save_text")
        self.button(f, "Open saved translations folder", self.open_folder)
        self.note(f, "* Takes effect the next time the app opens.")

        footer = QWidget()
        h = QHBoxLayout(footer)
        h.setContentsMargins(0, 0, 0, 0)
        b = QPushButton(T("Restore defaults"))
        b.clicked.connect(self.restore_defaults)
        h.addWidget(b)
        h.addStretch()
        for name, action in (("Quit", self.subtitle.quit_app), ("Minimize to tray", self.to_tray)):
            b = QPushButton(T(name))
            b.clicked.connect(lambda _=False, a=action: a())
            h.addWidget(b)
        self.box.addWidget(footer)
        self.tabs.setCurrentIndex(open_tab)

    def rebuild(self):
        """Rebuilds once the current click is done."""
        QTimer.singleShot(0, self.build)

    # ------------------------------------------------------------ styles
    def style_buttons(self, f):
        w, g = QWidget(), QGridLayout()
        w.setLayout(g)
        g.setContentsMargins(0, 0, 0, 0)
        g.setSpacing(6)
        all_styles = {**STYLES, **self.cfg["my_styles"]}
        for i, (name, style) in enumerate(all_styles.items()):
            b = QPushButton(T(name))
            # the button itself shows how the subtitle looks
            background = "#3a3f4a" if style["background"] == "none" else style["background_color"]
            border = style["border_color"] if style["border"] else "#5b6270"
            b.setStyleSheet(f"QPushButton{{background:{background};color:{style["color"]};border:{max(1, style["border"])}px solid {border};"
                            f"border-radius:{min(10, style["corners"])}px;padding:8px;"
                            f"font:{600 if style["bold"] else 400} 14px '{style["font_family"]}'}}"
                            "QPushButton:hover{border-color:#60a5fa}")
            b.clicked.connect(lambda _=False, e=style: (self.subtitle.apply_style(e), self.rebuild()))
            g.addWidget(b, i // 3, i % 3)
        f.addRow(T("Style"), w)
        w, h = QWidget(), QHBoxLayout()
        w.setLayout(h)
        h.setContentsMargins(0, 0, 0, 0)
        b = QPushButton(T("Save current look as a style…"))
        b.clicked.connect(self.save_style)
        h.addWidget(b)
        if self.cfg["my_styles"]:
            b = QPushButton(T("Delete a style…"))
            b.clicked.connect(self.delete_style)
            h.addWidget(b)
        f.addRow("", w)

    def save_style(self):
        name, ok = QInputDialog.getText(self, T("Save style"), T("Style name:"))
        name = name.strip()[:20]
        if ok and name and name not in STYLES:
            style = {k: self.cfg[k] for k in STYLE_KEYS + ["voice_colors"]}
            self.subtitle.set_option("my_styles", {**self.cfg["my_styles"], name: style})
            self.rebuild()

    def delete_style(self):
        name, ok = QInputDialog.getItem(self, T("Delete style"), T("Which style to delete?"), list(self.cfg["my_styles"]), 0, False)
        if ok:
            self.subtitle.set_option("my_styles", {k: v for k, v in self.cfg["my_styles"].items() if k != name})
            self.rebuild()

    # ------------------------------------------------------------ translator
    def translator_tab(self):
        f = self.add_tab("Translator")
        c = QComboBox()
        for k, s in translators.SERVICES.items():
            c.addItem(T(s["name"]), k)
        c.setCurrentIndex(max(0, c.findData(self.cfg["translator"])))
        c.currentIndexChanged.connect(lambda i: (self.subtitle.set_option("translator", c.itemData(i)), self.rebuild()))
        f.addRow(T("Translate with"), c)
        self.status = QLabel(wordWrap=True)
        self.service = c.currentData()
        s = translators.SERVICES[self.service]
        if self.service == "local":
            f.addRow(self.status)
            self.note(f, "Works offline at no cost, and nothing leaves your PC. Online services usually handle "
                         "slang and idioms better.")
            return
        if s.get("editable"):
            e = QLineEdit(self.cfg["urls"].get(self.service) or s["url"])
            e.setPlaceholderText("https://…/v1")
            service = self.service
            e.editingFinished.connect(lambda: self.subtitle.set_option("urls", {**self.cfg["urls"], service: e.text().strip()}))
            f.addRow(T("Address"), e)
        if s.get("key") != "no":
            self.key_field = QLineEdit()
            self.key_field.setEchoMode(QLineEdit.Password)
            f.addRow(T("API key") + (T(" (optional)") if s["key"] == "optional" else ""), self.key_field)
            w, h = QWidget(), QHBoxLayout()
            w.setLayout(h)
            h.setContentsMargins(0, 0, 0, 0)
            for name, action in (("Save key", self.store_key), ("Delete key", self.delete_key)):
                b = QPushButton(T(name))
                b.clicked.connect(lambda _=False, a=action: a())
                h.addWidget(b)
            f.addRow(w)
        if "model" in s:
            self.model = QComboBox()
            self.model.setEditable(True)
            self.model.addItems(s.get("models", []))
            self.model.setCurrentText(self.cfg["models"].get(self.service) or s["model"])
            self.model.lineEdit().setPlaceholderText(T("search and pick a model"))
            self.model.currentTextChanged.connect(
                lambda t, k=self.service: self.subtitle.set_option("models", {**self.cfg["models"], k: t.strip()}))
            f.addRow(T("Model"), self.model)
            self.button(f, "Find available models", self.find_models)
        self.button(f, "Test (free)", self.test)
        f.addRow(self.status)
        self.show_key_status()
        if self.service == "ollama":
            self.note(f, "Ollama runs on your PC: nothing leaves it and there is no usage cost.")
            return
        device = T(" Create the key at {}.").format(s["site"]) if s.get("site") else ""
        self.note(f, T("The text of what is said (never the audio) is sent to this service, which may charge "
                       "for use.") + device +
                  T(" The key is stored encrypted on this PC. If the service fails, the free translator "
                    "takes over."))

    def show_key_status(self):
        if translators.SERVICES[self.service].get("key") == "no":
            self.status.setText(T("No key needed. The program must be running on this PC."))
            return
        has_key = translators.has_key(self.service)
        self.status.setText(T("A key is saved." if has_key else "No key saved."))
        self.key_field.setPlaceholderText(T("paste here to replace" if has_key else "paste your key here"))

    def store_key(self):
        if not self.key_field.text().strip():
            self.status.setText(T("Paste the key first."))
            return
        translators.save_key(self.service, self.key_field.text())
        self.key_field.clear()
        self.subtitle.reset_translator()
        self.show_key_status()

    def delete_key(self):
        translators.save_key(self.service, "")
        self.subtitle.reset_translator()
        self.show_key_status()

    def _in_background(self, task):
        self.status.setText(T("Connecting…"))
        service = self.service

        def run():
            try:
                task(translators.OnlineService(service, self.cfg))
            except Exception as e:
                t = str(e) if isinstance(e, translators.Failure) else T("unexpected response from the service.")
                self.tested.emit(t[:1].upper() + t[1:])
        threading.Thread(target=run, daemon=True).start()

    def test(self):
        self._in_background(lambda o: self.tested.emit(o.test()))

    def find_models(self):
        self._in_background(lambda o: self.models_found.emit(o.list_models()))

    def show_models(self, listing):
        if "model" not in translators.SERVICES[self.service]:
            return
        current = self.model.currentText()
        self.model.blockSignals(True)
        self.model.clear()
        self.model.addItems(listing)
        self.model.setCurrentText(current)
        self.model.blockSignals(False)
        self.status.setText(T("{} models found. Open the list and pick one.").format(len(listing)))

    # ------------------------------------------------------------ actions
    def restore_defaults(self):
        self.subtitle.restore_defaults()
        self.build()

    def open_folder(self):
        p = os.path.join(DATA_DIR, "translations")
        os.makedirs(p, exist_ok=True)
        os.startfile(p)

    def to_tray(self):
        """Hides from the taskbar; the app stays in the icon near the clock."""
        self.hide()
        self.setWindowState(Qt.WindowNoState)
        self.subtitle.redraw()  # removes the sample from the screen
        if not self.cfg["tray_hint_shown"]:
            self.subtitle.set_option("tray_hint_shown", True)
            self.subtitle.tray.showMessage(T("Live Subtitles"),
                                         T("The app is still running here. Right-click for options."))

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == QEvent.WindowStateChange and self.isMinimized():
            QTimer.singleShot(0, self.to_tray)

    def closeEvent(self, e):
        e.ignore()
        self.to_tray()

    # ------------------------------------------------------------ building blocks
    def add_tab(self, name):
        w = QWidget()
        f = QFormLayout(w)
        f.setVerticalSpacing(9)
        r = QScrollArea()
        r.setWidgetResizable(True)
        r.setFrameShape(QFrame.NoFrame)
        r.setWidget(w)
        self.tabs.addTab(r, T(name))
        return f

    def heading(self, f, txt):
        f.addRow(QLabel(f"<b>{T(txt)}</b>"))

    def position_grid(self, f):
        w, g = QWidget(), QGridLayout()
        w.setLayout(g)
        w.setFixedWidth(210)
        g.setContentsMargins(0, 0, 0, 0)
        g.setSpacing(4)
        self.position_buttons = {}
        for i, line in enumerate(POSITIONS):
            for k, position in enumerate(line):
                b = QPushButton(("↖↑↗", "←•→", "↙↓↘")[i][k])
                b.setCheckable(True)
                b.setChecked(self.cfg["position"] == position)
                b.setToolTip(" / ".join(T(x) for x in position.split("-")))
                b.setStyleSheet("QPushButton:checked{background:#2563eb;color:white}")
                b.clicked.connect(lambda _=False, x=position: self.set_position(x))
                self.position_buttons[position] = b
                g.addWidget(b, i, k)
        f.addRow(T("Position on screen"), w)

    def set_position(self, position):
        self.subtitle.set_option("position", position)
        for l, b in self.position_buttons.items():
            b.setChecked(l == position)

    def dropdown(self, f, label, key, op, rebuild_after=False):
        c = QComboBox()
        for name, v in op:
            c.addItem(T(name), v)
        c.setCurrentIndex(next((k for k, (_, v) in enumerate(op) if v == self.cfg[key]), 0))
        c.currentIndexChanged.connect(lambda k: (self.subtitle.set_option(key, op[k][1]), self.rebuild() if rebuild_after else None))
        c.wheelEvent = lambda e: e.ignore()
        f.addRow(T(label), c)

    def checkbox(self, f, label, key, rebuild_after=False):
        c = QCheckBox(T(label))
        c.setChecked(bool(self.cfg[key]))
        c.toggled.connect(lambda v: (self.subtitle.set_option(key, v), self.rebuild() if rebuild_after else None))
        f.addRow(c)

    def slider(self, f, label, key, a, b, suffix, div=1):
        w, h = QWidget(), QHBoxLayout()
        w.setLayout(h)
        h.setContentsMargins(0, 0, 0, 0)
        s, t = QSlider(Qt.Horizontal), QLabel()
        t.setFixedWidth(95)

        def display(v):
            t.setText(f"{v / div:g}".replace(".", "," if i18n.current != "en" else ".") + T(suffix))

        s.setRange(a, b)
        s.setValue(round(self.cfg[key] * div))
        s.wheelEvent = lambda e: e.ignore()  # scrolling the page doesn't change values by accident
        display(s.value())
        s.valueChanged.connect(lambda v: (display(v), self.subtitle.set_option(key, v / div if div > 1 else v)))
        h.addWidget(s)
        h.addWidget(t)
        f.addRow(T(label), w)

    def color_button(self, f, label, key):
        """key: plain option or (list, index)"""
        b = QPushButton()
        get = lambda: self.cfg[key[0]][key[1]] if isinstance(key, tuple) else self.cfg[key]
        paint = lambda: b.setStyleSheet(f"background:{get()};border:1px solid #888;min-height:16px")
        paint()

        def pick():
            c = QColorDialog.getColor(QColor(get()), self, T(label))
            if c.isValid():
                if isinstance(key, tuple):
                    cs = list(self.cfg[key[0]])
                    cs[key[1]] = c.name()
                    self.subtitle.set_option(key[0], cs)
                else:
                    self.subtitle.set_option(key, c.name())
                paint()
        b.clicked.connect(lambda _=False: pick())
        f.addRow(T(label), b)

    def text_box(self, f, label, key, hint):
        """key: plain option or (dictionary, item)"""
        nested = isinstance(key, tuple)
        t = QPlainTextEdit(self.cfg[key[0]].get(key[1], "") if nested else self.cfg[key])
        t.setPlaceholderText(T(hint))
        t.setFixedHeight(80)

        def changed():
            if nested:
                self.subtitle.set_option(key[0], {**self.cfg[key[0]], key[1]: t.toPlainText()})
            else:
                self.subtitle.set_option(key, t.toPlainText())
        t.textChanged.connect(changed)
        f.addRow(T(label), t)

    def button(self, f, label, action):
        b = QPushButton(T(label))
        b.clicked.connect(lambda _=False: action())
        f.addRow(b)

    def note(self, f, txt):
        f.addRow(QLabel(T(txt), wordWrap=True))
