"""Aba "Página": um registro por página ou vários (etiquetas, cartões)."""

import json
import os

from PyQt6.QtCore import QRectF, QSettings, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPen
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout,
                             QGridLayout, QGroupBox, QHBoxLayout, QInputDialog, QLabel,
                             QMessageBox, QPushButton, QRadioButton, QSizePolicy, QSpinBox,
                             QVBoxLayout, QWidget)

from .traducao import T
from .etiquetas import PAPEIS, PREDEFINIDOS, Layout, importar_odt, importar_pmc

MEDIDAS = (  # atributo, rótulo, grupo
    ("pagina_l", "Largura", "pagina"), ("pagina_a", "Altura", "pagina"),
    ("etq_l", "Largura", "etq"), ("etq_a", "Altura", "etq"),
    ("margem_sup", "Margem superior", "etq"), ("margem_esq", "Margem esquerda", "etq"),
    ("espaco_h", "Espaço entre colunas", "etq"), ("espaco_v", "Espaço entre linhas", "etq"),
    ("recuo", "Margem interna", "cont"),
)


class DiagramaFolha(QWidget):
    """Desenho da folha com as etiquetas numeradas (as puladas em cinza)."""

    def __init__(self):
        super().__init__()
        self.lay = Layout()
        self.pular = 0
        self.setMinimumSize(220, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def sizeHint(self):
        return QSize(340, 480)

    def paintEvent(self, ev):
        lay = self.lay
        if lay.pagina_l <= 0 or lay.pagina_a <= 0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        borda = 12
        esc = min((self.width() - 2 * borda) / lay.pagina_l, (self.height() - 2 * borda) / lay.pagina_a)
        ox = (self.width() - lay.pagina_l * esc) / 2
        oy = (self.height() - lay.pagina_a * esc) / 2
        p.fillRect(QRectF(ox + 3, oy + 3, lay.pagina_l * esc, lay.pagina_a * esc), QColor(0, 0, 0, 40))
        p.fillRect(QRectF(ox, oy, lay.pagina_l * esc, lay.pagina_a * esc), QColor("white"))
        p.setPen(QPen(QColor("#808080"), 1))
        p.drawRect(QRectF(ox, oy, lay.pagina_l * esc, lay.pagina_a * esc))
        f = QFont(self.font())
        f.setPixelSize(max(int(min(lay.etq_a, lay.etq_l) * esc / 3), 7))
        p.setFont(f)
        fora = QRectF(0, 0, lay.pagina_l, lay.pagina_a)
        for i, (x, y) in enumerate(lay.posicoes()[:2000]):
            r = QRectF(ox + x * esc, oy + y * esc, lay.etq_l * esc, lay.etq_a * esc)
            dentro = fora.contains(QRectF(x, y, lay.etq_l, lay.etq_a).adjusted(0.05, 0.05, -0.05, -0.05))
            if i < self.pular:
                p.setBrush(QColor("#d9d9d9"))
            elif not dentro:
                p.setBrush(QColor("#ffc9c9"))
            else:
                p.setBrush(QColor("#e8f0fe"))
            p.setPen(QPen(QColor("#5f7fbf"), 1))
            p.drawRoundedRect(r, 2, 2)
            p.setPen(QColor("#444"))
            p.drawText(r, Qt.AlignmentFlag.AlignCenter, str(i + 1))
        p.end()


class AbaPagina(QWidget):
    mudou = pyqtSignal()

    def __init__(self, cfg: QSettings):
        super().__init__()
        self.cfg = cfg
        self.lay = Layout()
        self._carregando = False

        lay = QHBoxLayout(self)
        esq = QVBoxLayout()
        lay.addLayout(esq, 3)

        self.rb_uma = QRadioButton(T("Um registro por página (cartas, declarações, documentos)"))
        self.rb_varias = QRadioButton(T("Vários registros por página (etiquetas, cartões, crachás)"))
        self.rb_uma.setChecked(True)
        self.rb_varias.toggled.connect(self._modo_mudou)
        esq.addWidget(self.rb_uma)
        esq.addWidget(self.rb_varias)

        self.painel = QWidget()
        pl = QVBoxLayout(self.painel)
        pl.setContentsMargins(0, 0, 0, 0)
        esq.addWidget(self.painel, 1)

        linha = QHBoxLayout()
        self.cb_pre = QComboBox()
        self.cb_pre.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cb_pre.setMinimumContentsLength(28)
        self.cb_pre.activated.connect(self._predefinido_escolhido)
        linha.addWidget(QLabel(T("Folha:")))
        linha.addWidget(self.cb_pre, 1)
        pl.addLayout(linha)
        linha = QHBoxLayout()
        for texto, icone, func in ((T("Salvar como…"), "document-save-as", self._salvar_predefinido),
                                   (T("Excluir"), "edit-delete", self._excluir_predefinido),
                                   (T("Importar Pimaco (.pmc) ou ODT…"), "document-import", self._importar)):
            b = QPushButton(QIcon.fromTheme(icone), texto)
            b.clicked.connect(func)
            linha.addWidget(b)
            if texto == T("Excluir"):
                self.bt_excluir = b
        linha.addStretch()
        pl.addLayout(linha)

        self.spins = {}

        def spin(attr):
            s = QDoubleSpinBox(decimals=2, minimum=0.0, maximum=2000.0, singleStep=0.5, suffix=" mm")
            s.setKeyboardTracking(False)
            s.valueChanged.connect(lambda v, a=attr: self._valor(a, v))
            self.spins[attr] = s
            return s

        g = QGroupBox(T("Página"))
        gl = QGridLayout(g)
        self.cb_papel = QComboBox()
        for n in list(PAPEIS) + ["Personalizado"]:
            self.cb_papel.addItem(T(n), n)
        self.cb_papel.activated.connect(self._papel_escolhido)
        gl.addWidget(QLabel(T("Papel:")), 0, 0)
        gl.addWidget(self.cb_papel, 0, 1)
        bt = QPushButton(QIcon.fromTheme("object-rotate-right"), T("Deitar / em pé"))
        bt.clicked.connect(self._girar)
        gl.addWidget(bt, 0, 2, 1, 2)
        gl.addWidget(QLabel(T("Largura:")), 1, 0)
        gl.addWidget(spin("pagina_l"), 1, 1)
        gl.addWidget(QLabel(T("Altura:")), 1, 2)
        gl.addWidget(spin("pagina_a"), 1, 3)
        pl.addWidget(g)

        g = QGroupBox(T("Etiqueta / cartão"))
        gl = QGridLayout(g)
        pares = (("etq_l", T("Largura:"), "etq_a", T("Altura:")),
                 ("margem_sup", T("Margem superior:"), "margem_esq", T("Margem esquerda:")),
                 ("espaco_h", T("Espaço entre colunas:"), "espaco_v", T("Espaço entre linhas:")))
        for r, (a1, t1, a2, t2) in enumerate(pares):
            gl.addWidget(QLabel(t1), r, 0)
            gl.addWidget(spin(a1), r, 1)
            gl.addWidget(QLabel(t2), r, 2)
            gl.addWidget(spin(a2), r, 3)
        self.sp_col = QSpinBox(minimum=1, maximum=50)
        self.sp_lin = QSpinBox(minimum=1, maximum=100)
        self.sp_col.valueChanged.connect(lambda v: self._valor("colunas", v))
        self.sp_lin.valueChanged.connect(lambda v: self._valor("linhas", v))
        gl.addWidget(QLabel(T("Colunas:")), 3, 0)
        gl.addWidget(self.sp_col, 3, 1)
        gl.addWidget(QLabel(T("Linhas:")), 3, 2)
        gl.addWidget(self.sp_lin, 3, 3)
        linha = QHBoxLayout()
        b = QPushButton(T("Calcular colunas e linhas"))
        b.setToolTip(T("Quantas cabem na página com estas medidas e margens"))
        b.clicked.connect(self._calcular)
        linha.addWidget(b)
        b = QPushButton(T("Centralizar na página"))
        b.setToolTip(T("Acerta as margens para a grade ficar no meio da folha"))
        b.clicked.connect(self._centralizar)
        linha.addWidget(b)
        linha.addStretch()
        gl.addLayout(linha, 4, 0, 1, 4)
        pl.addWidget(g)

        g = QGroupBox(T("Conteúdo de cada etiqueta"))
        gl = QFormLayout(g)
        gl.addRow(T("Margem interna:"), spin("recuo"))
        self.ck_centro = QCheckBox(T("Centralizar na altura"))
        self.ck_reduzir = QCheckBox(T("Diminuir o texto que não couber (editor interno)"))
        self.ck_contorno = QCheckBox(T("Desenhar o contorno (linha de corte, para cartões em papel comum)"))
        for ck, attr in ((self.ck_centro, "centralizar"), (self.ck_reduzir, "reduzir"),
                         (self.ck_contorno, "contorno")):
            ck.toggled.connect(lambda v, a=attr: self._valor(a, v))
            gl.addRow("", ck)
        pl.addWidget(g)

        g = QGroupBox(T("Impressão"))
        gl = QFormLayout(g)
        self.sp_inicio = QSpinBox(minimum=1, maximum=5000)
        self.sp_inicio.setToolTip(T("Para aproveitar uma folha já usada: as etiquetas antes desta ficam em branco"))
        self.sp_inicio.valueChanged.connect(self._impressao_mudou)
        self.sp_copias = QSpinBox(minimum=1, maximum=1000)
        self.sp_copias.setToolTip(T("Sem base de dados aberta: quantas etiquetas iguais"))
        self.sp_copias.valueChanged.connect(self._impressao_mudou)
        gl.addRow(T("Começar na etiqueta nº:"), self.sp_inicio)
        gl.addRow(T("Cópias de cada registro:"), self.sp_copias)
        pl.addWidget(g)

        self.lb_info = QLabel()
        self.lb_info.setWordWrap(True)
        pl.addWidget(self.lb_info)
        pl.addStretch()

        self.diagrama = DiagramaFolha()
        lay.addWidget(self.diagrama, 2)

        self._restaurar()

    # ---------------------------------------------------------- estado

    def varias(self):
        return self.rb_varias.isChecked()

    def pular(self):
        return self.sp_inicio.value() - 1

    def copias(self):
        return self.sp_copias.value()

    def _salvos(self):
        try:
            return [Layout.de_dict(d) for d in json.loads(self.cfg.value("layouts_salvos", "[]"))]
        except (ValueError, TypeError, KeyError):
            return []

    def _gravar_salvos(self, lista):
        self.cfg.setValue("layouts_salvos", json.dumps([l.para_dict() for l in lista], ensure_ascii=False))

    def _encher_predefinidos(self, selecionar=None):
        self.cb_pre.clear()
        self.cb_pre.addItem(T("— escolha uma folha pronta —"), None)
        for l in PREDEFINIDOS:
            self.cb_pre.addItem(QIcon.fromTheme("document-properties"), l.nome, ("pre", l.nome))
        for l in self._salvos():
            self.cb_pre.addItem(QIcon.fromTheme("user-bookmarks"), l.nome, ("meu", l.nome))
        i = max(self.cb_pre.findText(selecionar), 0) if selecionar else 0
        self.cb_pre.setCurrentIndex(i)
        self._botoes()

    def _botoes(self):
        d = self.cb_pre.currentData()
        self.bt_excluir.setEnabled(bool(d and d[0] == "meu"))

    def _restaurar(self):
        try:
            self.lay = Layout.de_dict(json.loads(self.cfg.value("layout", "")))
        except (ValueError, TypeError, KeyError):
            self.lay = Layout.de_dict(PREDEFINIDOS[0].para_dict())
        self._encher_predefinidos(self.lay.nome)
        self.sp_copias.setValue(int(self.cfg.value("copias", 1)))
        self.sp_inicio.setValue(int(self.cfg.value("inicio", 1)))
        self.rb_varias.setChecked(self.cfg.value("varias", False, type=bool))
        self._mostrar()
        self._modo_mudou(self.varias())

    def _mostrar(self):
        """Layout → campos."""
        self._carregando = True
        for attr, s in self.spins.items():
            s.setValue(getattr(self.lay, attr))
        self.sp_col.setValue(self.lay.colunas)
        self.sp_lin.setValue(self.lay.linhas)
        self.ck_centro.setChecked(self.lay.centralizar)
        self.ck_reduzir.setChecked(self.lay.reduzir)
        self.ck_contorno.setChecked(self.lay.contorno)
        papel = next((n for n, (l, a) in PAPEIS.items()
                      if {round(l, 1), round(a, 1)} == {round(self.lay.pagina_l, 1), round(self.lay.pagina_a, 1)}),
                     "Personalizado")
        self.cb_papel.setCurrentIndex(max(self.cb_papel.findData(papel), 0))
        self._carregando = False
        self._atualizar()

    def _valor(self, attr, v):
        if self._carregando:
            return
        setattr(self.lay, attr, v)
        if attr in ("pagina_l", "pagina_a"):
            self._mostrar()
            return
        self._atualizar()

    def _atualizar(self):
        self.sp_inicio.setMaximum(max(self.lay.por_pagina, 1))
        self.diagrama.lay = self.lay
        self.diagrama.pular = self.pular()
        self.diagrama.update()
        probs = self.lay.problemas()
        txt = T("<b>{0}</b> por folha ({1} × {2}), cada uma com {3:g} × {4:g} mm.").format(
            self.lay.por_pagina, self.lay.colunas, self.lay.linhas, self.lay.etq_l, self.lay.etq_a)
        if probs:
            txt += T("<br><span style='color:#b00020'>Atenção: ") + "; ".join(probs) + ".</span>"
        txt += (T("<br><small>Na impressão, use escala 100% (sem “ajustar à página”). "
                "Teste antes numa folha comum contra a luz, sobre a folha de etiquetas.</small>"))
        self.lb_info.setText(txt)
        if not self._carregando:
            self.cfg.setValue("layout", json.dumps(self.lay.para_dict(), ensure_ascii=False))
            self.mudou.emit()

    def _impressao_mudou(self):
        self.cfg.setValue("copias", self.sp_copias.value())
        self.cfg.setValue("inicio", self.sp_inicio.value())
        self.diagrama.pular = self.pular()
        self.diagrama.update()
        self.mudou.emit()

    def _modo_mudou(self, varias):
        self.painel.setEnabled(varias)
        self.diagrama.setVisible(varias)
        self.cfg.setValue("varias", varias)
        self.mudou.emit()

    # ---------------------------------------------------------- ações

    def usar(self, lay, inicio=1, copias=1):
        """Usa este layout no modo vários por página (linha de comando)."""
        self.lay = Layout.de_dict(lay.para_dict())
        self.rb_varias.setChecked(True)
        self._mostrar()
        self.sp_inicio.setValue(inicio)
        self.sp_copias.setValue(copias)

    def _predefinido_escolhido(self, i):
        d = self.cb_pre.itemData(i)
        self._botoes()
        if not d:
            return
        fonte = PREDEFINIDOS if d[0] == "pre" else self._salvos()
        for l in fonte:
            if l.nome == d[1]:
                self.lay = Layout.de_dict(l.para_dict())
                self._mostrar()
                return

    def _papel_escolhido(self, _):
        nome = self.cb_papel.currentData()
        if nome in PAPEIS:
            l, a = PAPEIS[nome]
            if self.lay.pagina_l > self.lay.pagina_a:
                l, a = a, l
            self.lay.pagina_l, self.lay.pagina_a = l, a
            self._mostrar()

    def _girar(self):
        self.lay.pagina_l, self.lay.pagina_a = self.lay.pagina_a, self.lay.pagina_l
        self._mostrar()

    def _calcular(self):
        self.lay.calcular_grade()
        self._mostrar()

    def _centralizar(self):
        self.lay.centralizar_na_pagina()
        self._mostrar()

    def _salvar_predefinido(self):
        nome, ok = QInputDialog.getText(self, T("Salvar folha"), T("Nome desta folha:"), text=self.lay.nome)
        nome = nome.strip()
        if not ok or not nome:
            return
        if any(l.nome == nome for l in PREDEFINIDOS):
            nome += T(" (minha)")
        lista = [l for l in self._salvos() if l.nome != nome]
        self.lay.nome = nome
        lista.append(Layout.de_dict(self.lay.para_dict()))
        self._gravar_salvos(lista)
        self._encher_predefinidos(nome)
        self._atualizar()

    def _excluir_predefinido(self):
        d = self.cb_pre.currentData()
        if not d or d[0] != "meu":
            return
        if QMessageBox.question(self, T("Mala Direta"), T("Excluir a folha “{0}”?").format(d[1])) != QMessageBox.StandardButton.Yes:
            return
        self._gravar_salvos([l for l in self._salvos() if l.nome != d[1]])
        self._encher_predefinidos()

    def _importar(self):
        pasta = self.cfg.value("pasta_layout", os.path.expanduser("~"))
        arq, _ = QFileDialog.getOpenFileName(
            self, T("Importar folha de etiquetas"), pasta,
            T("Pimaco ou ODT de etiquetas (*.pmc *.odt *.ott);;Pimaco (*.pmc);;ODT com tabela de etiquetas (*.odt *.ott)"))
        if arq:
            self.cfg.setValue("pasta_layout", os.path.dirname(arq))
            self.importar(arq)

    def importar(self, arq, avisar=True):
        try:
            lay = importar_pmc(arq) if arq.lower().endswith(".pmc") else importar_odt(arq)
        except Exception as e:  # noqa: BLE001 - mostrado ao usuário
            QMessageBox.warning(self, T("Mala Direta"), T("Não foi possível ler a folha:\n{0}\n\n{1}").format(arq, e))
            return False
        self.lay = lay
        self.rb_varias.setChecked(True)
        self._mostrar()
        self.cb_pre.setCurrentIndex(0)
        if avisar:
            QMessageBox.information(
                self, T("Mala Direta"),
                T("Folha importada: {0} × {1} etiquetas de {2:g} × {3:g} mm.\n"
                  "Use “Salvar como…” para guardá-la na lista.").format(lay.colunas, lay.linhas, lay.etq_l, lay.etq_a))
        return True
