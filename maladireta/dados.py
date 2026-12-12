"""Leitura da base de dados: CSV, planilha ODS ou tabelas de um documento ODT."""

import csv
import io
import os
import zipfile

from .traducao import T
from lxml import etree

NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
}


def q(prefixo, nome):
    return "{%s}%s" % (NS[prefixo], nome)


class ErroBase(Exception):
    pass


class Tabela:
    def __init__(self, nome, linhas, cabecalho=True):
        self.nome = nome
        self.brutas = [l for l in linhas if any(c.strip() for c in l)]
        self.delimitador = None
        self.definir_cabecalho(cabecalho)

    def definir_cabecalho(self, cabecalho: bool):
        largura = max((len(l) for l in self.brutas), default=0)
        linhas = [l + [""] * (largura - len(l)) for l in self.brutas]
        if cabecalho and linhas:
            cab, self.linhas = linhas[0], linhas[1:]
        else:
            cab, self.linhas = [""] * largura, linhas
        self.colunas = []
        usados = set()
        for i, nome in enumerate(cab, 1):
            nome = " ".join(nome.split()) or T("Coluna {0}").format(i)
            base, n = nome, 2
            while nome.casefold() in usados:
                nome = f"{base} ({n})"
                n += 1
            usados.add(nome.casefold())
            self.colunas.append(nome)


# ---------------------------------------------------------------- CSV

def _decodificar(dados: bytes) -> str:
    for cod in ("utf-8-sig", "cp1252"):
        try:
            return dados.decode(cod)
        except UnicodeDecodeError:
            pass
    return dados.decode("latin-1")


def ler_csv(caminho, cabecalho=True):
    with open(caminho, "rb") as f:
        texto = _decodificar(f.read())
    amostra = texto[:32768]
    try:
        dialeto = csv.Sniffer().sniff(amostra, delimiters=";,\t|")
    except csv.Error:
        primeira = amostra.split("\n", 1)[0]
        sep = max(";,\t|", key=primeira.count)
        dialeto = type("Dialeto", (csv.excel,), {"delimiter": sep})
    linhas = list(csv.reader(io.StringIO(texto), dialeto))
    tab = Tabela(os.path.basename(caminho), linhas, cabecalho)
    tab.delimitador = dialeto.delimiter
    return [tab]


def salvar_csv(caminho, colunas, linhas, delimitador=None):
    """Grava a base em CSV (UTF-8 com BOM, que o Excel e o LibreOffice abrem com acentos).

    Sem delimitador: tab para .tsv, ponto e vírgula para o resto (padrão das planilhas no Brasil).
    Linhas totalmente vazias não são gravadas. Grava num arquivo temporário e troca no fim.
    """
    if delimitador is None:
        delimitador = "\t" if caminho.lower().endswith(".tsv") else ";"
    temp = caminho + ".tmp"
    with open(temp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=delimitador, quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n")
        w.writerow(colunas)
        for l in linhas:
            if any(c.strip() for c in l):
                w.writerow(list(l) + [""] * (len(colunas) - len(l)))
    os.replace(temp, caminho)


# ---------------------------------------------------------------- ODF

def texto_odf(el) -> str:
    """Texto visível de um elemento ODF (célula, parágrafo...)."""
    partes = []

    def rec(e, topo=False):
        tag = e.tag
        if tag == q("text", "s"):
            partes.append(" " * int(e.get(q("text", "c"), "1")))
        elif tag == q("text", "tab"):
            partes.append("\t")
        elif tag == q("text", "line-break"):
            partes.append("\n")
        elif tag in (q("text", "note"), q("office", "annotation"),
                     q("office", "annotation-end")):
            pass
        else:
            if tag in (q("text", "p"), q("text", "h")) and not topo and partes:
                partes.append("\n")
            if e.text:
                partes.append(e.text)
            for c in e:
                if isinstance(c.tag, str):
                    rec(c)
                if c.tail:
                    partes.append(c.tail)

    rec(el, topo=True)
    return "".join(partes)


def _linhas_xml(tabela):
    """Linhas (table:table-row) da tabela, sem entrar em tabelas internas."""
    for filho in tabela:
        if filho.tag == q("table", "table-row"):
            yield filho
        elif filho.tag in (q("table", "table-header-rows"), q("table", "table-rows"),
                           q("table", "table-row-group")):
            yield from _linhas_xml(filho)


def _ler_tabela(tabela):
    linhas, linhas_vazias = [], 0
    for tr in _linhas_xml(tabela):
        celulas, vazias = [], 0
        for td in tr:
            if td.tag not in (q("table", "table-cell"), q("table", "covered-table-cell")):
                continue
            n = int(td.get(q("table", "number-columns-repeated"), "1"))
            valor = "\n".join(texto_odf(p) for p in td
                              if p.tag in (q("text", "p"), q("text", "h")))
            if valor.strip() == "":
                vazias += n
                continue
            celulas.extend([""] * vazias)
            vazias = 0
            celulas.extend([valor] * min(n, 1000))
        n = int(tr.get(q("table", "number-rows-repeated"), "1"))
        if not celulas:
            linhas_vazias += n
            continue
        linhas_vazias = 0
        linhas.extend([list(celulas) for _ in range(min(n, 10000))])
    return linhas


def _conteudo(caminho):
    try:
        with zipfile.ZipFile(caminho) as z:
            return etree.fromstring(z.read("content.xml"))
    except (zipfile.BadZipFile, KeyError) as e:
        raise ErroBase(T("Não é um arquivo OpenDocument válido: {0}").format(e))


def ler_ods(caminho, cabecalho=True):
    raiz = _conteudo(caminho)
    tabelas = []
    for t in raiz.iter(q("table", "table")):
        if t.getparent().tag != q("office", "spreadsheet"):
            continue
        tab = Tabela(t.get(q("table", "name"), T("Planilha {0}").format(len(tabelas) + 1)),
                     _ler_tabela(t), cabecalho)
        if tab.brutas:
            tabelas.append(tab)
    if not tabelas:
        raise ErroBase(T("A planilha não tem dados."))
    return tabelas


def ler_odt(caminho, cabecalho=True):
    raiz = _conteudo(caminho)
    tabelas = []
    for t in raiz.iter(q("table", "table")):
        tab = Tabela(t.get(q("table", "name"), T("Tabela {0}").format(len(tabelas) + 1)),
                     _ler_tabela(t), cabecalho)
        if tab.brutas:
            tabelas.append(tab)
    if not tabelas:
        raise ErroBase(T("O documento não tem nenhuma tabela com dados.\n"
                       "Use um ODT com uma tabela: a primeira linha com os nomes "
                       "dos campos e uma linha por destinatário."))
    return tabelas


def ler_base(caminho, cabecalho=True) -> list[Tabela]:
    ext = os.path.splitext(caminho)[1].lower()
    if ext == ".ods":
        return ler_ods(caminho, cabecalho)
    if ext == ".odt":
        return ler_odt(caminho, cabecalho)
    return ler_csv(caminho, cabecalho)
