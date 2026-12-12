#!/usr/bin/env python3
"""Testes do Mala Direta: python3 testes/testes.py  (usa QT_QPA_PLATFORM=offscreen)."""

import os
import subprocess
import sys
import tempfile
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
TEMP = tempfile.mkdtemp(prefix="maladireta-teste-")
os.environ["XDG_CONFIG_HOME"] = os.path.join(TEMP, "cfg")
EX = os.path.join(RAIZ, "exemplos")

from lxml import etree  # noqa: E402

from maladireta.campos import Registro  # noqa: E402
from maladireta.dados import ler_base  # noqa: E402
from maladireta.odt import ModeloODT, mesclar_xml, soffice  # noqa: E402

falhas = 0


def confere(cond, msg):
    global falhas
    print(("ok    " if cond else "FALHA ") + msg)
    falhas += not cond


# tradução: todo texto passado a T() tem versão em inglês
import ast  # noqa: E402

from maladireta.traducao import EN  # noqa: E402

sem = []
for arq in sorted(os.listdir(os.path.join(RAIZ, "maladireta"))):
    if arq.endswith(".py"):
        arvore = ast.parse(open(os.path.join(RAIZ, "maladireta", arq), encoding="utf-8").read())
        for n in ast.walk(arvore):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "T" and n.args
                    and isinstance(n.args[0], ast.Constant) and n.args[0].value not in EN):
                sem.append(f"{arq}:{n.lineno} {n.args[0].value!r}")
confere(not sem, "tradução completa" + ("".join("\n      " + x for x in sem)))

# bases: as três formas devem dar o mesmo resultado
ref = None
for arq in ("destinatarios.csv", "destinatarios.ods", "destinatarios-tabela.odt"):
    t = ler_base(os.path.join(EX, arq))[0]
    if ref is None:
        ref = t
    confere(t.colunas == ref.colunas and t.linhas == ref.linhas, f"base {arq}")
confere(ref.linhas[0][2] == "Rua das Flores, 12\nApto 301", "célula com quebra de linha")
confere(len(ler_base(os.path.join(EX, "destinatarios.csv"), False)[0].linhas) == 4, "sem cabeçalho")

# campo dividido pela formatação, campo nativo e quebra de linha
T = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
xml = (f'<r xmlns:text="{T}"><text:p>A «No<text:span>m</text:span>e» e {{{{ end }}}}. '
       f'<text:database-display text:column-name="Nome">x</text:database-display>!</text:p></r>')
raiz = etree.fromstring(xml)
falt = set()
mesclar_xml(raiz, Registro(["Nome", "End"], ["Maria", "L1\nL2"]), falt)
texto = etree.tostring(raiz, encoding=str)
confere("A Maria e L1<text:line-break/>L2. Maria!" in texto.replace("<text:span/>", ""), "mesclagem no XML")
confere(not falt, "nenhum campo faltando")

m = ModeloODT(os.path.join(EX, "carta-modelo.odt"))
confere(m.campos() == ["Nome", "Endereço", "Cidade", "CEP", "Tratamento", "Valor"], "campos do modelo ODT")
regs = [Registro(ref.colunas, l, i + 1) for i, l in enumerate(ref.linhas)]
unico = os.path.join(TEMP, "todos.odt")
m.gerar_unico(unico, regs, set())
with zipfile.ZipFile(unico) as z:
    confere(z.infolist()[0].filename == "mimetype" and z.infolist()[0].compress_type == 0, "mimetype primeiro")
    c = z.read("content.xml").decode()
confere(c.count("fo:break-before=\"page\"") == 2 and "Ana Souza" in c and "«" not in c, "ODT único")

# etiquetas: importação da Pimaco e montagem das folhas
from maladireta.etiquetas import PREDEFINIDOS, distribuir, importar_odt, importar_pmc  # noqa: E402
from maladireta.odt import gerar_etiquetas  # noqa: E402

