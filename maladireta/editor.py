"""Mesclagem com o modelo do editor interno (QTextDocument)."""

import re

from PyQt6.QtCore import QMarginsF, QRectF, QRegularExpression, QSizeF, Qt
from PyQt6.QtGui import (QColor, QGuiApplication, QImage, QPageLayout, QPainter, QPen, QPageSize, QTextBlockFormat, QTextCursor,
                         QTextDocument, QTextDocumentWriter)
from PyQt6.QtPrintSupport import QPrinter

from .traducao import T
from .campos import PADRAO, Registro

_REGEX = QRegularExpression(PADRAO.pattern)


def mesclar(modelo: QTextDocument, reg: Registro, faltando: set) -> QTextDocument:
    doc = modelo.clone()
    cursor = QTextCursor(doc)
    while True:
        cursor = doc.find(_REGEX, cursor)
        if cursor.isNull():
            break
        m = PADRAO.fullmatch(cursor.selectedText())
        if not m:
            continue
        nome = m.group(1) if m.group(1) is not None else m.group(2)
        valor = reg.get(nome)
        if valor is None:
            faltando.add(nome)
            continue
        # quebra de linha dentro do mesmo parágrafo; insertText mantém a formatação do campo
        cursor.insertText(valor.replace("\n", " "))
    return doc


def _corpo_html(doc: QTextDocument) -> str:
    html = doc.toHtml()
    m = re.search(r"<body[^>]*>(.*)</body>", html, re.S)
    return m.group(1) if m else html


def mesclar_todos(modelo: QTextDocument, registros, faltando: set, progresso=None) -> QTextDocument:
    """Um documento com todos os registros, cada um numa página nova."""
    partes = []
    for n, reg in enumerate(registros):
        doc = mesclar(modelo, reg, faltando)
        if n:
            c = QTextCursor(doc)
            fmt = QTextBlockFormat()
            fmt.setPageBreakPolicy(QTextBlockFormat.PageBreakFlag.PageBreak_AlwaysBefore)
            c.mergeBlockFormat(fmt)
        partes.append(_corpo_html(doc))
        if progresso:
            progresso(n + 1)
    total = QTextDocument()
    total.setDefaultFont(modelo.defaultFont())
    total.setHtml("<html><body>" + "".join(partes) + "</body></html>")
    return total


def impressora_pdf(caminho=None) -> QPrinter:
    p = QPrinter(QPrinter.PrinterMode.HighResolution)
    if caminho:
        p.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        p.setOutputFileName(caminho)
    p.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4),
                                QPageLayout.Orientation.Portrait,
                                QMarginsF(20, 20, 20, 20), QPageLayout.Unit.Millimeter))
    return p


def imprimir(doc: QTextDocument, impressora: QPrinter):
    """Imprime paginando pelo tamanho da página (sem o número de página que o Qt põe)."""
    doc = doc.clone()
    tela = QGuiApplication.primaryScreen()
    dpi = tela.logicalDotsPerInch() if tela else 96.0
    area = impressora.pageRect(QPrinter.Unit.Inch)
    doc.setDocumentMargin(0)
    doc.setPageSize(QSizeF(area.width() * dpi, area.height() * dpi))
    doc.print(impressora)


def salvar_pdf(doc: QTextDocument, caminho):
    imprimir(doc, impressora_pdf(caminho))


def salvar_odt(doc: QTextDocument, caminho):
    w = QTextDocumentWriter(caminho, b"odf")
    if not w.write(doc):
        raise OSError(T("não foi possível gravar {0}").format(caminho))


def salvar_html(doc: QTextDocument, caminho):
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(doc.toHtml())


# ---------------------------------------------------------------- vários por página

def _dpi_documento():
    tela = QGuiApplication.primaryScreen()
    return tela.logicalDotsPerInch() if tela else 96.0


