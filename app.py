"""Legendas ao Vivo: legenda traduzida por cima da tela."""
import ctypes, ctypes.wintypes, json, os, sys, time
from caminhos import BASE
if sys.stdout is None or os.path.basename(sys.executable).lower().startswith("pythonw"):  # sem console
    os.makedirs(BASE, exist_ok=True)
    sys.stdout = sys.stderr = open(os.path.join(BASE, "log.txt"), "w", encoding="utf-8", buffering=1)
import idioma
import motor
from idioma import T
import preparar
import tradutores
from motor import IDIOMAS, Motor
from configuracoes import ESTILOS, Configuracoes
from PySide6.QtCore import QAbstractNativeEventFilter, QLockFile, QObject, QPoint, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (QAction, QActionGroup, QColor, QCursor, QFont, QIcon, QPainter, QPen, QPixmap,
                           QTextBlockFormat, QTextCharFormat, QTextCursor, QTextDocument)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QDialog, QMenu, QSystemTrayIcon, QWidget

VERSAO = "1.1"
ARQ = os.path.join(BASE, "config.json")
PADRAO = {**motor.PADRAO,
          # lugar e tamanho
          "lugar": "baixo-centro", "pos": None, "tela": "", "margem": 60, "largura": 60, "fonte": 26, "frases": 1,
          "folga": 12, "travar": False, "atravessar": False,
          # letra
          "familia": "Segoe UI", "negrito": True, "italico": False, "alinhar": "centro", "maiusculas": False,
          "entrelinha": 110, "cor": "#ffffff", "contorno": 0, "cor_contorno": "#000000", "sombra": True,
          # fundo
          "fundo": "caixa", "cor_fundo": "#0a0c12", "opacidade": 80, "cantos": 12, "borda": 0, "cor_borda": "#2563eb",
          # geral
          "interface": None, "some": 8, "salvar": False, "atalhos": True, "na_bandeja": False, "avisado": False, "meus_estilos": {},
          "cores_vozes": ["#ffffff", "#ffd84d", "#5ad1ff", "#7dff8a", "#ff8fc7", "#ffa95c", "#c3a6ff", "#ff7b7b"]}
VK = {1: (0x4C, "ocultar"), 2: (0x50, "pausar"), 3: (0x26, "maior"), 4: (0x28, "menor"),
      5: (0x54, "idioma")}  # L, P, seta cima, seta baixo, T
EXEMPLO = [("Esta é uma legenda de exemplo.", 0), ("E esta é a fala de outra pessoa.", 1)]


def ler_config():
    cfg, lido = json.loads(json.dumps(PADRAO)), {}
    try:
        with open(ARQ, encoding="utf-8") as f:
            lido = {k: v for k, v in json.load(f).items() if k in PADRAO}
    except (OSError, ValueError, AttributeError):
        pass
    cfg.update(lido)
    if not isinstance(cfg["trocas"], dict):  # versão 1.0 guardava só as do português
        cfg["trocas"] = {"pt": str(cfg["trocas"])}
    cfg["interface"] = idioma.definir(cfg["interface"])
    if "destino" not in lido:
        cfg["destino"] = cfg["interface"]  # primeira vez: legenda no idioma do Windows
    cfg["pausado"] = False
    return cfg


class Ponte(QObject):
    evento = Signal(dict)


class Atalhos(QAbstractNativeEventFilter):
    """Ctrl+Alt+tecla em qualquer programa."""

    def __init__(self, acao):
        super().__init__()
        self.acao, self.u = acao, ctypes.windll.user32
        QApplication.instance().installNativeEventFilter(self)

    def ligar(self, sim):
        for i, (vk, _) in VK.items():
            self.u.UnregisterHotKey(None, i)
            if sim:
                self.u.RegisterHotKey(None, i, 0x1 | 0x2, vk)

    def nativeEventFilter(self, tipo, msg):
        if tipo == b"windows_dispatcher_MSG":
            m = ctypes.wintypes.MSG.from_address(int(msg))
            if m.message == 0x0312 and m.wParam in VK:
                self.acao(VK[m.wParam][1])
        return False, 0


def icone():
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


