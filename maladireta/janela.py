"""Janela principal do Mala Direta."""

import html
import os
import shutil
import subprocess
import tempfile

from PyQt6.QtCore import (QAbstractTableModel, QEvent, QModelIndex, QSettings, QStandardPaths, QSortFilterProxyModel, Qt,
                          QThread, QTimer, QUrl, pyqtSignal)
from PyQt6.QtGui import (QAction, QColor, QDesktopServices, QFont, QGuiApplication, QIcon, QPixmap,
                         QFontDatabase, QKeySequence, QSyntaxHighlighter, QTextCharFormat, QTextDocument)
from PyQt6.QtPrintSupport import QPrintDialog
from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QButtonGroup, QCheckBox, QColorDialog,
                             QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFrame, QInputDialog, QMenu, QFontComboBox, QFormLayout, QGroupBox,
                             QHBoxLayout, QLabel, QLineEdit, QListWidget,
                             QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit,
                             QProgressBar, QPushButton, QRadioButton, QScrollArea, QSpinBox, QSplitter,
                             QSizePolicy, QStackedWidget, QStyledItemDelegate, QTableView, QTabWidget, QTextBrowser, QTextEdit,
                             QToolBar, QVBoxLayout, QWidget)

from .traducao import T
from . import VERSAO, editor, sobre
from .campos import PADRAO, Registro, chave, nome_de_arquivo, substituir_texto
from .dados import ErroBase, Tabela, ler_base, salvar_csv
from .etiquetas import distribuir
from .odt import ErroModelo, ModeloODT, converter_pdf, gerar_etiquetas, soffice
from .pagina import AbaPagina

FILTRO_BASE = (T("Bases de dados (*.csv *.tsv *.txt *.ods *.odt);;CSV (*.csv *.tsv *.txt);;"
               "Planilha ODS (*.ods);;Documento ODT com tabela (*.odt);;Todos os arquivos (*)"))
MODELO_INICIAL = (T("<p>«Nome»</p><p></p><p>Prezado(a) «Nome»,</p>"
                  "<p>(escreva aqui o texto da carta)</p><p></p><p>Atenciosamente,</p>"))


def curto(caminho):
    """Caminho com ~ no lugar da pasta pessoal."""
    casa = os.path.expanduser("~")
    return "~" + caminho[len(casa):] if caminho == casa or caminho.startswith(casa + os.sep) else caminho


def icone(nome, botao, texto):
    """Ícone do tema; sem tema de ícones, põe um texto no botão."""
    ic = QIcon.fromTheme(nome)
    if ic.isNull():
        botao.setText(texto)
    else:
        botao.setIcon(ic)
    return botao


# ---------------------------------------------------------------- tabela de registros

class ModeloRegistros(QAbstractTableModel):
    marcacaoMudou = pyqtSignal()
    editado = pyqtSignal()          # célula, linha ou coluna mudou
    colunasMudaram = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.colunas, self.linhas, self.marcados = [], [], []

    def definir(self, colunas, linhas):
        self.beginResetModel()
        self.colunas, self.linhas = colunas, linhas
        self.marcados = [True] * len(linhas)
        self.endResetModel()
        self.marcacaoMudou.emit()

    def rowCount(self, pai=QModelIndex()):
        return 0 if pai.isValid() else len(self.linhas)

    def columnCount(self, pai=QModelIndex()):
        return 0 if pai.isValid() else len(self.colunas) + 1

    def headerData(self, sec, orient, papel=Qt.ItemDataRole.DisplayRole):
        if papel == Qt.ItemDataRole.DisplayRole and orient == Qt.Orientation.Horizontal:
            return T("Nº") if sec == 0 else self.colunas[sec - 1]
        return None

    def data(self, ind, papel=Qt.ItemDataRole.DisplayRole):
        r, c = ind.row(), ind.column()
        if c == 0:
            if papel == Qt.ItemDataRole.CheckStateRole:
                return Qt.CheckState.Checked if self.marcados[r] else Qt.CheckState.Unchecked
            if papel in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
                return r + 1
            return None
        if papel == Qt.ItemDataRole.DisplayRole:
            return self.linhas[r][c - 1].replace("\n", " ⏎ ")
        if papel == Qt.ItemDataRole.ToolTipRole:
            return self.linhas[r][c - 1]
        if papel == Qt.ItemDataRole.EditRole:
            return self.linhas[r][c - 1]
        return None

    def flags(self, ind):
        f = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        if ind.column() == 0:
            f |= Qt.ItemFlag.ItemIsUserCheckable
        else:
            f |= Qt.ItemFlag.ItemIsEditable
        return f

    def setData(self, ind, valor, papel=Qt.ItemDataRole.EditRole):
        if ind.column() == 0 and papel == Qt.ItemDataRole.CheckStateRole:
            self.marcados[ind.row()] = Qt.CheckState(valor) == Qt.CheckState.Checked
            self.dataChanged.emit(ind, ind, [papel])
            self.marcacaoMudou.emit()
            return True
        if ind.column() > 0 and papel == Qt.ItemDataRole.EditRole:
            valor = str(valor)
            linha = self.linhas[ind.row()]
            while len(linha) < len(self.colunas):
                linha.append("")
            if linha[ind.column() - 1] != valor:
                linha[ind.column() - 1] = valor
                self.dataChanged.emit(ind, ind)
                self.editado.emit()
            return True
        return False

    # edição da estrutura (as listas são as mesmas da Tabela, que fica atualizada junto)

    def inserir_linha(self, pos=None):
        pos = len(self.linhas) if pos is None else pos
        self.beginInsertRows(QModelIndex(), pos, pos)
        self.linhas.insert(pos, [""] * len(self.colunas))
        self.marcados.insert(pos, True)
        self.endInsertRows()
        self.editado.emit()
        self.marcacaoMudou.emit()
        return pos

    def remover_linhas(self, linhas):
        for r in sorted(set(linhas), reverse=True):
            self.beginRemoveRows(QModelIndex(), r, r)
            del self.linhas[r]
            del self.marcados[r]
            self.endRemoveRows()
        self.editado.emit()
        self.marcacaoMudou.emit()

    def inserir_coluna(self, nome, pos=None):
        pos = len(self.colunas) if pos is None else pos
        self.beginInsertColumns(QModelIndex(), pos + 1, pos + 1)
        self.colunas.insert(pos, nome)
        for l in self.linhas:
            while len(l) < pos:
                l.append("")
            l.insert(pos, "")
        self.endInsertColumns()
        self.editado.emit()
        self.colunasMudaram.emit()

    def renomear_coluna(self, i, nome):
        self.colunas[i] = nome
        self.headerDataChanged.emit(Qt.Orientation.Horizontal, i + 1, i + 1)
        self.editado.emit()
        self.colunasMudaram.emit()

    def remover_coluna(self, i):
        self.beginRemoveColumns(QModelIndex(), i + 1, i + 1)
        del self.colunas[i]
        for l in self.linhas:
            if i < len(l):
                del l[i]
        self.endRemoveColumns()
        self.editado.emit()
        self.colunasMudaram.emit()

    def marcar(self, linhas, como=None):
        for r in linhas:
            self.marcados[r] = (not self.marcados[r]) if como is None else como
        if self.linhas:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self.linhas) - 1, 0))
        self.marcacaoMudou.emit()

    def registros(self):
        return [Registro(self.colunas, l, i + 1)
                for i, l in enumerate(self.linhas)
                if self.marcados[i] and any(c.strip() for c in l)]


class EditorCelula(QStyledItemDelegate):
    """Edita a célula num campo de várias linhas.

    Enter confirma e desce para a linha de baixo (na última, cria uma linha nova);
    Shift+Enter quebra a linha dentro da célula; Tab vai para a célula ao lado.
    """

    def __init__(self, pai, ao_enter=None):
        super().__init__(pai)
        self.ao_enter = ao_enter

    def createEditor(self, pai, opcao, ind):
        ed = QPlainTextEdit(pai)
        ed.setTabChangesFocus(True)
        ed.setFrameShape(QFrame.Shape.NoFrame)
        ed.installEventFilter(self)
        return ed

    def setEditorData(self, ed, ind):
        ed.setPlainText(ind.data(Qt.ItemDataRole.EditRole) or "")
        ed.selectAll()

    def setModelData(self, ed, modelo, ind):
        modelo.setData(ind, ed.toPlainText(), Qt.ItemDataRole.EditRole)

    def updateEditorGeometry(self, ed, opcao, ind):
        r = opcao.rect
        linhas = max((ind.data(Qt.ItemDataRole.EditRole) or "").count("\n") + 1, 1)
        alt = max(r.height(), ed.fontMetrics().lineSpacing() * min(linhas + 1, 6) + 8)
        ed.setGeometry(r.x(), r.y(), max(r.width(), 160), alt)

    def eventFilter(self, ed, ev):
        if ed.property("fechado"):
            return ev.type() in (QEvent.Type.FocusOut, QEvent.Type.KeyPress)
        if ev.type() == QEvent.Type.KeyPress and ev.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if ev.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                ed.insertPlainText("\n")
            else:
                self.commitData.emit(ed)
                ed.setProperty("fechado", True)
                self.closeEditor.emit(ed, QStyledItemDelegate.EndEditHint.NoHint)
                if self.ao_enter:
                    QTimer.singleShot(0, self.ao_enter)
            return True
        if ev.type() == QEvent.Type.KeyPress and ev.key() == Qt.Key.Key_Escape:
            ed.setProperty("fechado", True)
            self.closeEditor.emit(ed, QStyledItemDelegate.EndEditHint.RevertModelCache)
            return True
        return super().eventFilter(ed, ev)


