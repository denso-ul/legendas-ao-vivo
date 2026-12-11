"""Janela de configurações: tudo vale na hora, exceto onde indicado."""
import os, threading

import tradutores
from motor import BASE, IDIOMAS, listar_saidas
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QComboBox, QFontComboBox, QFormLayout, QFrame,
                               QGridLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QPlainTextEdit, QPushButton,
                               QScrollArea, QSlider, QTabWidget, QVBoxLayout, QWidget)

# o que um estilo guarda
CHAVES_ESTILO = ["familia", "negrito", "italico", "maiusculas", "alinhar", "entrelinha", "cor", "contorno",
                 "cor_contorno", "sombra", "fundo", "cor_fundo", "opacidade", "cantos", "borda", "cor_borda", "folga"]
_base = dict(familia="Segoe UI", negrito=True, italico=False, maiusculas=False, alinhar="centro", entrelinha=110,
             cor="#ffffff", contorno=0, cor_contorno="#000000", sombra=True, fundo="caixa", cor_fundo="#0a0c12",
             opacidade=80, cantos=12, borda=0, cor_borda="#2563eb", folga=12)
ESTILOS = {
    "Clássico": _base,
    "Cinema": {**_base, "familia": "Arial", "cor": "#ffe066", "contorno": 2, "fundo": "nenhum"},
    "YouTube": {**_base, "familia": "Arial", "negrito": False, "sombra": False, "fundo": "justo",
                "cor_fundo": "#000000", "opacidade": 75, "cantos": 3, "folga": 5},
    "Discreto": {**_base, "negrito": False, "cor": "#e6e6e6", "fundo": "justo", "opacidade": 40, "cantos": 16},
    "Claro": {**_base, "cor": "#111111", "sombra": False, "cor_fundo": "#ffffff", "opacidade": 92,
              "cores_vozes": ["#111111", "#a16207", "#0369a1", "#15803d", "#be185d", "#c2410c", "#6d28d9", "#b91c1c"]},
    "Neon": {**_base, "cor": "#7df9ff", "cor_fundo": "#0b0220", "opacidade": 85, "borda": 2, "cor_borda": "#ff2bd6"},
}
_cores = ["#ffffff", "#ffd84d", "#5ad1ff", "#7dff8a", "#ff8fc7", "#ffa95c", "#c3a6ff", "#ff7b7b"]
for _e in ESTILOS.values():
    _e.setdefault("cores_vozes", [_e["cor"]] + _cores[1:])
ESTILOS["Cinema"]["cores_vozes"][1] = "#ffffff"
LUGARES = [["cima-esquerda", "cima-centro", "cima-direita"],
           ["meio-esquerda", "meio-centro", "meio-direita"],
           ["baixo-esquerda", "baixo-centro", "baixo-direita"]]