PMC = os.path.join(EX, "pimaco", "A4363.pmc")
lay = importar_pmc(PMC)
confere((lay.colunas, lay.linhas, lay.etq_l, lay.etq_a, lay.margem_sup, lay.margem_esq, lay.espaco_h)
        == (2, 7, 99.0, 38.1, 15.2, 4.7, 2.6), "importar .pmc da Pimaco")
lay2 = importar_odt(os.path.join(EX, "pimaco", "Etiquetas_Pimaco_A4363.odt"))
confere((lay2.colunas, lay2.linhas, lay2.etq_a, lay2.margem_sup) == (2, 7, 38.1, 15.2), "importar ODT de etiquetas")
pags = distribuir(list(range(5)), 4, pular=2, copias=2)
confere(pags == [[None, None, 0, 0], [1, 1, 2, 2], [3, 3, 4, 4]], "distribuir com início e cópias")
confere(all(not l.problemas() for l in PREDEFINIDOS), "folhas prontas cabem na página")
etq_odt = os.path.join(TEMP, "folhas.odt")
gerar_etiquetas(m, etq_odt, distribuir(regs * 6, 14), lay, set())
with zipfile.ZipFile(etq_odt) as z:
    c = z.read("content.xml").decode()
confere(c.count("<table:table ") == 2 and c.count("Ana Souza") == 12 and "«" not in c,
        "ODT de etiquetas: 2 folhas")

# interface: gera pelos dois modos
from PyQt6.QtWidgets import QApplication  # noqa: E402

from maladireta.janela import Janela  # noqa: E402

app = QApplication([])
j = Janela()
# criar e editar uma base na própria janela, salvar em CSV e ler de novo
import maladireta.janela as mj  # noqa: E402
from PyQt6.QtCore import Qt as _Qt  # noqa: E402

nova_csv = os.path.join(TEMP, "nova.csv")
respostas = iter([("Nome, Turma", True), ("Cidade", True), ("Nome completo", True)])
mj.QInputDialog.getText = staticmethod(lambda *a, **k: next(respostas))
mj.QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (nova_csv, ""))
j.nova_base()
m_ = j.registros
confere(m_.colunas == ["Nome", "Turma"] and len(m_.linhas) == 1, "nova base com 1 linha")
m_.setData(m_.index(0, 1), "Ana; Souza", _Qt.ItemDataRole.EditRole)
m_.setData(m_.index(0, 2), "3º A\nmanhã", _Qt.ItemDataRole.EditRole)
j.adicionar_linha()
m_.setData(m_.index(1, 1), "Bruno", _Qt.ItemDataRole.EditRole)
j.adicionar_linha()                                        # linha vazia: não vai para o CSV
j.tabela.setCurrentIndex(j.filtro.mapFromSource(m_.index(0, 2)))
j.adicionar_coluna()                                       # "Cidade" depois de Turma
m_.setData(m_.index(1, 3), "Brasília", _Qt.ItemDataRole.EditRole)
j.renomear_coluna(0)                                       # Nome → Nome completo
confere(m_.colunas == ["Nome completo", "Turma", "Cidade"] and j.base_modificada, "editar colunas")
confere(len(m_.registros()) == 2, "linha vazia não é registro")
confere(j.salvar_base() and not j.base_modificada, "salvar base em CSV")
t2 = ler_base(nova_csv)[0]
confere(t2.colunas == ["Nome completo", "Turma", "Cidade"]
        and t2.linhas == [["Ana; Souza", "3º A\nmanhã", ""], ["Bruno", "", "Brasília"]], "CSV salvo e lido de novo")
# linha nova vai para baixo mesmo com a tabela ordenada por outra coluna; Enter na última cria outra
from PyQt6.QtTest import QTest  # noqa: E402
j.show()
j.abas.setCurrentIndex(0)
app.processEvents()
j.tabela.sortByColumn(1, _Qt.SortOrder.AscendingOrder)
n0 = j.filtro.rowCount()
j.adicionar_linha()
app.processEvents()
confere(j.tabela.currentIndex().row() == n0, "linha nova embaixo")
ed_ = app.focusWidget()
QTest.keyClicks(ed_, "Carla")
QTest.keyClick(ed_, _Qt.Key.Key_Return)
app.processEvents()
app.processEvents()
confere(j.filtro.rowCount() == n0 + 2 and j.tabela.currentIndex().row() == n0 + 1
        and m_.linhas[n0][0] == "Carla", "Enter cria linha nova")