class Filtro(QSortFilterProxyModel):
    def __init__(self):
        super().__init__()
        # sem reordenar sozinho: a linha nova fica embaixo e as linhas não pulam enquanto se edita
        self.setDynamicSortFilter(False)
        self.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.setFilterKeyColumn(-1)
        self.setSortRole(Qt.ItemDataRole.EditRole)


# ---------------------------------------------------------------- realce dos campos no editor

class RealceCampos(QSyntaxHighlighter):
    def __init__(self, doc):
        super().__init__(doc)
        self.conhecidos = None
        self.ok = QTextCharFormat()
        self.ok.setBackground(QColor("#fff2b3"))
        self.ruim = QTextCharFormat()
        self.ruim.setBackground(QColor("#ffc9c9"))

    def highlightBlock(self, texto):
        for m in PADRAO.finditer(texto):
            nome = m.group(1) if m.group(1) is not None else m.group(2)
            bom = self.conhecidos is None or chave(nome) in self.conhecidos
            self.setFormat(m.start(), m.end() - m.start(), self.ok if bom else self.ruim)


# ---------------------------------------------------------------- geração com modelo ODT (em outra thread)

class TrabalhoODT(QThread):
    progresso = pyqtSignal(int, str)
    terminou = pyqtSignal(str, list)   # erro ("" = ok), arquivos gerados

    def __init__(self, modelo, registros, pasta, formato, unico, nome, faltando, folhas=None):
        super().__init__()
        self.folhas = folhas    # (layout, páginas) para vários por página
        self.modelo, self.registros, self.pasta = modelo, registros, pasta
        self.formato, self.unico, self.nome, self.faltando = formato, unico, nome, faltando

    def run(self):
        try:
            gerados = self._gerar()
            self.terminou.emit("", gerados)
        except Exception as e:  # noqa: BLE001 - mostrado ao usuário
            self.terminou.emit(str(e), [])

    def _gerar(self):
        pdf = self.formato == "pdf"
        temp = tempfile.mkdtemp(prefix="maladireta-") if pdf else None
        destino_odt = temp or self.pasta
        odts = []
        if self.folhas:
            lay, paginas = self.folhas
            arq = os.path.join(destino_odt, nome_de_arquivo(self.nome) + ".odt")
            gerar_etiquetas(self.modelo, arq, paginas, lay, self.faltando,
                            lambda n: self.progresso.emit(n, T("Montando a folha {0}…").format(n)))
            odts.append(arq)
        elif self.unico:
            base = nome_de_arquivo(self.nome)
            arq = os.path.join(destino_odt, base + ".odt")
            self.modelo.gerar_unico(arq, self.registros, self.faltando,
                                    lambda n: self.progresso.emit(n, T("Mesclando registro {0}…").format(n)))
            odts.append(arq)
        else:
            usados = set()
            for n, reg in enumerate(self.registros, 1):
                base = nome_de_arquivo(substituir_texto(self.nome, reg))
                final, k = base, 2
                while final.casefold() in usados:
                    final = f"{base} ({k})"
                    k += 1
                usados.add(final.casefold())
                arq = os.path.join(destino_odt, final + ".odt")
                self.modelo.gerar(arq, reg, self.faltando)
                odts.append(arq)
                self.progresso.emit(n, T("Mesclando registro {0}…").format(n))
        if not pdf:
            return odts
        self.progresso.emit(-1, T("Convertendo para PDF com o LibreOffice…"))
        try:
            converter_pdf(odts, self.pasta)
        finally:
            for a in odts:
                os.remove(a)
            os.rmdir(temp)
        return [os.path.join(self.pasta, os.path.splitext(os.path.basename(a))[0] + ".pdf")
                for a in odts]


# ---------------------------------------------------------------- janela