def desenhar_pagina(p: QPainter, lay, docs, escala, guias=False):
    """Desenha uma folha de etiquetas. escala = unidades do pintor por mm.

    docs: um QTextDocument (ou None = etiqueta vazia) por posição.
    """
    unid = _dpi_documento() / 25.4          # unidades do documento por mm
    caneta = QPen(QColor("#9a9a9a"))
    caneta.setWidthF(max(escala * 0.15, 1.0))
    for (x, y), doc in zip(lay.posicoes(), docs):
        r = QRectF(x * escala, y * escala, lay.etq_l * escala, lay.etq_a * escala)
        if lay.contorno or guias:
            p.save()
            if not lay.contorno:          # só na prévia: guia pontilhada
                caneta.setStyle(Qt.PenStyle.DotLine)
            p.setPen(caneta)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(r)
            caneta.setStyle(Qt.PenStyle.SolidLine)
            p.restore()
        if doc is None:
            continue
        doc.setDocumentMargin(0)
        larg = max(lay.etq_l - 2 * lay.recuo, 1) * unid
        alt = max(lay.etq_a - 2 * lay.recuo, 1) * unid
        fator = 1.0
        doc.setTextWidth(larg)
        if lay.reduzir:
            for _ in range(6):          # diminui até caber (largura acompanha)
                h = doc.size().height() * fator
                w = doc.size().width() * fator
                if h <= alt + 0.5 and w <= larg + 0.5:
                    break
                fator *= min(alt / h, larg / w) if h and w else 1
                doc.setTextWidth(larg / fator)
        h = doc.size().height() * fator
        dy = (alt - h) / 2 if lay.centralizar and h < alt else 0
        s = escala / unid
        p.save()
        p.setClipRect(r)
        p.translate((x + lay.recuo) * escala, (y + lay.recuo) * escala + dy * s)
        p.scale(s * fator, s * fator)
        doc.drawContents(p)
        p.restore()


def impressora_etiquetas(lay, caminho=None) -> QPrinter:
    p = QPrinter(QPrinter.PrinterMode.HighResolution)
    if caminho:
        p.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        p.setOutputFileName(caminho)
    retrato = lay.pagina_a >= lay.pagina_l
    tam = QSizeF(min(lay.pagina_l, lay.pagina_a), max(lay.pagina_l, lay.pagina_a))
    p.setPageLayout(QPageLayout(QPageSize(tam, QPageSize.Unit.Millimeter, "", QPageSize.SizeMatchPolicy.FuzzyMatch),
                                QPageLayout.Orientation.Portrait if retrato else QPageLayout.Orientation.Landscape,
                                QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter))
    p.setFullPage(True)
    return p


def imprimir_etiquetas(modelo: QTextDocument, paginas, lay, impressora: QPrinter,
                       faltando: set, progresso=None):
    p = QPainter()
    if not p.begin(impressora):
        raise OSError(T("não foi possível abrir a impressora ou o arquivo"))
    escala = impressora.resolution() / 25.4
    try:
        for n, pagina in enumerate(paginas):
            if n:
                impressora.newPage()
            docs = [mesclar(modelo, r, faltando) if r is not None else None for r in pagina]
            desenhar_pagina(p, lay, docs, escala)
            if progresso:
                progresso(n + 1)
    finally:
        p.end()


def salvar_pdf_etiquetas(modelo, paginas, lay, caminho, faltando, progresso=None):
    imprimir_etiquetas(modelo, paginas, lay, impressora_etiquetas(lay, caminho), faltando, progresso)


def imagem_pagina(lay, docs, largura_px=700) -> QImage:
    """Imagem de uma folha para a prévia (contorno das etiquetas pontilhado)."""
    escala = largura_px / lay.pagina_l
    img = QImage(int(largura_px), int(lay.pagina_a * escala), QImage.Format.Format_RGB32)
    img.fill(QColor("white"))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    desenhar_pagina(p, lay, docs, escala, guias=True)
    p.end()
    return img