class Configuracoes(QWidget):
    testado = Signal(str)
    achados = Signal(list)

    def __init__(self, leg):
        super().__init__(None, Qt.Window | Qt.WindowStaysOnTopHint)
        self.leg, self.cfg = leg, leg.cfg
        self.setWindowTitle("Legendas ao Vivo: configurações")
        self.resize(660, 600)
        self.cx = QVBoxLayout(self)
        self.abas = None
        self.testado.connect(lambda t: self.estado.setText(t))
        self.achados.connect(self.mostrar_modelos)

    def montar(self):
        aberta = self.abas.currentIndex() if self.abas else 0
        while self.cx.count():
            w = self.cx.takeAt(0).widget()
            if w:
                w.hide()
                w.deleteLater()
        self.abas = QTabWidget()
        self.cx.addWidget(self.abas)
        linguas = [(n, k) for k, (n, _) in IDIOMAS.items()]

        # ---- o essencial, numa tela só
        f = self.aba("Legenda")
        self.nota(f, "Mexa à vontade: a legenda de exemplo na tela muda na hora.")
        self.estilos(f)
        self.grade_lugar(f)
        self.regua(f, "Tamanho da letra", "fonte", 12, 90, " px")
        self.regua(f, "Largura da legenda", "largura", 20, 100, "% da tela")
        self.lista(f, "Fundo", "fundo", [("Caixa inteira", "caixa"), ("Só atrás do texto", "justo"), ("Sem fundo", "nenhum")])
        self.cor(f, "Cor do fundo", "cor_fundo")
        self.regua(f, "Opacidade do fundo", "opacidade", 0, 100, "%")
        # com cor por voz, a primeira voz é a cor principal
        self.cor(f, "Cor da letra", ("cores_vozes", 0) if self.cfg["vozes"] else "cor")
        self.nota(f, "Direto na legenda: arraste para mover, puxe as laterais para alargar, gire a roda do mouse para "
                     "mudar a letra e dê dois cliques para abrir esta janela.")

        # ---- detalhes
        f = self.aba("Mais ajustes")
        self.titulo(f, "Letra")
        fam = QFontComboBox()
        fam.setCurrentFont(QFont(self.cfg["familia"]))
        fam.currentFontChanged.connect(lambda x: self.leg.mudar("familia", x.family()))
        f.addRow("Tipo de letra", fam)
        self.marca(f, "Negrito", "negrito")
        self.marca(f, "Itálico", "italico")
        self.marca(f, "TUDO EM MAIÚSCULAS", "maiusculas")
        self.lista(f, "Alinhar", "alinhar", [("À esquerda", "esquerda"), ("Ao centro", "centro"), ("À direita", "direita")])
        self.regua(f, "Espaço entre linhas", "entrelinha", 80, 200, "%")
        self.marca(f, "Sombra", "sombra")
        self.regua(f, "Contorno", "contorno", 0, 8, " px")
        self.cor(f, "Cor do contorno", "cor_contorno")
        self.titulo(f, "Fundo")
        self.regua(f, "Cantos arredondados", "cantos", 0, 40, " px")
        self.regua(f, "Espaço em volta do texto", "folga", 2, 40, " px")
        self.regua(f, "Borda", "borda", 0, 10, " px")
        self.cor(f, "Cor da borda", "cor_borda")
        self.titulo(f, "Tela")
        telas = [("Monitor principal", "")] + [(f"Monitor {i + 1} ({s.size().width()}×{s.size().height()})", s.name())
                                               for i, s in enumerate(QApplication.screens())]
        self.lista(f, "Monitor", "tela", telas)
        self.regua(f, "Distância da borda da tela", "margem", 0, 400, " px")
        self.regua(f, "Frases anteriores na tela", "frases", 0, 4, "")
        self.regua(f, "Sumir após", "some", 2, 30, " s sem fala")
        self.marca(f, "Travar (o mouse não move nem muda o tamanho)", "travar")
        self.marca(f, "Deixar o clique atravessar a legenda", "atravessar")

        f = self.aba("Vozes")
        self.marca(f, "Uma cor para cada voz", "vozes", refaz=True)
        self.regua(f, "Separar vozes", "sensib", 0, 100, "%")
        self.regua(f, "Máximo de vozes", "max_vozes", 1, 8, " vozes")
        for k in range(len(self.cfg["cores_vozes"])):
            self.cor(f, f"Cor da voz {k + 1}", ("cores_vozes", k))
        self.botao(f, "Esquecer as vozes (vídeo novo)", self.leg.zerar_vozes)
        self.nota(f, "Se vozes diferentes saem com a mesma cor, aumente “Separar vozes”; "
                     "se a mesma pessoa muda de cor, diminua.")

        f = self.aba("Idiomas")
        self.lista(f, "Idioma do vídeo", "origem", [("Detectar automaticamente", None)] + linguas)
        self.lista(f, "Traduzir para", "destino", linguas)
        self.nota(f, "Se você já sabe o idioma do vídeo, escolha-o: evita erros de detecção.")
        self.texto(f, "Nomes e termos do vídeo", "termos", "Ex.: Minecraft, Elon Musk, Roblox Studio")
        self.texto(f, "Correções da tradução", "trocas", "Uma por linha:  errado = certo")

        self.aba_tradutor()

        f = self.aba("Áudio e mais")
        self.lista(f, "Prioridade", "ritmo", [("Mais rápido", "rapido"), ("Equilibrado", "equilibrado"),
                                              ("Mais preciso", "preciso")])
        self.regua(f, "Silêncio que fecha a frase", "pausa", 3, 15, " s", 10)
        self.marca(f, "Mostrar a prévia enquanto a pessoa fala", "previa")
        try:
            saidas = [(n.replace(" [Loopback]", ""), n) for n in listar_saidas()]
        except Exception:
            saidas = []
        self.lista(f, "Ouvir o som de", "dispositivo", [("Saída padrão do Windows", None)] + saidas)
        self.lista(f, "Reconhecer fala usando*", "disp_fala", [("Automático (placa de vídeo)", "auto"),
                                                               ("Processador (bem mais lento)", "cpu")])
        self.lista(f, "Tradutor gratuito usando*", "disp_trad", [("Automático", "auto"), ("Placa de vídeo", "gpu"),
                                                                 ("Processador (poupa a placa)", "cpu")])
        self.marca(f, "Atalhos de teclado", "atalhos")
        self.nota(f, "Ctrl+Alt+L mostra ou oculta · Ctrl+Alt+P pausa · Ctrl+Alt+↑ ou ↓ muda o tamanho da letra")
        self.marca(f, "Salvar as traduções em texto", "salvar")
        self.botao(f, "Abrir pasta das traduções salvas", self.abrir_pasta)
        self.nota(f, "* Vale a partir da próxima vez que o app abrir.")

        rodape = QWidget()
        h = QHBoxLayout(rodape)
        h.setContentsMargins(0, 0, 0, 0)
        b = QPushButton("Restaurar padrões")
        b.clicked.connect(self.restaurar)
        h.addWidget(b)
        h.addStretch()
        b = QPushButton("Fechar")
        b.clicked.connect(self.close)
        h.addWidget(b)
        self.cx.addWidget(rodape)
        self.abas.setCurrentIndex(aberta)

    def refazer(self):
        """Remonta depois que o clique atual terminar."""
        QTimer.singleShot(0, self.montar)

    # ------------------------------------------------------------ estilos
    def estilos(self, f):
        w, g = QWidget(), QGridLayout()
        w.setLayout(g)
        g.setContentsMargins(0, 0, 0, 0)
        g.setSpacing(6)
        todos = {**ESTILOS, **self.cfg["meus_estilos"]}
        for i, (nome, est) in enumerate(todos.items()):
            b = QPushButton(nome)
            # o botão já mostra como a legenda fica
            fundo = "#3a3f4a" if est["fundo"] == "nenhum" else est["cor_fundo"]
            borda = est["cor_borda"] if est["borda"] else "#5b6270"
            b.setStyleSheet(f"QPushButton{{background:{fundo};color:{est['cor']};border:{max(1, est['borda'])}px solid {borda};"
                            f"border-radius:{min(10, est['cantos'])}px;padding:8px;"
                            f"font:{600 if est['negrito'] else 400} 14px '{est['familia']}'}}"
                            "QPushButton:hover{border-color:#60a5fa}")
            b.clicked.connect(lambda _=False, e=est: (self.leg.aplicar_estilo(e), self.refazer()))
            g.addWidget(b, i // 3, i % 3)
        f.addRow("Estilo", w)
        w, h = QWidget(), QHBoxLayout()
        w.setLayout(h)
        h.setContentsMargins(0, 0, 0, 0)
        b = QPushButton("Guardar o visual atual como estilo…")
        b.clicked.connect(self.guardar_estilo)
        h.addWidget(b)
        if self.cfg["meus_estilos"]:
            b = QPushButton("Apagar um estilo…")
            b.clicked.connect(self.apagar_estilo)
            h.addWidget(b)
        f.addRow("", w)

    def guardar_estilo(self):
        nome, ok = QInputDialog.getText(self, "Guardar estilo", "Nome do estilo:")
        nome = nome.strip()[:20]
        if ok and nome and nome not in ESTILOS:
            est = {k: self.cfg[k] for k in CHAVES_ESTILO + ["cores_vozes"]}
            self.leg.mudar("meus_estilos", {**self.cfg["meus_estilos"], nome: est})
            self.refazer()

    def apagar_estilo(self):
        nome, ok = QInputDialog.getItem(self, "Apagar estilo", "Qual estilo apagar?", list(self.cfg["meus_estilos"]), 0, False)
        if ok:
            self.leg.mudar("meus_estilos", {k: v for k, v in self.cfg["meus_estilos"].items() if k != nome})
            self.refazer()

    # ------------------------------------------------------------ tradutor
    def aba_tradutor(self):
        f = self.aba("Tradutor")
        c = QComboBox()
        for k, s in tradutores.SERVICOS.items():
            c.addItem(s["nome"], k)
        c.setCurrentIndex(max(0, c.findData(self.cfg["tradutor"])))
        c.currentIndexChanged.connect(lambda i: (self.leg.mudar("tradutor", c.itemData(i)), self.refazer()))
        f.addRow("Traduzir com", c)
        self.estado = QLabel(wordWrap=True)
        self.serv = c.currentData()
        s = tradutores.SERVICOS[self.serv]
        if self.serv == "local":
            f.addRow(self.estado)
            self.nota(f, "Funciona sem internet e sem custo, e nada sai do seu PC. "
                         "Os serviços online costumam traduzir melhor gírias e expressões.")
            return
        if s.get("editar"):
            e = QLineEdit(self.cfg["urls"].get(self.serv) or s["url"])
            e.setPlaceholderText("https://…/v1")
            serv = self.serv
            e.editingFinished.connect(lambda: self.leg.mudar("urls", {**self.cfg["urls"], serv: e.text().strip()}))
            f.addRow("Endereço", e)
        if s.get("chave") != "nao":
            self.campo = QLineEdit()
            self.campo.setEchoMode(QLineEdit.Password)
            f.addRow("Chave da API" + (" (opcional)" if s["chave"] == "opcional" else ""), self.campo)
            w, h = QWidget(), QHBoxLayout()
            w.setLayout(h)
            h.setContentsMargins(0, 0, 0, 0)
            for nome, acao in (("Salvar chave", self.salvar_chave), ("Apagar chave", self.apagar_chave)):
                b = QPushButton(nome)
                b.clicked.connect(lambda _=False, a=acao: a())
                h.addWidget(b)
            f.addRow(w)
        if "modelo" in s:
            self.modelo = QComboBox()
            self.modelo.setEditable(True)
            self.modelo.addItems(s.get("modelos", []))
            self.modelo.setCurrentText(self.cfg["modelos"].get(self.serv) or s["modelo"])
            self.modelo.lineEdit().setPlaceholderText("busque e escolha um modelo")
            self.modelo.currentTextChanged.connect(
                lambda t, k=self.serv: self.leg.mudar("modelos", {**self.cfg["modelos"], k: t.strip()}))
            f.addRow("Modelo", self.modelo)
            self.botao(f, "Buscar modelos disponíveis", self.buscar_modelos)
        self.botao(f, "Testar (sem custo)", self.testar)
        f.addRow(self.estado)
        self.mostrar_chave()
        if self.serv == "ollama":
            self.nota(f, "O Ollama roda no seu PC: nada sai dele e não há custo por uso.")
            return
        onde = f" A chave é criada em {s['site']}." if s.get("site") else ""
        self.nota(f, f"O texto das falas (nunca o áudio) é enviado a este serviço, que pode cobrar pelo uso.{onde} "
                     "A chave fica criptografada neste PC. Se o serviço falhar, o tradutor gratuito continua.")

    def mostrar_chave(self):
        if tradutores.SERVICOS[self.serv].get("chave") == "nao":
            self.estado.setText("Não precisa de chave. O programa precisa estar aberto neste PC.")
            return
        tem = tradutores.tem_chave(self.serv)
        self.estado.setText("Há uma chave salva." if tem else "Nenhuma chave salva.")
        self.campo.setPlaceholderText("cole aqui para trocar" if tem else "cole aqui a sua chave")

    def salvar_chave(self):
        if not self.campo.text().strip():
            self.estado.setText("Cole a chave primeiro.")
            return
        tradutores.guardar_chave(self.serv, self.campo.text())
        self.campo.clear()
        self.leg.religar_tradutor()
        self.mostrar_chave()

    def apagar_chave(self):
        tradutores.guardar_chave(self.serv, "")
        self.leg.religar_tradutor()
        self.mostrar_chave()

    def _segundo_plano(self, tarefa):
        self.estado.setText("Conectando…")
        serv = self.serv

        def rodar():
            try:
                tarefa(tradutores.Online(serv, self.cfg))
            except Exception as e:
                t = str(e) if isinstance(e, tradutores.Falha) else "resposta inesperada do serviço."
                self.testado.emit(t[:1].upper() + t[1:])
        threading.Thread(target=rodar, daemon=True).start()

    def testar(self):
        self._segundo_plano(lambda o: self.testado.emit(o.testar()))

    def buscar_modelos(self):
        self._segundo_plano(lambda o: self.achados.emit(o.listar_modelos()))

    def mostrar_modelos(self, lista):
        if "modelo" not in tradutores.SERVICOS[self.serv]:
            return
        atual = self.modelo.currentText()
        self.modelo.blockSignals(True)
        self.modelo.clear()
        self.modelo.addItems(lista)
        self.modelo.setCurrentText(atual)
        self.modelo.blockSignals(False)
        self.estado.setText(f"{len(lista)} modelos encontrados. Abra a lista e escolha um.")

    # ------------------------------------------------------------ ações
    def restaurar(self):
        self.leg.restaurar()
        self.montar()

    def abrir_pasta(self):
        p = os.path.join(BASE, "traducoes")
        os.makedirs(p, exist_ok=True)
        os.startfile(p)

    def closeEvent(self, e):
        super().closeEvent(e)
        QTimer.singleShot(0, self.leg.desenhar)  # tira o exemplo da tela

    # ------------------------------------------------------------ peças
    def aba(self, nome):
        w = QWidget()
        f = QFormLayout(w)
        f.setVerticalSpacing(9)
        r = QScrollArea()
        r.setWidgetResizable(True)
        r.setFrameShape(QFrame.NoFrame)
        r.setWidget(w)
        self.abas.addTab(r, nome)
        return f

    def titulo(self, f, txt):
        f.addRow(QLabel(f"<b>{txt}</b>"))

    def grade_lugar(self, f):
        w, g = QWidget(), QGridLayout()
        w.setLayout(g)
        w.setFixedWidth(210)
        g.setContentsMargins(0, 0, 0, 0)
        g.setSpacing(4)
        self.botoes_lugar = {}
        for i, linha in enumerate(LUGARES):
            for k, lugar in enumerate(linha):
                b = QPushButton(("↖↑↗", "←•→", "↙↓↘")[i][k])
                b.setCheckable(True)
                b.setChecked(self.cfg["lugar"] == lugar)
                b.setToolTip(lugar.replace("-", " / "))
                b.setStyleSheet("QPushButton:checked{background:#2563eb;color:white}")
                b.clicked.connect(lambda _=False, x=lugar: self.por_em(x))
                self.botoes_lugar[lugar] = b
                g.addWidget(b, i, k)
        f.addRow("Lugar na tela", w)

    def por_em(self, lugar):
        self.leg.mudar("lugar", lugar)
        for l, b in self.botoes_lugar.items():
            b.setChecked(l == lugar)

    def lista(self, f, rotulo, chave, op):
        c = QComboBox()
        for nome, v in op:
            c.addItem(nome, v)
        c.setCurrentIndex(next((k for k, (_, v) in enumerate(op) if v == self.cfg[chave]), 0))
        c.currentIndexChanged.connect(lambda k: self.leg.mudar(chave, op[k][1]))
        c.wheelEvent = lambda e: e.ignore()
        f.addRow(rotulo, c)

    def marca(self, f, rotulo, chave, refaz=False):
        c = QCheckBox(rotulo)
        c.setChecked(bool(self.cfg[chave]))
        c.toggled.connect(lambda v: (self.leg.mudar(chave, v), self.refazer() if refaz else None))
        f.addRow(c)

    def regua(self, f, rotulo, chave, a, b, sufixo, div=1):
        w, h = QWidget(), QHBoxLayout()
        w.setLayout(h)
        h.setContentsMargins(0, 0, 0, 0)
        s, t = QSlider(Qt.Horizontal), QLabel()
        t.setFixedWidth(95)

        def mostrar(v):
            t.setText(f"{v / div:g}".replace(".", ",") + sufixo)

        s.setRange(a, b)
        s.setValue(round(self.cfg[chave] * div))
        s.wheelEvent = lambda e: e.ignore()  # rolar a página não muda valores sem querer
        mostrar(s.value())
        s.valueChanged.connect(lambda v: (mostrar(v), self.leg.mudar(chave, v / div if div > 1 else v)))
        h.addWidget(s)
        h.addWidget(t)
        f.addRow(rotulo, w)

    def cor(self, f, rotulo, chave):
        """chave: opção simples ou (lista, posição)"""
        b = QPushButton()
        ler = lambda: self.cfg[chave[0]][chave[1]] if isinstance(chave, tuple) else self.cfg[chave]
        pinta = lambda: b.setStyleSheet(f"background:{ler()};border:1px solid #888;min-height:16px")
        pinta()

        def escolher():
            c = QColorDialog.getColor(QColor(ler()), self, rotulo)
            if c.isValid():
                if isinstance(chave, tuple):
                    cs = list(self.cfg[chave[0]])
                    cs[chave[1]] = c.name()
                    self.leg.mudar(chave[0], cs)
                else:
                    self.leg.mudar(chave, c.name())
                pinta()
        b.clicked.connect(lambda _=False: escolher())
        f.addRow(rotulo, b)

    def texto(self, f, rotulo, chave, dica):
        t = QPlainTextEdit(self.cfg[chave])
        t.setPlaceholderText(dica)
        t.textChanged.connect(lambda: self.leg.mudar(chave, t.toPlainText()))
        f.addRow(rotulo, t)

    def botao(self, f, rotulo, acao):
        b = QPushButton(rotulo)
        b.clicked.connect(lambda _=False: acao())
        f.addRow(b)

    def nota(self, f, txt):
        f.addRow(QLabel(txt, wordWrap=True))