class Janela(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(T("Mala Direta"))
        arq_icone = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "icons", "mala-direta.svg")
        self.setWindowIcon(QIcon.fromTheme("mala-direta", QIcon(arq_icone)))
        self.cfg = QSettings("maladireta", "maladireta")
        self.tabelas = []
        self.caminho_base = ""
        self.modelo_odt = None
        self.caminho_modelo_editor = ""
        self.trabalho = None

        self.registros = ModeloRegistros()
        self.filtro = Filtro()
        self.filtro.setSourceModel(self.registros)
        self.registros.marcacaoMudou.connect(self._marcacao_mudou)
        self.base_modificada = False
        self.registros.editado.connect(self._base_editada)
        self.registros.colunasMudaram.connect(self._campos_mudaram)

        self.abas = QTabWidget()
        self.abas.addTab(self._aba_dados(), QIcon.fromTheme("x-office-spreadsheet"), T("1. Dados"))
        self.abas.addTab(self._aba_modelo(), QIcon.fromTheme("x-office-document"), T("2. Modelo"))
        self.aba_pagina = AbaPagina(self.cfg)
        self.abas.addTab(self.aba_pagina, QIcon.fromTheme("document-page-setup", QIcon.fromTheme("document-properties")),
                         T("3. Página"))
        self.abas.addTab(self._aba_previa(), QIcon.fromTheme("document-preview"), T("4. Prévia"))
        self.abas.addTab(self._aba_gerar(), QIcon.fromTheme("document-export"), T("5. Gerar"))
        self.aba_pagina.mudou.connect(self._pagina_mudou)
        self.abas.currentChanged.connect(self._aba_mudou)
        self.setCentralWidget(self.abas)
        self.statusBar()

        self._menus()

        self._restaurar()
        self._marcacao_mudou()

    # ------------------------------------------------------------ menus, ajuda, sobre

    def _menus(self):
        def acao(texto, icones, func, atalho=None):
            ic = QIcon()
            for n in icones:
                ic = QIcon.fromTheme(n)
                if not ic.isNull():
                    break
            a = QAction(ic, texto, self)
            a.triggered.connect(func)
            if atalho:
                a.setShortcut(atalho)
            return a

        mb = self.menuBar()
        m = mb.addMenu(T("&Arquivo"))
        m.addAction(acao(T("&Abrir base de dados…"), ["document-open"], self.abrir_base_dialogo,
                         QKeySequence.StandardKey.Open))
        m.addSeparator()
        m.addAction(acao(T("Sair"), ["application-exit"], self.close, QKeySequence.StandardKey.Quit))
        m = mb.addMenu(T("A&juda"))
        m.addAction(acao(T("&Ajuda"), ["help-contents"], self.mostrar_ajuda, QKeySequence.StandardKey.HelpContents))
        m.addAction(acao(T("Página do &projeto"), ["internet-web-browser", "applications-internet"],
                         lambda: QDesktopServices.openUrl(QUrl(sobre.PROJETO_URL))))
        m.addSeparator()
        m.addAction(acao(T("&Licença…"), ["license", "text-x-generic"], self.mostrar_licenca))
        m.addAction(acao(T("&Sobre o {0}…").format(sobre.NOME), ["help-about"], self.mostrar_sobre))

    def _dialogo_texto(self, titulo, texto, html_=False):
        d = QDialog(self)
        d.setWindowTitle(titulo)
        d.resize(660, 540)
        lay = QVBoxLayout(d)
        if html_:
            v = QTextBrowser()
            v.setOpenExternalLinks(True)
            v.setHtml(texto)
        else:
            v = QPlainTextEdit(texto)
            v.setReadOnly(True)
            v.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        lay.addWidget(v)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        bb.rejected.connect(d.reject)
        lay.addWidget(bb)
        d.exec()

    def mostrar_ajuda(self):
        self._dialogo_texto(T("Ajuda — {0}").format(sobre.NOME), sobre.ajuda_html(), True)

    def mostrar_licenca(self):
        self._dialogo_texto(T("Licença — {0}").format(sobre.NOME), sobre.LICENCA_MIT)

    def mostrar_sobre(self):
        d = QMessageBox(self)
        d.setWindowTitle(T("Sobre o {0}").format(sobre.NOME))
        d.setIconPixmap(self.windowIcon().pixmap(64, 64))
        d.setTextFormat(Qt.TextFormat.RichText)
        d.setText(
            f"<h3>{sobre.NOME} {VERSAO}</h3>"
            + "<p>" + T("Cartas, etiquetas, cartões e crachás personalizados a partir de uma base de dados em CSV, "
                        "planilha ODS ou tabela de um documento ODT.") + "</p>"
            + T("<p>Autor: {0} · Licença MIT</p>").format(f"<a href='{sobre.AUTOR_URL}'>{sobre.AUTOR}</a>")
            + f"<p><a href='{sobre.PROJETO_URL}'>" + T("Página do projeto") + "</a></p>")
        lic = d.addButton(T("Licença"), QMessageBox.ButtonRole.ActionRole)
        lic.clicked.connect(self.mostrar_licenca)
        d.addButton(QMessageBox.StandardButton.Close)
        for lb in d.findChildren(QLabel):
            lb.setOpenExternalLinks(True)
        d.exec()

    # ------------------------------------------------------------ aba Dados

    def _aba_dados(self):
        w = QWidget()
        lay = QVBoxLayout(w)

        linha = QHBoxLayout()
        self.ed_base = QLineEdit(readOnly=True, placeholderText=T("Nenhuma base aberta (CSV, ODS ou ODT com tabela)"))
        bt = QPushButton(QIcon.fromTheme("document-open"), T("Abrir base…"))
        bt.clicked.connect(self.abrir_base_dialogo)
        bt_rec = icone("view-refresh", QPushButton(), T("Recarregar"))
        bt_rec.setToolTip(T("Ler o arquivo de novo"))
        bt_rec.clicked.connect(lambda: self.abrir_base(self.caminho_base) if self.caminho_base else None)
        bt_nova = QPushButton(QIcon.fromTheme("document-new"), T("Nova base…"))
        bt_nova.setToolTip(T("Criar uma base de dados vazia, com as colunas que você quiser"))
        bt_nova.clicked.connect(self.nova_base)
        self.bt_salvar_base = QPushButton(QIcon.fromTheme("document-save"), T("Salvar"))
        self.bt_salvar_base.setToolTip(T("Salvar a base em CSV"))
        self.bt_salvar_base.clicked.connect(lambda: self.salvar_base())
        bt_salvar_como = QPushButton(QIcon.fromTheme("document-save-as"), T("Salvar como…"))
        bt_salvar_como.clicked.connect(lambda: self.salvar_base(como=True))
        linha.addWidget(QLabel(T("Base de dados:")))
        linha.addWidget(self.ed_base, 1)
        for b in (bt, bt_nova, self.bt_salvar_base, bt_salvar_como, bt_rec):
            linha.addWidget(b)
        lay.addLayout(linha)

        linha = QHBoxLayout()
        self.cb_tabela = QComboBox(minimumContentsLength=20)
        self.cb_tabela.currentIndexChanged.connect(self._tabela_escolhida)
        self.ck_cabecalho = QCheckBox(T("A primeira linha tem os nomes dos campos"), checked=True)
        self.ck_cabecalho.toggled.connect(self._cabecalho_mudou)
        linha.addWidget(QLabel(T("Tabela / planilha:")))
        linha.addWidget(self.cb_tabela)
        linha.addWidget(self.ck_cabecalho)
        linha.addStretch()
        lay.addLayout(linha)

        linha = QHBoxLayout()
        self.ed_filtro = QLineEdit(placeholderText=T("Filtrar registros (procura em todas as colunas)…"),
                                   clearButtonEnabled=True)
        self.ed_filtro.textChanged.connect(self.filtro.setFilterFixedString)
        linha.addWidget(self.ed_filtro, 1)
        for texto, como in ((T("Marcar visíveis"), True), (T("Desmarcar visíveis"), False), (T("Inverter"), None)):
            b = QPushButton(texto)
            b.clicked.connect(lambda _=False, c=como: self._marcar_visiveis(c))
            linha.addWidget(b)
        lay.addLayout(linha)

        # edição: linhas e colunas
        linha = QHBoxLayout()
        self.botoes_edicao = []
        for icone_, texto, dica, func in (
                ("list-add", T("Adicionar linha"), T("Adicionar uma linha (registro)"), self.adicionar_linha),
                ("list-remove", T("Excluir linhas"), T("Excluir as linhas selecionadas"), self.excluir_linhas),
                ("insert-table-column", T("Adicionar coluna…"), T("Adicionar uma coluna (campo)"), self.adicionar_coluna),
                ("edit-rename", T("Renomear coluna…"), T("Renomear a coluna atual (ou dois cliques no título)"),
                 self.renomear_coluna),
                ("delete-table-column", T("Excluir coluna"), T("Excluir a coluna atual"), self.excluir_coluna)):
            b = QPushButton(QIcon.fromTheme(icone_), texto)
            b.setToolTip(dica)
            b.clicked.connect(func)
            linha.addWidget(b)
            self.botoes_edicao.append(b)
        dica = QLabel(T("Dois cliques editam · Enter: linha de baixo (ou nova) · Shift+Enter: quebra"))
        dica.setToolTip(T("Para editar, dois cliques na célula. Enter vai para a linha de baixo (na última, cria uma nova); Shift+Enter quebra a linha."))
        dica.setStyleSheet("color: gray")
        dica.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        linha.addWidget(dica, 1)
        lay.addLayout(linha)

        self.tabela = QTableView()
        self.tabela.setModel(self.filtro)
        self.tabela.setSortingEnabled(True)
        self.tabela.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela.setAlternatingRowColors(True)
        self.tabela.verticalHeader().hide()
        self.tabela.horizontalHeader().setStretchLastSection(True)
        self.tabela.setItemDelegate(EditorCelula(self.tabela, self._enter_na_celula))
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked
                                    | QAbstractItemView.EditTrigger.EditKeyPressed
                                    | QAbstractItemView.EditTrigger.AnyKeyPressed)
        self.tabela.horizontalHeader().sectionDoubleClicked.connect(
            lambda sec: self.renomear_coluna(sec - 1) if sec > 0 else None)
        self.tabela.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabela.customContextMenuRequested.connect(self._menu_tabela)
        lay.addWidget(self.tabela, 1)

        self.lb_dados = QLabel()
        lay.addWidget(self.lb_dados)
        return w

    def abrir_base_dialogo(self):
        pasta = os.path.dirname(self.caminho_base) or self.cfg.value("pasta_base", os.path.expanduser("~"))
        arq, _ = QFileDialog.getOpenFileName(self, T("Abrir base de dados"), pasta, FILTRO_BASE)
        if arq:
            self.cfg.setValue("pasta_base", os.path.dirname(arq))
            self.abrir_base(arq)

    def abrir_base(self, caminho, tabela=None):
        if not self._pode_descartar_base():
            return False
        try:
            self.tabelas = ler_base(caminho, self.ck_cabecalho.isChecked())
        except (OSError, ErroBase, ValueError) as e:
            QMessageBox.warning(self, T("Mala Direta"), T("Não foi possível ler a base:\n{0}\n\n{1}").format(caminho, e))
            return False
        anterior = tabela if tabela is not None else self.cb_tabela.currentData()
        self.caminho_base = caminho
        self.base_modificada = False
        self._mostrar_caminho_base()
        self.cfg.setValue("base", caminho)
        self.cb_tabela.blockSignals(True)
        self.cb_tabela.clear()
        for t in self.tabelas:
            self.cb_tabela.addItem(T("{0}  ({1} registros)").format(t.nome, len(t.linhas)), t.nome)
        i = self.cb_tabela.findData(anterior)
        self.cb_tabela.setCurrentIndex(max(i, 0))
        self.cb_tabela.blockSignals(False)
        self.cb_tabela.setEnabled(len(self.tabelas) > 1)
        self._tabela_escolhida()
        return True

    # ------------------------------------------------------------ criar e editar a base

    def _mostrar_caminho_base(self):
        if self.caminho_base:
            self.ed_base.setText(curto(self.caminho_base) + (" *" if self.base_modificada else ""))
            self.ed_base.setToolTip(self.caminho_base)
        else:
            self.ed_base.setText(T("(nova base, ainda não salva)") if self.registros.colunas else "")
            self.ed_base.setToolTip("")

    def _base_editada(self):
        if not self.base_modificada:
            self.base_modificada = True
            self._mostrar_caminho_base()
        self._marcacao_mudou()

    def _pode_descartar_base(self):
        if not self.base_modificada:
            return True
        r = QMessageBox.question(self, T("Mala Direta"), T("A base de dados foi alterada. Salvar em CSV?"),
                                 QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
                                 | QMessageBox.StandardButton.Cancel)
        if r == QMessageBox.StandardButton.Save:
            return self.salvar_base()
        if r == QMessageBox.StandardButton.Discard:
            self.base_modificada = False
            return True
        return False

    def nova_base(self):
        if not self._pode_descartar_base():
            return
        texto, ok = QInputDialog.getText(
            self, T("Nova base de dados"),
            T("Nomes das colunas (campos), separados por vírgula:"),
            text=T("Nome, Endereço, Cidade, CEP"))
        if not ok:
            return
        colunas = []
        for c in texto.split(","):
            c = " ".join(c.split())
            if c and c.casefold() not in {x.casefold() for x in colunas}:
                colunas.append(c)
        if not colunas:
            return
        self.tabelas = [Tabela(T("Nova base"), [colunas], True)]
        self.caminho_base = ""
        self.cfg.remove("base")
        self.ck_cabecalho.blockSignals(True)
        self.ck_cabecalho.setChecked(True)
        self.ck_cabecalho.blockSignals(False)
        self.cb_tabela.blockSignals(True)
        self.cb_tabela.clear()
        self.cb_tabela.addItem(T("Nova base"), T("Nova base"))
        self.cb_tabela.blockSignals(False)
        self.cb_tabela.setEnabled(False)
        self._tabela_escolhida()
        self.base_modificada = False
        self.adicionar_linha()

    def salvar_base(self, como=False):
        """Salva a base atual em CSV. Bases ODS/ODT sempre pedem um novo nome (.csv)."""
        if not self.registros.colunas:
            QMessageBox.information(self, T("Mala Direta"), T("Não há base para salvar. Crie uma com “Nova base…”."))
            return False
        self.tabela.setFocus()          # termina a edição de uma célula aberta
        arq = self.caminho_base
        if como or not arq or not arq.lower().endswith((".csv", ".tsv", ".txt")):
            pasta = (os.path.dirname(arq) if arq else self.cfg.value("pasta_base", os.path.expanduser("~")))
            base = os.path.splitext(os.path.basename(arq))[0] if arq else T("base")
            arq, _ = QFileDialog.getSaveFileName(self, T("Salvar base de dados"),
                                                 os.path.join(pasta, base + ".csv"), T("CSV (*.csv)"))
            if not arq:
                return False
            if not arq.lower().endswith((".csv", ".tsv", ".txt")):
                arq += ".csv"
        i = self.cb_tabela.currentIndex()
        delim = self.tabelas[i].delimitador if 0 <= i < len(self.tabelas) and arq == self.caminho_base else None
        try:
            salvar_csv(arq, self.registros.colunas, self.registros.linhas, delim)
        except OSError as e:
            QMessageBox.warning(self, T("Mala Direta"), T("Não foi possível salvar:\n{0}").format(e))
            return False
        if arq != self.caminho_base:
            # a base passa a ser o CSV salvo (com uma única tabela)
            t = self.tabelas[i] if 0 <= i < len(self.tabelas) else Tabela("", [[]], True)
            t.nome = os.path.basename(arq)
            self.tabelas = [t]
            self.cb_tabela.blockSignals(True)
            self.cb_tabela.clear()
            self.cb_tabela.addItem(T("{0}  ({1} registros)").format(t.nome, len(t.linhas)), t.nome)
            self.cb_tabela.blockSignals(False)
            self.cb_tabela.setEnabled(False)
            self.caminho_base = arq
            self.cfg.setValue("base", arq)
            self.cfg.setValue("pasta_base", os.path.dirname(arq))
        self.base_modificada = False
        self._mostrar_caminho_base()
        self._marcacao_mudou()
        self.statusBar().showMessage(T("Base salva em {0}").format(curto(arq)), 5000)
        return True

    def _linha_atual(self):
        ind = self.tabela.currentIndex()
        return self.filtro.mapToSource(ind).row() if ind.isValid() else None

    def _coluna_atual(self):
        ind = self.tabela.currentIndex()
        return ind.column() - 1 if ind.isValid() and ind.column() > 0 else None

    def _enter_na_celula(self):
        """Depois do Enter: desce uma linha; na última, cria uma linha nova."""
        ind = self.tabela.currentIndex()
        if not ind.isValid():
            return
        if ind.row() >= self.filtro.rowCount() - 1:
            self.adicionar_linha()
            return
        abaixo = self.filtro.index(ind.row() + 1, max(ind.column(), 1))
        self.tabela.setCurrentIndex(abaixo)
        self.tabela.edit(abaixo)

    def adicionar_linha(self):
        if not self.registros.colunas:
            self.nova_base()
            return
        if self.ed_filtro.text():
            self.ed_filtro.clear()      # senão a linha nova (vazia) ficaria escondida pelo filtro
        r = self.registros.inserir_linha()
        ind = self.filtro.mapFromSource(self.registros.index(r, 1))
        if ind.isValid():
            self.tabela.scrollTo(ind)
            self.tabela.setCurrentIndex(ind)
            self.tabela.edit(ind)

    def excluir_linhas(self):
        linhas = sorted({self.filtro.mapToSource(i).row() for i in self.tabela.selectionModel().selectedRows()})
        if not linhas:
            r = self._linha_atual()
            linhas = [r] if r is not None else []
        if not linhas:
            return
        if len(linhas) > 1 and QMessageBox.question(
                self, T("Mala Direta"), T("Excluir {0} linhas?").format(len(linhas))) != QMessageBox.StandardButton.Yes:
            return
        self.registros.remover_linhas(linhas)

    def _nome_coluna(self, titulo, atual="", ignorar=None):
        nome, ok = QInputDialog.getText(self, titulo, T("Nome da coluna:"), text=atual)
        nome = " ".join(nome.split())
        if not ok or not nome:
            return None
        if any(c.casefold() == nome.casefold() for i, c in enumerate(self.registros.colunas) if i != ignorar):
            QMessageBox.information(self, T("Mala Direta"), T("Já existe uma coluna chamada “{0}”.").format(nome))
            return None
        return nome

    def adicionar_coluna(self):
        if not self.registros.colunas:
            self.nova_base()
            return
        nome = self._nome_coluna(T("Adicionar coluna"))
        if nome:
            c = self._coluna_atual()
            self.registros.inserir_coluna(nome, None if c is None else c + 1)
            self.tabela.resizeColumnsToContents()

    def renomear_coluna(self, c=None):
        c = self._coluna_atual() if c is None or c is False else c
        if c is None or not (0 <= c < len(self.registros.colunas)):
            QMessageBox.information(self, T("Mala Direta"), T("Clique numa célula da coluna que quer mudar."))
            return
        nome = self._nome_coluna(T("Renomear coluna"), self.registros.colunas[c], ignorar=c)
        if nome and nome != self.registros.colunas[c]:
            self.registros.renomear_coluna(c, nome)

    def excluir_coluna(self, c=None):
        c = self._coluna_atual() if c is None or c is False else c
        if c is None or not (0 <= c < len(self.registros.colunas)):
            QMessageBox.information(self, T("Mala Direta"), T("Clique numa célula da coluna que quer mudar."))
            return
        if len(self.registros.colunas) == 1:
            QMessageBox.information(self, T("Mala Direta"), T("A base precisa de pelo menos uma coluna."))
            return
        if QMessageBox.question(self, T("Mala Direta"),
                                T("Excluir a coluna “{0}” e todos os seus dados?").format(self.registros.colunas[c])
                                ) == QMessageBox.StandardButton.Yes:
            self.registros.remover_coluna(c)

    def _tabela_escolhida(self):
        i = self.cb_tabela.currentIndex()
        if not (0 <= i < len(self.tabelas)):
            self.registros.definir([], [])
        else:
            t = self.tabelas[i]
            self.registros.definir(t.colunas, t.linhas)
            self.cfg.setValue("tabela", t.nome)
        self.tabela.resizeColumnsToContents()
        for c in range(1, self.registros.columnCount()):
            if self.tabela.columnWidth(c) > 300:
                self.tabela.setColumnWidth(c, 300)
        self._campos_mudaram()

    def _cabecalho_mudou(self, sim):
        if self.base_modificada:
            QMessageBox.information(self, T("Mala Direta"),
                                    T("Salve as alterações da base antes de mudar esta opção."))
            self.ck_cabecalho.blockSignals(True)
            self.ck_cabecalho.setChecked(not sim)
            self.ck_cabecalho.blockSignals(False)
            return
        for t in self.tabelas:
            t.definir_cabecalho(sim)
        self.cb_tabela.blockSignals(True)
        for i, t in enumerate(self.tabelas):
            self.cb_tabela.setItemText(i, T("{0}  ({1} registros)").format(t.nome, len(t.linhas)))
        self.cb_tabela.blockSignals(False)
        self._tabela_escolhida()

    def _marcar_visiveis(self, como):
        linhas = [self.filtro.mapToSource(self.filtro.index(r, 0)).row()
                  for r in range(self.filtro.rowCount())]
        self.registros.marcar(linhas, como)

    def _marcacao_mudou(self):
        total = len(self.registros.linhas)
        sel = sum(self.registros.marcados)
        texto = (T("{0} registros, {1} marcados para a mala direta.").format(total, sel)
                 if total or self.registros.colunas
                 else T("Abra uma base de dados (CSV, planilha ODS ou documento ODT com uma tabela) ou crie uma nova."))
        if self.base_modificada:
            texto += "  " + T("— alterações não salvas")
        self.lb_dados.setText(texto)
        if hasattr(self, "lb_resumo"):
            self._atualizar_resumo()

    def _menu_tabela(self, pos):
        ind = self.tabela.indexAt(pos)
        m = QMenu(self)
        if ind.isValid():
            m.addAction(QIcon.fromTheme("document-preview"), T("Ver na prévia"), lambda: self._ver_registro(ind))
            m.addSeparator()
        m.addAction(QIcon.fromTheme("list-add"), T("Adicionar linha"), self.adicionar_linha)
        if self.tabela.selectionModel().selectedRows():
            m.addAction(QIcon.fromTheme("list-remove"), T("Excluir as linhas selecionadas"), self.excluir_linhas)
        m.addSeparator()
        m.addAction(QIcon.fromTheme("insert-table-column"), T("Adicionar coluna…"), self.adicionar_coluna)
        if ind.isValid() and ind.column() > 0:
            c = ind.column() - 1
            m.addAction(QIcon.fromTheme("edit-rename"), T("Renomear coluna…"), lambda: self.renomear_coluna(c))
            m.addAction(QIcon.fromTheme("delete-table-column"), T("Excluir coluna"), lambda: self.excluir_coluna(c))
        m.exec(self.tabela.viewport().mapToGlobal(pos))

    def _ver_registro(self, ind):
        r = self.filtro.mapToSource(ind).row()
        sel = [i for i, m in enumerate(self.registros.marcados) if m]
        if r in sel:
            if self.varias():
                pos = self.aba_pagina.pular() + sel.index(r) * self.aba_pagina.copias()
                self.sp_registro.setValue(pos // max(self.aba_pagina.lay.por_pagina, 1) + 1)
            else:
                self.sp_registro.setValue(sel.index(r) + 1)
            self.abas.setCurrentIndex(3)

    # ------------------------------------------------------------ aba Modelo

    def _aba_modelo(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        linha = QHBoxLayout()
        self.rb_editor = QRadioButton(T("Escrever o modelo aqui (editor interno)"))
        self.rb_odt = QRadioButton(T("Usar um documento ODT do LibreOffice Writer como modelo"))
        self.grupo_modo = QButtonGroup(self)
        self.grupo_modo.addButton(self.rb_editor, 0)
        self.grupo_modo.addButton(self.rb_odt, 1)
        self.rb_editor.setChecked(True)
        linha.addWidget(self.rb_editor)
        linha.addWidget(self.rb_odt)
        linha.addStretch()
        lay.addLayout(linha)

        self.pilha_modelo = QStackedWidget()
        self.pilha_modelo.addWidget(self._pagina_editor())
        self.pilha_modelo.addWidget(self._pagina_odt())
        self.grupo_modo.idToggled.connect(self._modo_mudou)
        lay.addWidget(self.pilha_modelo, 1)
        return w

    def _pagina_editor(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        self.texto = QTextEdit()
        self.texto.setAcceptRichText(True)
        self.texto.document().setDocumentMargin(24)
        self.realce = RealceCampos(self.texto.document())

        barra = QToolBar()
        barra.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)

        def acao(icone, texto, func, atalho=None, marcavel=False):
            a = QAction(QIcon.fromTheme(icone), texto, self)
            a.setToolTip(texto)
            if atalho:
                a.setShortcut(atalho)
            a.setCheckable(marcavel)
            a.triggered.connect(func)
            barra.addAction(a)
            return a

        acao("document-new", T("Novo modelo"), self.novo_modelo_editor)
        acao("document-open", T("Abrir modelo (HTML)…"), self.abrir_modelo_editor_dialogo)
        acao("document-save", T("Salvar modelo"), self.salvar_modelo_editor, QKeySequence.StandardKey.Save)
        acao("document-save-as", T("Salvar modelo como…"), lambda: self.salvar_modelo_editor(como=True))
        barra.addSeparator()
        acao("edit-undo", T("Desfazer"), self.texto.undo)
        acao("edit-redo", T("Refazer"), self.texto.redo)
        barra.addSeparator()
        self.cb_fonte = QFontComboBox()
        self.cb_fonte.currentFontChanged.connect(lambda f: self._formatar(lambda fmt: fmt.setFontFamilies([f.family()])))
        barra.addWidget(self.cb_fonte)
        self.sp_tamanho = QSpinBox(minimum=6, maximum=96, value=12, suffix=" pt")
        self.sp_tamanho.valueChanged.connect(lambda v: self._formatar(lambda fmt: fmt.setFontPointSize(v)))
        barra.addWidget(self.sp_tamanho)
        self.a_negrito = acao("format-text-bold", T("Negrito"), lambda s: self._formatar(
            lambda fmt: fmt.setFontWeight(QFont.Weight.Bold if s else QFont.Weight.Normal)),
            QKeySequence.StandardKey.Bold, True)
        self.a_italico = acao("format-text-italic", T("Itálico"), lambda s: self._formatar(
            lambda fmt: fmt.setFontItalic(s)), QKeySequence.StandardKey.Italic, True)
        self.a_sublinhado = acao("format-text-underline", T("Sublinhado"), lambda s: self._formatar(
            lambda fmt: fmt.setFontUnderline(s)), QKeySequence.StandardKey.Underline, True)
        acao("format-text-color", T("Cor do texto…"), self._cor)
        barra.addSeparator()
        for icone, texto, al in (("format-justify-left", T("Alinhar à esquerda"), Qt.AlignmentFlag.AlignLeft),
                                 ("format-justify-center", T("Centralizar"), Qt.AlignmentFlag.AlignHCenter),
                                 ("format-justify-right", T("Alinhar à direita"), Qt.AlignmentFlag.AlignRight),
                                 ("format-justify-fill", T("Justificar"), Qt.AlignmentFlag.AlignJustify)):
            acao(icone, texto, lambda _=False, a=al: self.texto.setAlignment(a))
        self.texto.currentCharFormatChanged.connect(self._formato_atual)
        lay.addWidget(barra)

        div = QSplitter()
        div.addWidget(self.texto)
        lado = QWidget()
        ll = QVBoxLayout(lado)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.addWidget(QLabel(T("<b>Campos da base</b>")))
        self.lista_campos_editor = QListWidget()
        self.lista_campos_editor.setToolTip(T("Dois cliques para inserir o campo no texto"))
        self.lista_campos_editor.itemDoubleClicked.connect(self._inserir_campo)
        ll.addWidget(self.lista_campos_editor, 1)
        bt = QPushButton(QIcon.fromTheme("list-add"), T("Inserir campo"))
        bt.clicked.connect(lambda: self._inserir_campo(self.lista_campos_editor.currentItem()))
        ll.addWidget(bt)
        dica = QLabel(T("Digite o nome do campo entre « e » ou entre {{ e }}. Em amarelo: campo que existe na base; "
                      "em vermelho: campo que a base não tem."))
        dica.setWordWrap(True)
        ll.addWidget(dica)
        div.addWidget(lado)
        div.setStretchFactor(0, 4)
        div.setStretchFactor(1, 1)
        lay.addWidget(div, 1)
        self.lb_largura = QLabel()
        self.lb_largura.setStyleSheet("color: #1a5fb4")
        self.lb_largura.hide()
        lay.addWidget(self.lb_largura)
        self.lb_modelo_editor = QLabel()
        lay.addWidget(self.lb_modelo_editor)
        self.texto.document().modificationChanged.connect(lambda _: self._titulo_editor())
        return w

    def _formatar(self, func):
        fmt = QTextCharFormat()
        func(fmt)
        self.texto.mergeCurrentCharFormat(fmt)
        self.texto.setFocus()

    def _formato_atual(self, fmt):
        for w in (self.cb_fonte, self.sp_tamanho):
            w.blockSignals(True)
        fams = fmt.fontFamilies()
        if fams:
            self.cb_fonte.setCurrentFont(QFont(fams[0]))
        if fmt.fontPointSize() > 0:
            self.sp_tamanho.setValue(round(fmt.fontPointSize()))
        for w in (self.cb_fonte, self.sp_tamanho):
            w.blockSignals(False)
        for a, v in ((self.a_negrito, fmt.fontWeight() >= QFont.Weight.Bold),
                     (self.a_italico, fmt.fontItalic()), (self.a_sublinhado, fmt.fontUnderline())):
            a.blockSignals(True)
            a.setChecked(v)
            a.blockSignals(False)

    def _cor(self):
        cor = QColorDialog.getColor(self.texto.textColor(), self, T("Cor do texto"))
        if cor.isValid():
            self._formatar(lambda fmt: fmt.setForeground(cor))

    def _inserir_campo(self, item):
        if item is None:
            return
        self.texto.insertPlainText(f"«{item.data(Qt.ItemDataRole.UserRole)}»")
        self.texto.setFocus()

    def _titulo_editor(self):
        nome = curto(self.caminho_modelo_editor) if self.caminho_modelo_editor else T("(modelo não salvo)")
        mod = T(" — modificado") if self.texto.document().isModified() else ""
        self.lb_modelo_editor.setText(T("Modelo: {0}{1}").format(nome, mod))

    def novo_modelo_editor(self):
        if not self._pode_descartar_editor():
            return
        self.texto.setHtml(MODELO_INICIAL)
        self.caminho_modelo_editor = ""
        self.texto.document().setModified(False)
        self._titulo_editor()

    def abrir_modelo_editor_dialogo(self):
        if not self._pode_descartar_editor():
            return
        pasta = os.path.dirname(self.caminho_modelo_editor) or self.cfg.value("pasta_modelo", os.path.expanduser("~"))
        arq, _ = QFileDialog.getOpenFileName(self, T("Abrir modelo"), pasta,
                                             T("Modelo (*.html *.htm *.txt);;Todos os arquivos (*)"))
        if arq:
            self.abrir_modelo_editor(arq)

    def abrir_modelo_editor(self, arq):
        try:
            with open(arq, encoding="utf-8", errors="replace") as f:
                conteudo = f.read()
        except OSError as e:
            QMessageBox.warning(self, T("Mala Direta"), T("Não foi possível abrir o modelo:\n{0}").format(e))
            return
        if arq.lower().endswith(".txt"):
            self.texto.setPlainText(conteudo)
        else:
            self.texto.setHtml(conteudo)
        self.caminho_modelo_editor = arq
        self.cfg.setValue("modelo_editor", arq)
        self.cfg.setValue("pasta_modelo", os.path.dirname(arq))
        self.texto.document().setModified(False)
        self._titulo_editor()
        self._campos_mudaram()

    def salvar_modelo_editor(self, como=False):
        arq = self.caminho_modelo_editor
        if como or not arq or not arq.lower().endswith((".html", ".htm")):
            pasta = os.path.dirname(arq) or self.cfg.value("pasta_modelo", os.path.expanduser("~"))
            arq, _ = QFileDialog.getSaveFileName(self, T("Salvar modelo"), os.path.join(pasta, T("modelo.html")),
                                                 T("Modelo HTML (*.html)"))
            if not arq:
                return False
            if not arq.lower().endswith((".html", ".htm")):
                arq += ".html"
        try:
            editor.salvar_html(self.texto.document(), arq)
        except OSError as e:
            QMessageBox.warning(self, T("Mala Direta"), T("Não foi possível salvar:\n{0}").format(e))
            return False
        self.caminho_modelo_editor = arq
        self.cfg.setValue("modelo_editor", arq)
        self.cfg.setValue("pasta_modelo", os.path.dirname(arq))
        self.texto.document().setModified(False)
        self._titulo_editor()
        return True

    def _pode_descartar_editor(self):
        if not self.texto.document().isModified():
            return True
        r = QMessageBox.question(self, T("Mala Direta"), T("O modelo do editor foi modificado. Salvar?"),
                                 QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
                                 | QMessageBox.StandardButton.Cancel)
        if r == QMessageBox.StandardButton.Save:
            return self.salvar_modelo_editor()
        return r == QMessageBox.StandardButton.Discard

    def _pagina_odt(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        linha = QHBoxLayout()
        self.ed_modelo_odt = QLineEdit(readOnly=True, placeholderText=T("Nenhum modelo ODT aberto"))
        bt = QPushButton(QIcon.fromTheme("document-open"), T("Abrir modelo ODT…"))
        bt.clicked.connect(self.abrir_modelo_odt_dialogo)
        bt_lo = QPushButton(QIcon.fromTheme("libreoffice-writer", QIcon.fromTheme("document-edit")),
                            T("Editar no LibreOffice"))
        bt_lo.clicked.connect(lambda: self.modelo_odt and QDesktopServices.openUrl(
            QUrl.fromLocalFile(self.modelo_odt.caminho)))
        bt_rec = QPushButton(QIcon.fromTheme("view-refresh"), T("Recarregar"))
        bt_rec.setToolTip(T("Ler o modelo de novo depois de salvar no LibreOffice"))
        bt_rec.clicked.connect(lambda: self.modelo_odt and self.abrir_modelo_odt(self.modelo_odt.caminho))
        linha.addWidget(QLabel(T("Modelo:")))
        linha.addWidget(self.ed_modelo_odt, 1)
        for b in (bt, bt_lo, bt_rec):
            linha.addWidget(b)
        lay.addLayout(linha)

        ajuda = QLabel(
            T("No LibreOffice Writer, escreva os campos no documento como <b>«Nome»</b> ou "
            "<b>{{Nome}}</b>, usando o mesmo nome da coluna da base (maiúsculas e minúsculas tanto faz). "
            "A formatação do documento (fontes, cabeçalho, rodapé, imagens, tabelas) é mantida. "
            "Também valem os campos de mala direta do próprio LibreOffice (Inserir ▸ Campo ▸ Banco de dados)."))
        ajuda.setWordWrap(True)
        lay.addWidget(ajuda)

        div = QSplitter()
        caixa = QGroupBox(T("Campos da base"))
        cl = QVBoxLayout(caixa)
        self.lista_campos_odt = QListWidget()
        self.lista_campos_odt.itemDoubleClicked.connect(self._copiar_campo)
        cl.addWidget(self.lista_campos_odt)
        bt = QPushButton(QIcon.fromTheme("edit-copy"), T("Copiar «campo» para colar no Writer"))
        bt.clicked.connect(lambda: self._copiar_campo(self.lista_campos_odt.currentItem()))
        cl.addWidget(bt)
        div.addWidget(caixa)
        caixa = QGroupBox(T("Campos usados no modelo"))
        cl = QVBoxLayout(caixa)
        self.lista_campos_modelo = QListWidget()
        cl.addWidget(self.lista_campos_modelo)
        div.addWidget(caixa)
        lay.addWidget(div, 1)
        return w

    def _copiar_campo(self, item):
        if item is None:
            return
        texto = f"«{item.data(Qt.ItemDataRole.UserRole)}»"
        QGuiApplication.clipboard().setText(texto)
        self.statusBar().showMessage(T("{0} copiado — cole no LibreOffice com Ctrl+V").format(texto), 4000)

    def abrir_modelo_odt_dialogo(self):
        pasta = (os.path.dirname(self.modelo_odt.caminho) if self.modelo_odt
                 else self.cfg.value("pasta_modelo", os.path.expanduser("~")))
        arq, _ = QFileDialog.getOpenFileName(self, T("Abrir modelo ODT"), pasta,
                                             T("Documento ODT (*.odt *.ott);;Todos os arquivos (*)"))
        if arq:
            self.cfg.setValue("pasta_modelo", os.path.dirname(arq))
            self.abrir_modelo_odt(arq)

    def abrir_modelo_odt(self, arq):
        try:
            m = ModeloODT(arq)
            m.campos()
        except (ErroModelo, OSError, ValueError) as e:
            QMessageBox.warning(self, T("Mala Direta"), T("Não foi possível abrir o modelo:\n{0}\n\n{1}").format(arq, e))
            return False
        self.modelo_odt = m
        self.ed_modelo_odt.setText(curto(arq))
        self.ed_modelo_odt.setToolTip(arq)
        self.cfg.setValue("modelo_odt", arq)
        self._campos_mudaram()
        return True

    def _modo_mudou(self, ident, marcado):
        if not marcado:
            return
        self.pilha_modelo.setCurrentIndex(ident)
        self.cfg.setValue("modo", ident)
        self._atualizar_formatos()
        self._campos_mudaram()

    def modo_odt(self):
        return self.rb_odt.isChecked()

    def _campos_mudaram(self):
        """Base ou modelo mudou: atualiza listas de campos, realce e avisos."""
        colunas = self.registros.colunas
        conhecidos = {chave(c) for c in colunas} | {"#"}
        for lista in (self.lista_campos_editor, self.lista_campos_odt):
            lista.clear()
            for c in colunas + ["#"]:
                it = QListWidgetItem(f"«{c}»" + (T("   (número do registro)") if c == "#" else ""))
                it.setData(Qt.ItemDataRole.UserRole, c)
                lista.addItem(it)
        self.realce.conhecidos = conhecidos if colunas else None
        self.realce.rehighlight()
        self.lista_campos_modelo.clear()
        if self.modelo_odt:
            for c in self.modelo_odt.campos():
                ok = not colunas or chave(c) in conhecidos
                it = QListWidgetItem(QIcon.fromTheme("dialog-ok-apply" if ok else "dialog-warning"),
                                     f"«{c}»" + ("" if ok else T("   — não existe na base")))
                self.lista_campos_modelo.addItem(it)
        if hasattr(self, "lb_resumo"):
            self._atualizar_resumo()

    # ------------------------------------------------------------ aba Prévia

    def _aba_previa(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        linha = QHBoxLayout()
        self.bt_ant = icone("go-previous", QPushButton(), "◀")
        self.bt_prox = icone("go-next", QPushButton(), "▶")
        self.sp_registro = QSpinBox(minimum=1, maximum=1)
        self.lb_registro = QLabel()
        self.bt_ant.clicked.connect(lambda: self.sp_registro.setValue(self.sp_registro.value() - 1))
        self.bt_prox.clicked.connect(lambda: self.sp_registro.setValue(self.sp_registro.value() + 1))
        self.sp_registro.valueChanged.connect(lambda _: self.atualizar_previa())
        self.bt_previa_lo = QPushButton(QIcon.fromTheme("document-preview"), T("Ver este registro no LibreOffice"))
        self.bt_previa_lo.clicked.connect(self._previa_libreoffice)
        self.lb_qual = QLabel(T("Registro:"))
        linha.addWidget(self.lb_qual)
        for x in (self.bt_ant, self.sp_registro, self.bt_prox, self.lb_registro):
            linha.addWidget(x)
        linha.addStretch()
        linha.addWidget(self.bt_previa_lo)
        lay.addLayout(linha)
        self.lb_faltando = QLabel()
        self.lb_faltando.setStyleSheet("color: #b00020")
        self.lb_faltando.setWordWrap(True)
        lay.addWidget(self.lb_faltando)
        self.pilha_previa = QStackedWidget()
        self.previa = QTextBrowser()
        self.pilha_previa.addWidget(self.previa)
        self.rolagem_folha = QScrollArea()
        self.rolagem_folha.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.rolagem_folha.setStyleSheet("QScrollArea { background: #808080; }")
        self.img_folha = QLabel()
        self.img_folha.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.rolagem_folha.setWidget(self.img_folha)
        self.rolagem_folha.setWidgetResizable(True)
        self.pilha_previa.addWidget(self.rolagem_folha)
        lay.addWidget(self.pilha_previa, 1)
        return w

    def _aba_mudou(self, i):
        if i == 3:
            self.atualizar_previa()
        elif i == 4:
            self._atualizar_resumo()

    def varias(self):
        return self.aba_pagina.varias()

    def _pagina_mudou(self):
        self._atualizar_formatos()
        self._largura_editor()
        if hasattr(self, "lb_resumo"):
            self._atualizar_resumo()

    def _largura_editor(self):
        """No modo etiquetas, o editor mostra o texto na largura útil da etiqueta."""
        if self.varias():
            lay = self.aba_pagina.lay
            tela = QGuiApplication.primaryScreen()
            dpi = tela.logicalDotsPerInch() if tela else 96.0
            larg = max(lay.etq_l - 2 * lay.recuo, 5) * dpi / 25.4
            self.texto.setLineWrapMode(QTextEdit.LineWrapMode.FixedPixelWidth)
            self.texto.setLineWrapColumnOrWidth(int(larg))
            self.lb_largura.setText(T("Modo etiquetas: o texto acima tem a largura útil da etiqueta ({0:g} mm); "
                                      "ele é o conteúdo de UMA etiqueta.").format(lay.etq_l - 2 * lay.recuo))
            self.lb_largura.show()
        else:
            self.texto.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
            self.lb_largura.hide()

    def registros_para_gerar(self):
        """Registros marcados; sem base aberta, um registro vazio (cópias iguais)."""
        if not self.registros.linhas:
            return [Registro([], [], 1)]
        return self.registros.registros()

    def paginas(self, regs=None):
        lay = self.aba_pagina.lay
        return distribuir(self.registros_para_gerar() if regs is None else regs, lay.por_pagina,
                          self.aba_pagina.pular(), self.aba_pagina.copias())

    def _docs_da_pagina(self, pagina, faltando):
        docs = []
        for reg in pagina:
            if reg is None:
                docs.append(None)
            elif self.modo_odt():
                d = QTextDocument()
                d.setPlainText("\n".join(self.modelo_odt.texto(reg)))
                self.modelo_odt.mesclar(reg, faltando)
                docs.append(d)
            else:
                docs.append(editor.mesclar(self.texto.document(), reg, faltando))
        return docs

    def atualizar_previa(self):
        if self.varias():
            self._previa_folha()
            return
        self.pilha_previa.setCurrentIndex(0)
        self.lb_qual.setText(T("Registro:"))
        self.bt_previa_lo.setText(T("Ver este registro no LibreOffice"))
        regs = self.registros.registros()
        n = len(regs)
        self.sp_registro.setMaximum(max(n, 1))
        self.sp_registro.setEnabled(n > 0)
        k = self.sp_registro.value()
        self.bt_ant.setEnabled(k > 1)
        self.bt_prox.setEnabled(k < n)
        self.bt_previa_lo.setVisible(self.modo_odt())
        self.bt_previa_lo.setEnabled(bool(n and self.modelo_odt and soffice()))
        faltando = set()
        if not n:
            self.lb_registro.setText(T("nenhum registro marcado"))
            reg = Registro([], [], 1)
        else:
            reg = regs[k - 1]
            self.lb_registro.setText(T("de {0} marcados (linha {1} da base)").format(n, reg.numero))
        if self.modo_odt():
            if not self.modelo_odt:
                self.previa.setHtml(T("<p><i>Abra um modelo ODT na aba Modelo.</i></p>"))
            else:
                try:
                    pars = self.modelo_odt.texto(reg)
                    self.modelo_odt.mesclar(reg, faltando)
                except Exception as e:  # noqa: BLE001
                    pars = [T("Erro: {0}").format(e)]
                corpo = "".join(f"<p>{html.escape(p).replace(chr(10), '<br>') or '&nbsp;'}</p>" for p in pars)
                self.previa.setHtml(T("<p style='color:gray'><i>Prévia só do texto — o documento final "
                                    "mantém a formatação do modelo.</i></p><hr>") + corpo)
        else:
            doc = editor.mesclar(self.texto.document(), reg, faltando)
            doc.setDocumentMargin(24)
            self.previa.setDocument(doc)
        if faltando and n:
            self.lb_faltando.setText(T("Campos do modelo que não existem na base (ficam como estão): ")
                                     + ", ".join(f"«{c}»" for c in sorted(faltando)))
        else:
            self.lb_faltando.setText("")

    def _previa_folha(self):
        self.pilha_previa.setCurrentIndex(1)
        self.lb_qual.setText(T("Folha:"))
        self.bt_previa_lo.setText(T("Ver as folhas no LibreOffice"))
        lay = self.aba_pagina.lay
        if lay.problemas() and lay.por_pagina <= 0:
            self.img_folha.setText(T("Layout inválido — confira a aba Página."))
            return
        paginas = self.paginas() if self.registros_para_gerar() else []
        n = len(paginas)
        self.sp_registro.setMaximum(max(n, 1))
        self.sp_registro.setEnabled(n > 0)
        k = min(self.sp_registro.value(), max(n, 1))
        self.bt_ant.setEnabled(k > 1)
        self.bt_prox.setEnabled(k < n)
        self.bt_previa_lo.setVisible(self.modo_odt())
        self.bt_previa_lo.setEnabled(bool(n and self.modelo_odt and soffice()))
        faltando = set()
        if not n:
            self.lb_registro.setText(T("nenhum registro marcado"))
            self.img_folha.setPixmap(QPixmap())
            self.lb_faltando.setText("")
            return
        sem_base = "" if self.registros.linhas else T(" — sem base aberta: cópias iguais")
        self.lb_registro.setText(T("de {0} ({1} por folha){2}").format(n, lay.por_pagina, sem_base))
        if self.modo_odt() and not self.modelo_odt:
            self.img_folha.setText(T("Abra um modelo ODT na aba Modelo."))
            return
        docs = self._docs_da_pagina(paginas[k - 1], faltando)
        largura = max(min(self.rolagem_folha.viewport().width() - 30, 900), 400)
        self.img_folha.setPixmap(QPixmap.fromImage(editor.imagem_pagina(lay, docs, largura)))
        avisos = []
        if self.modo_odt():
            avisos.append(T("Prévia aproximada (só o texto); o resultado usa a formatação do modelo ODT."))
        if faltando and self.registros.linhas:
            avisos.append(T("Campos que não existem na base: ") + ", ".join(f"«{c}»" for c in sorted(faltando)))
        self.lb_faltando.setText("  ".join(avisos))

    def _previa_libreoffice(self):
        if self.varias():
            if not self.modelo_odt:
                return
            pasta = tempfile.mkdtemp(prefix="maladireta-previa-")
            arq = os.path.join(pasta, "previa-folhas.odt")
            try:
                gerar_etiquetas(self.modelo_odt, arq, self.paginas(), self.aba_pagina.lay, set())
            except ErroModelo as e:
                QMessageBox.warning(self, T("Mala Direta"), str(e))
                return
            subprocess.Popen([soffice(), "--view", arq], start_new_session=True)
            return
        regs = self.registros.registros()
        if not regs or not self.modelo_odt:
            return
        reg = regs[self.sp_registro.value() - 1]
        pasta = tempfile.mkdtemp(prefix="maladireta-previa-")
        arq = os.path.join(pasta, f"previa-registro-{reg.numero}.odt")
        self.modelo_odt.gerar(arq, reg, set())
        subprocess.Popen([soffice(), "--view", arq], start_new_session=True)

    # ------------------------------------------------------------ aba Gerar

    def _aba_gerar(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        self.lb_resumo = QLabel()
        self.lb_resumo.setWordWrap(True)
        lay.addWidget(self.lb_resumo)

        form = QFormLayout()
        self.cb_formato = QComboBox()
        self.cb_formato.currentIndexChanged.connect(lambda _: self.cfg.setValue("formato", self.cb_formato.currentData()))
        form.addRow(T("Formato:"), self.cb_formato)

        self.rb_unico = QRadioButton(T("Um arquivo só, com todos os registros (um por página)"))
        self.rb_separados = QRadioButton(T("Um arquivo para cada registro"))
        self.rb_unico.setChecked(True)
        caixa = QWidget()
        cl = QVBoxLayout(caixa)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.addWidget(self.rb_unico)
        cl.addWidget(self.rb_separados)
        form.addRow(T("Saída:"), caixa)

        self.ed_nome_unico = QLineEdit(T("mala-direta"))
        form.addRow(T("Nome do arquivo:"), self.ed_nome_unico)
        self.ed_nome_padrao = QLineEdit(T("«#» - «Nome»"))
        self.ed_nome_padrao.setToolTip(T("Pode usar campos da base; «#» é o número do registro."))
        form.addRow(T("Nome de cada arquivo:"), self.ed_nome_padrao)
        self.rb_unico.toggled.connect(self._saida_mudou)

        linha = QHBoxLayout()
        self.ed_pasta = QLineEdit()
        bt = QPushButton(QIcon.fromTheme("folder-open"), T("Escolher…"))
        bt.clicked.connect(self._escolher_pasta)
        linha.addWidget(self.ed_pasta, 1)
        linha.addWidget(bt)
        form.addRow(T("Pasta de destino:"), linha)
        self.ck_abrir = QCheckBox(T("Abrir o resultado ao terminar"), checked=True)
        form.addRow("", self.ck_abrir)
        lay.addLayout(form)

        linha = QHBoxLayout()
        self.bt_gerar = QPushButton(QIcon.fromTheme("document-export"), T("Gerar mala direta"))
        self.bt_gerar.setDefault(True)
        self.bt_gerar.clicked.connect(self.gerar)
        self.bt_imprimir = QPushButton(QIcon.fromTheme("document-print"), T("Imprimir…"))
        self.bt_imprimir.clicked.connect(self.imprimir)
        linha.addWidget(self.bt_gerar)
        linha.addWidget(self.bt_imprimir)
        linha.addStretch()
        lay.addLayout(linha)
        self.progresso = QProgressBar()
        self.progresso.hide()
        lay.addWidget(self.progresso)
        self.log = QPlainTextEdit(readOnly=True)
        lay.addWidget(self.log, 1)
        self._saida_mudou()
        return w

    def _saida_mudou(self):
        unico = self.rb_unico.isChecked()
        self.ed_nome_unico.setEnabled(unico)
        self.ed_nome_padrao.setEnabled(not unico)

    def _pasta_saida(self):
        return os.path.expanduser(self.ed_pasta.text().strip()) if self.ed_pasta.text().strip() else ""

    def _escolher_pasta(self):
        d = QFileDialog.getExistingDirectory(self, T("Pasta de destino"), self._pasta_saida() or os.path.expanduser("~"))
        if d:
            self.ed_pasta.setText(curto(d))

    def _atualizar_formatos(self):
        atual = self.cb_formato.currentData() or self.cfg.value("formato", "pdf")
        self.cb_formato.blockSignals(True)
        self.cb_formato.clear()
        self.cb_formato.addItem(QIcon.fromTheme("application-pdf"), "PDF", "pdf")
        self.cb_formato.addItem(QIcon.fromTheme("application-vnd.oasis.opendocument.text"),
                                T("Documento ODT (LibreOffice)"), "odt")
        if not self.modo_odt() and not self.varias():
            self.cb_formato.addItem(QIcon.fromTheme("text-html"), "HTML", "html")
        i = self.cb_formato.findData(atual)
        self.cb_formato.setCurrentIndex(max(i, 0))
        self.cb_formato.blockSignals(False)
        self.bt_imprimir.setEnabled(not self.modo_odt())
        if self.varias():
            self.rb_unico.setChecked(True)
            self.rb_unico.setText(T("Um arquivo só, com todas as folhas"))
        else:
            self.rb_unico.setText(T("Um arquivo só, com todos os registros (um por página)"))
        self.rb_separados.setEnabled(not self.varias())
        self.bt_imprimir.setToolTip("" if not self.modo_odt() else
                                    T("Com modelo ODT, gere o PDF e imprima por ele."))

    def _atualizar_resumo(self):
        n = sum(self.registros.marcados)
        if self.modo_odt():
            modelo = curto(self.modelo_odt.caminho) if self.modelo_odt else T("nenhum (abra na aba Modelo)")
        else:
            modelo = T("editor interno") + (f" ({curto(self.caminho_modelo_editor)})" if self.caminho_modelo_editor else "")
        if self.varias():
            lay = self.aba_pagina.lay
            folhas = len(self.paginas()) if lay.por_pagina > 0 else 0
            extra = T("<br>Vários por página: {0} — {1} por folha, {2} folha(s), começando na etiqueta {3}, "
                      "{4} cópia(s) de cada").format(lay.nome, lay.por_pagina, folhas,
                                                    self.aba_pagina.pular() + 1, self.aba_pagina.copias())
            if not self.registros.linhas:
                n = 0
                extra += T(" (sem base aberta: etiquetas iguais)")
        else:
            extra = ""
        self.lb_resumo.setText(T("<b>{0}</b> registro(s) marcado(s) · base: {1}<br>Modelo: {2}{3}").format(
            n, html.escape(curto(self.caminho_base) if self.caminho_base else T("nenhuma")), html.escape(modelo),
            html.escape(extra).replace("&lt;br&gt;", "<br>")))

    def _pronto(self):
        if not self.registros_para_gerar():
            QMessageBox.information(self, T("Mala Direta"), T("Nenhum registro marcado na aba Dados."))
            return False
        if not self.registros.linhas and not self.varias():
            QMessageBox.information(self, T("Mala Direta"), T("Abra a base de dados na aba Dados."))
            return False
        if self.varias() and self.aba_pagina.lay.por_pagina <= 0:
            QMessageBox.information(self, T("Mala Direta"), T("Confira o layout na aba Página."))
            return False
        if self.modo_odt() and not self.modelo_odt:
            QMessageBox.information(self, T("Mala Direta"), T("Abra o modelo ODT na aba Modelo."))
            return False
        return True

    def gerar(self):
        if not self._pronto():
            return
        pasta = self._pasta_saida()
        if not pasta:
            self._escolher_pasta()
            pasta = self._pasta_saida()
            if not pasta:
                return
        os.makedirs(pasta, exist_ok=True)
        self.cfg.setValue("pasta_saida", pasta)
        self.cfg.setValue("nome_unico", self.ed_nome_unico.text())
        self.cfg.setValue("nome_padrao", self.ed_nome_padrao.text())
        self.cfg.setValue("unico", self.rb_unico.isChecked())
        formato = self.cb_formato.currentData()
        unico = self.rb_unico.isChecked()
        nome = self.ed_nome_unico.text().strip() or T("mala-direta") if unico else \
            self.ed_nome_padrao.text().strip() or "«#»"
        regs = self.registros_para_gerar()
        folhas = (self.aba_pagina.lay, self.paginas(regs)) if self.varias() else None

        if not self._confirmar_sobrescrita(pasta, formato, unico, nome, regs):
            return
        self.log.clear()
        self.progresso.setRange(0, len(folhas[1]) if folhas else len(regs))
        self.progresso.setValue(0)
        self.progresso.show()
        faltando = set()

        if self.modo_odt():
            if formato == "pdf" and not soffice():
                QMessageBox.warning(self, T("Mala Direta"), T("Para gerar PDF com modelo ODT é preciso o LibreOffice."))
                self.progresso.hide()
                return
            self.bt_gerar.setEnabled(False)
            self.trabalho = TrabalhoODT(self.modelo_odt, regs, pasta, formato, unico, nome, faltando, folhas)
            self.trabalho.progresso.connect(self._progresso)
            self.trabalho.terminou.connect(lambda erro, arqs: self._terminou(erro, arqs, faltando, pasta))
            self.trabalho.start()
            return

        # editor interno: tudo aqui mesmo (QTextDocument só na thread principal)
        try:
            arqs = []
            salvar = {"pdf": editor.salvar_pdf, "odt": editor.salvar_odt, "html": editor.salvar_html}[formato]
            if folhas:
                arq = os.path.join(pasta, nome_de_arquivo(nome) + "." + formato)
                lay, paginas = folhas
                prog = lambda n: self._progresso(n, T("Folha {0}…").format(n))  # noqa: E731
                if formato == "pdf":
                    editor.salvar_pdf_etiquetas(self.texto.document(), paginas, lay, arq, faltando, prog)
                else:
                    # o conteúdo de uma etiqueta vira um modelo ODT, montado nas folhas
                    temp = tempfile.mkdtemp(prefix="maladireta-")
                    try:
                        etq = os.path.join(temp, "etiqueta.odt")
                        editor.salvar_odt(self.texto.document(), etq)
                        gerar_etiquetas(ModeloODT(etq), arq, paginas, lay, faltando, prog)
                    finally:
                        shutil.rmtree(temp, ignore_errors=True)
                arqs.append(arq)
            elif unico:
                doc = editor.mesclar_todos(self.texto.document(), regs, faltando,
                                           lambda n: self._progresso(n, T("Mesclando registro {0}…").format(n)))
                arq = os.path.join(pasta, nome_de_arquivo(nome) + "." + formato)
                self._progresso(len(regs), T("Gravando…"))
                salvar(doc, arq)
                arqs.append(arq)
            else:
                usados = set()
                for n, reg in enumerate(regs, 1):
                    base = nome_de_arquivo(substituir_texto(nome, reg))
                    final, k = base, 2
                    while final.casefold() in usados:
                        final = f"{base} ({k})"
                        k += 1
                    usados.add(final.casefold())
                    arq = os.path.join(pasta, f"{final}.{formato}")
                    salvar(editor.mesclar(self.texto.document(), reg, faltando), arq)
                    arqs.append(arq)
                    self._progresso(n, T("Gravando {0}").format(os.path.basename(arq)))
            self._terminou("", arqs, faltando, pasta)
        except Exception as e:  # noqa: BLE001
            self._terminou(str(e), [], faltando, pasta)

    def _nomes_saida(self, formato, unico, nome, regs):
        if unico:
            return [nome_de_arquivo(nome) + "." + formato]
        return [nome_de_arquivo(substituir_texto(nome, r)) + "." + formato for r in regs]

    def _confirmar_sobrescrita(self, pasta, formato, unico, nome, regs):
        existentes = [n for n in self._nomes_saida(formato, unico, nome, regs)
                      if os.path.exists(os.path.join(pasta, n))]
        if not existentes:
            return True
        lista = "\n".join(existentes[:10]) + ("\n…" if len(existentes) > 10 else "")
        r = QMessageBox.question(self, T("Mala Direta"),
                                 T("{0} arquivo(s) já existe(m) na pasta e será(ão) substituído(s):"
                                   "\n\n{1}\n\nContinuar?").format(len(existentes), lista))
        return r == QMessageBox.StandardButton.Yes

    def _progresso(self, n, texto):
        if n < 0:
            self.progresso.setRange(0, 0)      # sem fim conhecido (conversão)
        else:
            self.progresso.setValue(n)
        self.statusBar().showMessage(texto)
        QApplication.processEvents()

    def _terminou(self, erro, arqs, faltando, pasta):
        self.bt_gerar.setEnabled(True)
        self.progresso.hide()
        self.statusBar().clearMessage()
        if erro:
            self.log.appendPlainText(T("ERRO: {0}").format(erro))
            QMessageBox.warning(self, T("Mala Direta"), T("A geração falhou:\n\n{0}").format(erro))
            return
        for a in arqs:
            self.log.appendPlainText(a)
        if faltando:
            self.log.appendPlainText(T("\nAtenção: campos do modelo que não existem na base: ")
                                     + ", ".join(f"«{c}»" for c in sorted(faltando)))
        self.log.appendPlainText(T("\nPronto: {0} arquivo(s) em {1}").format(len(arqs), pasta))
        self.statusBar().showMessage(T("Pronto: {0} arquivo(s) gerado(s).").format(len(arqs)), 8000)
        if self.ck_abrir.isChecked() and arqs:
            alvo = arqs[0] if len(arqs) == 1 else pasta
            QDesktopServices.openUrl(QUrl.fromLocalFile(alvo))

    def imprimir(self):
        if not self._pronto() or self.modo_odt():
            return
        if self.varias():
            lay = self.aba_pagina.lay
            impressora = editor.impressora_etiquetas(lay)
            dlg = QPrintDialog(impressora, self)
            if dlg.exec() == QPrintDialog.DialogCode.Accepted:
                editor.imprimir_etiquetas(self.texto.document(), self.paginas(), lay, impressora, set())
            return
        doc = editor.mesclar_todos(self.texto.document(), self.registros.registros(), set())
        impressora = editor.impressora_pdf()
        dlg = QPrintDialog(impressora, self)
        if dlg.exec() == QPrintDialog.DialogCode.Accepted:
            editor.imprimir(doc, impressora)

    # ------------------------------------------------------------ estado

    def _restaurar(self):
        geo = self.cfg.value("geometria")
        if geo:
            self.restoreGeometry(geo)
        else:
            self.resize(1100, 720)
        docs = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        self.ed_pasta.setText(curto(self.cfg.value("pasta_saida", docs if os.path.isdir(docs) else os.path.expanduser("~"))))
        self.ed_nome_unico.setText(self.cfg.value("nome_unico", T("mala-direta")))
        self.ed_nome_padrao.setText(self.cfg.value("nome_padrao", T("«#» - «Nome»")))
        if self.cfg.value("unico", True, type=bool):
            self.rb_unico.setChecked(True)
        else:
            self.rb_separados.setChecked(True)
        arq = self.cfg.value("modelo_editor", "")
        if arq and os.path.exists(arq):
            self.abrir_modelo_editor(arq)
        else:
            self.texto.setHtml(MODELO_INICIAL)
            self.texto.document().setModified(False)
            self._titulo_editor()
        arq = self.cfg.value("modelo_odt", "")
        if arq and os.path.exists(arq):
            self.abrir_modelo_odt(arq)
        arq = self.cfg.value("base", "")
        if arq and os.path.exists(arq):
            self.abrir_base(arq, self.cfg.value("tabela", ""))
        if int(self.cfg.value("modo", 0)) == 1:
            self.rb_odt.setChecked(True)
        self._atualizar_formatos()
        self._largura_editor()

    def closeEvent(self, ev):
        if self.trabalho and self.trabalho.isRunning():
            QMessageBox.information(self, T("Mala Direta"), T("Espere a geração terminar."))
            ev.ignore()
            return
        if not self._pode_descartar_editor() or not self._pode_descartar_base():
            ev.ignore()
            return
        self.cfg.setValue("geometria", self.saveGeometry())
        ev.accept()