class Legenda(QWidget):
    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.cfg = ler_config()
        self.historia, self.atual, self.voz = [], "", None  # historia: [id, texto, voz]
        self.arrasto = self.puxando = self.arq_txt = self.janela = self.texto = None
        self.moveu = False
        self.menu = self._menu()
        self.bandeja = QSystemTrayIcon(icone(), self)
        self.bandeja.setToolTip(f"{T('Legendas ao Vivo')} {VERSAO}")
        self.bandeja.setContextMenu(self.menu)
        self.bandeja.activated.connect(lambda r: self.alternar_janela() if r == QSystemTrayIcon.Trigger else None)
        self.bandeja.show()
        self.some = QTimer(self, singleShot=True)
        self.some.timeout.connect(self.limpar)
        self.setWindowFlag(Qt.WindowTransparentForInput, self.cfg["atravessar"])
        self.atalhos = Atalhos(self.atalho)
        self.atalhos.ligar(self.cfg["atalhos"])
        for sinal in (QApplication.instance().screenAdded, QApplication.instance().screenRemoved):
            sinal.connect(lambda *_: QTimer.singleShot(500, self.desenhar))
        self.mostrar(T("Iniciando…"))
        self.show()
        self.ponte = Ponte()
        self.ponte.evento.connect(self.receber)
        self.motor = Motor(self.ponte.evento.emit, self.cfg, sys.argv[1] if len(sys.argv) > 1 else None)
        self.motor.iniciar()

    # ------------------------------------------------------------ menu e ações
    def _menu(self):
        m = QMenu()
        a = m.addAction(T("Abrir o app"), self.abrir_config)
        m.setDefaultAction(a)
        a = QAction(T("Mostrar legendas"), m, checkable=True)
        m.aboutToShow.connect(lambda a=a: a.setChecked(self.isVisible()))
        a.triggered.connect(lambda v: self.setVisible(v))
        m.addAction(a)
        self.a_pausa = QAction(T("Pausar legendas"), m, checkable=True, checked=self.cfg["pausado"])
        self.a_pausa.toggled.connect(lambda v: self.mudar("pausado", v))
        m.addAction(self.a_pausa)
        m.addSeparator()
        sub = m.addMenu(T("Estilo"))
        sub.aboutToShow.connect(lambda: self._menu_estilos(sub))
        for titulo, chave, op in (
            ("Lugar na tela", "lugar", [("Em cima", "cima-centro"), ("No meio", "meio-centro"), ("Embaixo", "baixo-centro")]),
            ("Tamanho da letra", "fonte", [("Pequena", 20), ("Média", 26), ("Grande", 36), ("Enorme", 50)]),
            ("Idioma do vídeo", "origem", [("Detectar automaticamente", None)] + [(n, k) for k, (n, _) in IDIOMAS.items()]),
            ("Traduzir para", "destino", [(n, k) for k, (n, _) in IDIOMAS.items()]),
            ("Traduzir com", "tradutor", [(x["nome"], k) for k, x in tradutores.SERVICOS.items()]),
        ):
            sub2, g = m.addMenu(T(titulo)), QActionGroup(m)
            g.setExclusionPolicy(QActionGroup.ExclusionPolicy.ExclusiveOptional)
            for nome, v in op:
                a = QAction(T(nome), g, checkable=True)
                a.triggered.connect(lambda _=False, c=chave, v=v: self.mudar_pelo_menu(c, v))
                sub2.addAction(a)
                sub2.aboutToShow.connect(lambda a=a, c=chave, v=v: a.setChecked(self.cfg[c] == v))
        m.addAction(T("Esquecer as vozes (vídeo novo)"), self.zerar_vozes)
        m.addSeparator()
        m.addAction(T("Sair"), self.sair)
        return m

    def _menu_estilos(self, sub):
        sub.clear()
        for nome, est in {**ESTILOS, **self.cfg["meus_estilos"]}.items():
            sub.addAction(T(nome), lambda e=est: self.aplicar_estilo(e))

    def aplicar_estilo(self, est):
        cores = list(self.cfg["cores_vozes"])
        cores[0] = est.get("cor", cores[0])  # a primeira voz acompanha a cor do estilo
        self.mudar_varios({**{k: v for k, v in est.items() if k in PADRAO}, "cores_vozes": est.get("cores_vozes", cores)})

    def trocar_interface(self, codigo):
        novos = {"interface": codigo}
        if self.cfg["destino"] == self.cfg["interface"]:
            novos["destino"] = codigo  # a legenda acompanha o idioma do app
        idioma.definir(codigo)
        self.mudar_varios(novos)
        velho, self.menu = self.menu, self._menu()
        self.bandeja.setContextMenu(self.menu)
        self.bandeja.setToolTip(f"{T('Legendas ao Vivo')} {VERSAO}")
        velho.deleteLater()

    def trocar_destino(self):
        ordem = ["pt", "en", "es"]
        d = self.cfg["destino"]
        novo = ordem[(ordem.index(d) + 1) % 3] if d in ordem else self.cfg["interface"]
        self.mudar("destino", novo)
        self.mostrar(T("Traduzindo para: {}").format(T(IDIOMAS[novo][0])))

    def alternar(self):
        self.setVisible(not self.isVisible())

    def atalho(self, qual):
        if qual == "ocultar":
            self.alternar()
        elif qual == "pausar":
            self.a_pausa.toggle()
        elif qual == "idioma":
            self.trocar_destino()
        else:
            self.mudar("fonte", min(90, max(12, self.cfg["fonte"] + (2 if qual == "maior" else -2))))

    def mudar_pelo_menu(self, chave, v):
        self.mudar(chave, v)
        if self.janela and self.janela.isVisible():
            self.janela.montar()

    def alternar_janela(self):
        if self.janela and self.janela.isVisible():
            self.janela.para_bandeja()
        else:
            self.abrir_config()

    def abrir_config(self):
        if not self.janela:
            self.janela = Configuracoes(self)
        self.janela.montar()
        self.janela.showNormal()
        self.janela.raise_()
        self.janela.activateWindow()
        self.desenhar()

    def mudar(self, chave, v):
        self.mudar_varios({chave: v})

    def mudar_varios(self, novos):
        self.cfg.update(novos)  # o motor lê o mesmo dicionário
        self.gravar()
        if {"tradutor", "modelos", "urls"} & novos.keys():
            self.religar_tradutor()
        if "atravessar" in novos:
            self.aplicar_atravessar()
        if "atalhos" in novos:
            self.atalhos.ligar(novos["atalhos"])
        if "pausado" in novos:
            self.mostrar(T("Legendas pausadas" if novos["pausado"] else "Ouvindo…"))
        self.desenhar()

    def religar_tradutor(self):
        if getattr(self.motor, "revisor", None):
            self.motor.revisor.zerar()

    def zerar_vozes(self):
        if getattr(self.motor, "vozes", None):
            self.motor.vozes.zerar()

    def restaurar(self):
        novos = json.loads(json.dumps(PADRAO))
        for k in ("modelos", "urls", "meus_estilos"):  # não perde o que a pessoa criou
            novos[k] = self.cfg[k]
        novos["interface"] = novos["destino"] = self.cfg["interface"]
        self.a_pausa.setChecked(False)
        self.mudar_varios(novos)
        self.limpar()

    def aplicar_atravessar(self):
        if bool(self.windowFlags() & Qt.WindowTransparentForInput) != self.cfg["atravessar"]:
            vis = self.isVisible()
            self.setWindowFlag(Qt.WindowTransparentForInput, self.cfg["atravessar"])
            self.setVisible(vis)

    def gravar(self):
        os.makedirs(os.path.dirname(ARQ), exist_ok=True)
        with open(ARQ + ".novo", "w", encoding="utf-8") as f:
            json.dump(self.cfg, f, ensure_ascii=False, indent=1)
        os.replace(ARQ + ".novo", ARQ)

    # ------------------------------------------------------------ o que chega do motor
    def receber(self, e):
        tipo = e["tipo"]
        if tipo in ("status", "erro"):
            self.mostrar(("⚠ " if tipo == "erro" else "") + e["texto"])
        elif tipo == "aviso":  # não apaga a legenda
            self.bandeja.showMessage("Legendas ao Vivo", e["texto"], QSystemTrayIcon.Warning, 6000)
        elif tipo == "revisao":  # tradução online no lugar da local
            for h in self.historia:
                if h[0] == e["id"]:
                    h[1] = e["texto"]
                    self.desenhar()
                    self.contar()
            if self.cfg["salvar"]:
                self.salvar(e)
        elif tipo == "parcial":
            self.atual, self.voz = e["texto"], e["voz"]
            self.desenhar()
            self.contar()
        elif tipo == "final":
            self.historia = (self.historia + [[e["id"], e["texto"], e["voz"]]])[-6:]
            self.atual = ""
            self.desenhar()
            self.contar()
            if self.cfg["salvar"] and not e["provisorio"]:
                self.salvar(e)

    def salvar(self, e):
        if not self.arq_txt:
            pasta = os.path.join(BASE, "traducoes")
            os.makedirs(pasta, exist_ok=True)
            self.arq_txt = os.path.join(pasta, time.strftime("%Y-%m-%d_%Hh%M.txt"))
        voz = "" if e["voz"] is None else T("Voz {}: ").format(e["voz"] + 1)
        with open(self.arq_txt, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%H:%M:%S')}] {voz}{e['texto']}\n")

    def contar(self):
        self.some.start(int(self.cfg["some"] * 1000))

    def mostrar(self, txt):
        self.historia, self.atual, self.voz = [], txt, None
        self.desenhar()
        self.contar()

    def limpar(self):
        self.historia, self.atual = [], ""
        self.desenhar()

    # ------------------------------------------------------------ aparência
    def cor_voz(self, v):
        cs = self.cfg["cores_vozes"]
        return self.cfg["cor"] if v is None or not self.cfg["vozes"] else cs[v % len(cs)]

    def linhas(self):
        n = int(self.cfg["frases"])
        if not self.atual:
            n = max(n, 1)
        antigas = self.historia[-n:] if n else []
        ls = [(t[-220:], v) for _, t, v in antigas] + ([(self.atual, self.voz)] if self.atual else [])
        if not ls and self.janela and self.janela.isVisible():
            ls = [(T(t), v) for t, v in EXEMPLO]
        return [(t.upper() if self.cfg["maiusculas"] else t, v) for t, v in ls if t]

    def _documento(self, ls, larg, cor=None, contorno=0):
        """Texto pronto para pintar. cor: força uma cor só (sombra e contorno)."""
        c = self.cfg
        d = QTextDocument()
        d.setDocumentMargin(0)
        fonte = QFont(c["familia"])
        fonte.setPixelSize(int(c["fonte"]))
        fonte.setWeight(QFont.DemiBold if c["negrito"] else QFont.Normal)
        fonte.setItalic(c["italico"])
        d.setDefaultFont(fonte)
        b = QTextBlockFormat()
        b.setAlignment({"esquerda": Qt.AlignLeft, "direita": Qt.AlignRight}.get(c["alinhar"], Qt.AlignHCenter))
        b.setLineHeight(float(c["entrelinha"]), QTextBlockFormat.LineHeightTypes.ProportionalHeight.value)
        cur = QTextCursor(d)
        for i, (t, v) in enumerate(ls):
            f = QTextCharFormat()
            f.setForeground(QColor(cor or self.cor_voz(v)))
            if contorno:
                f.setTextOutline(QPen(QColor(cor), contorno * 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            if i:
                cur.insertBlock()
            cur.setBlockFormat(b)
            cur.insertText(t, f)
        d.setTextWidth(larg)
        return d

    def desenhar(self):
        c, ls = self.cfg, self.linhas()
        fg = int(c["folga"])
        self.setFixedWidth(max(200, int(self.area().width() * c["largura"] / 100)))
        larg = self.width() - fg * 4
        if ls:
            self.texto = self._documento(ls, larg)
            while len(ls) > 1 and self.texto.size().height() + fg * 2 > self.area().height():
                ls = ls[1:]  # não cabe na tela: sai a frase mais antiga
                self.texto = self._documento(ls, larg)
            justa = min(larg, int(self.texto.idealWidth()) + 1) + fg * 4
            self.camadas = []  # pintadas antes do texto: (documento, dx, dy)
            if c["sombra"]:
                s = max(1, c["fonte"] / 16)
                doc = self._documento(ls, larg, "#000000", 1)
                self.camadas.append((doc, s, s))
            if c["contorno"]:
                self.camadas.append((self._documento(ls, larg, c["cor_contorno"], c["contorno"]), 0, 0))
            alt = int(self.texto.size().height()) + fg * 2
            x = {"esquerda": 0, "direita": self.width() - justa}.get(c["alinhar"], (self.width() - justa) // 2)
            self.caixa = QRectF(x, 0, justa, alt) if c["fundo"] == "justo" else QRectF(0, 0, self.width(), alt)
        else:
            self.texto, alt = None, 20
        self.setFixedHeight(max(20, alt))
        if self.arrasto is None:
            self.posicionar()
        self.update()

    def paintEvent(self, _):
        if not self.texto:
            return
        c, p = self.cfg, QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        # fundo quase invisível: mantém o mouse funcionando na legenda inteira
        p.fillRect(self.rect(), QColor(0, 0, 0, 1))
        if c["fundo"] != "nenhum":
            cor = QColor(c["cor_fundo"])
            cor.setAlpha(int(255 * c["opacidade"] / 100))
            p.setBrush(cor)
            b = c["borda"]
            p.setPen(QPen(QColor(c["cor_borda"]), b) if b else Qt.NoPen)
            p.drawRoundedRect(self.caixa.adjusted(b / 2, b / 2, -b / 2, -b / 2), c["cantos"], c["cantos"])
        fg = int(c["folga"])
        for doc, dx, dy in self.camadas + [(self.texto, 0, 0)]:
            p.save()
            p.translate(fg * 2 + dx, fg + dy)
            doc.drawContents(p)
            p.restore()

    # ------------------------------------------------------------ lugar na tela
    def _pos_livre(self):
        """Monitor onde a legenda foi largada, se ainda existir."""
        if self.cfg["lugar"] == "livre" and self.cfg["pos"]:
            return QApplication.screenAt(QPoint(*self.cfg["pos"]) - QPoint(0, 5))

    def area(self):
        """Monitor escolhido, sem a barra de tarefas."""
        t = self._pos_livre() or next((s for s in QApplication.screens() if s.name() == self.cfg["tela"]), None)
        return (t or QApplication.primaryScreen()).availableGeometry()

    def posicionar(self):
        a, w, h, mg = self.area(), self.width(), self.height(), int(self.cfg["margem"])
        if self._pos_livre():
            x, y = self.cfg["pos"][0] - w // 2, self.cfg["pos"][1] - h  # cresce para cima
        else:
            lugar = self.cfg["lugar"] if "-" in self.cfg["lugar"] else "baixo-centro"
            vert, hor = lugar.split("-")
            x = {"esquerda": a.left() + mg, "direita": a.right() - mg - w}.get(hor, a.center().x() - w // 2)
            y = {"cima": a.top() + mg, "meio": a.center().y() - h // 2}.get(vert, a.bottom() - mg - h)
        # nunca sai da tela
        self.move(max(a.left(), min(x, a.right() - w + 1)), max(a.top(), min(y, a.bottom() - h + 1)))

    # ------------------------------------------------------------ mouse
    def _na_borda(self, x):
        return x < 12 or x > self.width() - 12

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and not self.cfg["travar"]:
            self.moveu = False
            if self._na_borda(e.position().x()):
                self.puxando = True
            else:
                self.arrasto = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if self.puxando:
            meio = self.frameGeometry().center().x()
            larg = 2 * abs(QCursor.pos().x() - meio) / self.area().width() * 100
            self.cfg["largura"] = int(max(20, min(100, larg)))
            self.desenhar()
        elif self.arrasto is not None:
            self.moveu = True
            self.move(e.globalPosition().toPoint() - self.arrasto)
        else:
            trava = self.cfg["travar"]
            self.setCursor(Qt.ArrowCursor if trava else Qt.SizeHorCursor if self._na_borda(e.position().x())
                           else Qt.SizeAllCursor)

    def mouseReleaseEvent(self, _):
        if self.arrasto is not None and self.moveu:
            b = self.pos() + QPoint(self.width() // 2, self.height())
            self.cfg.update(lugar="livre", pos=[b.x(), b.y()])
        if self.puxando or self.moveu:
            self.gravar()
            if self.janela and self.janela.isVisible():
                self.janela.montar()
        self.arrasto = self.puxando = None
        self.moveu = False

    def wheelEvent(self, e):
        if self.cfg["travar"]:
            return
        d = 1 if e.angleDelta().y() + e.angleDelta().x() > 0 else -1
        if e.modifiers() & Qt.ShiftModifier:
            self.mudar("largura", max(20, min(100, self.cfg["largura"] + 2 * d)))
        else:
            self.mudar("fonte", max(12, min(90, self.cfg["fonte"] + d)))

    def mouseDoubleClickEvent(self, _):
        self.abrir_config()

    def contextMenuEvent(self, e):
        self.menu.popup(e.globalPos())

    def sair(self):
        self.bandeja.hide()
        self.motor.parar.set()
        os._exit(0)


def principal():
    q = QApplication(sys.argv)
    q.setQuitOnLastWindowClosed(False)
    q.setWindowIcon(icone())
    os.makedirs(BASE, exist_ok=True)
    cfg = ler_config()  # define o idioma das mensagens
    trava = QLockFile(os.path.join(BASE, "app.lock"))
    trava.setStaleLockTime(0)
    if not trava.tryLock(100):  # já está aberto: só traz a janela para a frente
        s = QLocalSocket()
        s.connectToServer("LegendasAoVivo")
        s.waitForConnected(1000)
        return 0
    falta = preparar.faltando()
    if falta and preparar.Preparar(falta).exec() != QDialog.Accepted:
        return 1
    j = Legenda()
    servidor = QLocalServer()
    QLocalServer.removeServer("LegendasAoVivo")
    servidor.newConnection.connect(lambda: (servidor.nextPendingConnection().close(), j.abrir_config()))
    servidor.listen("LegendasAoVivo")
    if not cfg["na_bandeja"]:
        j.abrir_config()
    return q.exec()


if __name__ == "__main__":
    sys.exit(principal())