QTest.keyClick(app.focusWidget(), _Qt.Key.Key_Escape)
app.processEvents()
for _ in range(2):
    j.registros.remover_linhas([len(m_.linhas) - 1])
j.tabela.sortByColumn(0, _Qt.SortOrder.AscendingOrder)
j.hide()

j.registros.remover_coluna(2)
j.registros.remover_linhas([0])
confere(m_.colunas == ["Nome completo", "Turma"] and m_.linhas == [["Bruno", ""], ["", ""]], "excluir coluna e linha")
j.base_modificada = False

j.abrir_base(os.path.join(EX, "destinatarios.ods"))
j.registros.marcar([1], False)
confere(len(j.registros.registros()) == 2, "desmarcar registro")
j.ck_abrir.setChecked(False)

j.rb_editor.setChecked(True)
j.texto.setHtml("<p>Olá <b>«nome»</b>, nº «#»</p>")
saida = os.path.join(TEMP, "editor")
j.ed_pasta.setText(saida)
j.rb_separados.setChecked(True)
j.ed_nome_padrao.setText("«Nome»")
j.cb_formato.setCurrentIndex(j.cb_formato.findData("pdf"))
j.gerar()
confere(sorted(os.listdir(saida)) == ["Ana Souza.pdf", "Maria da Silva.pdf"], "editor: PDF por registro")
j.texto.document().setModified(False)

if soffice():
    j.abrir_modelo_odt(os.path.join(EX, "carta-modelo.odt"))
    j.rb_odt.setChecked(True)
    saida = os.path.join(TEMP, "odt")
    j.ed_pasta.setText(saida)
    j.rb_unico.setChecked(True)
    j.cb_formato.setCurrentIndex(j.cb_formato.findData("pdf"))
    j.gerar()
    j.trabalho.wait(120000)
    app.processEvents()
    pdf = os.path.join(saida, "mala-direta.pdf")
    paginas = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    confere("Pages:           2" in paginas, "ODT: PDF único com 2 páginas")
    # vários por página, modelo ODT → PDF
    j.aba_pagina.usar(lay, inicio=2, copias=7)
    j.cb_formato.setCurrentIndex(j.cb_formato.findData("pdf"))
    j.ed_nome_unico.setText("etiquetas-odt")
    j.gerar()
    j.trabalho.wait(120000)
    app.processEvents()
    paginas = subprocess.run(["pdfinfo", os.path.join(saida, "etiquetas-odt.pdf")],
                             capture_output=True, text=True).stdout
    confere("Pages:           2" in paginas, "ODT: etiquetas em PDF (1 + 2×7 = 15 → 2 folhas)")

# vários por página, editor interno → PDF e ODT
j.rb_editor.setChecked(True)
j.aba_pagina.usar(PREDEFINIDOS[2], inicio=1, copias=6)     # cartão 2×5
saida = os.path.join(TEMP, "cartoes")
j.ed_pasta.setText(saida)
for fmt in ("pdf", "odt"):
    j.cb_formato.setCurrentIndex(j.cb_formato.findData(fmt))
    j.ed_nome_unico.setText("cartoes")
    j.gerar()
paginas = subprocess.run(["pdfinfo", os.path.join(saida, "cartoes.pdf")], capture_output=True, text=True).stdout
confere("Pages:           2" in paginas and "A4" in paginas, "editor: cartões em PDF (12 → 2 folhas A4)")
with zipfile.ZipFile(os.path.join(saida, "cartoes.odt")) as z:
    confere(z.read("content.xml").decode().count("<table:table ") == 2, "editor: cartões em ODT")
j.texto.document().setModified(False)
j.close()

if falhas:
    print(f"\n{falhas} falha(s) — arquivos em {TEMP}")
else:
    import shutil
    shutil.rmtree(TEMP, ignore_errors=True)
    print("\ntudo certo")
sys.exit(1 if falhas else 0)
