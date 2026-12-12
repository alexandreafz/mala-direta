"""Ponto de entrada: interface gráfica ou geração pela linha de comando."""

import argparse
import os
import sys

from .traducao import T
from . import VERSAO


class _Formatador(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        return super().add_usage(usage, actions, groups, T("uso: "))


def _argumentos():
    from .traducao import IDIOMA
    p = argparse.ArgumentParser(
        prog="mala-direta", formatter_class=_Formatador, add_help=False,
        description=T("Mala direta com Qt6: base CSV, ODS ou ODT (tabela) e modelo "
                      "do editor interno (HTML) ou ODT do LibreOffice."),
        epilog=T("Sem --gerar, abre a janela. Campos no modelo: «Nome» ou {{Nome}}; «#» = número do registro."))
    p._optionals.title = T("opções")

    def opc(pt, en, **kw):
        """Opção com nome em português e em inglês (o do idioma atual primeiro)."""
        nomes = [pt, en] if pt != en else [pt]
        if IDIOMA == "en":
            nomes.reverse()
        kw.setdefault("dest", pt.lstrip("-").replace("-", "_"))
        p.add_argument(*nomes, **kw)

    opc("-h", "--help", action="help", help=T("mostra esta ajuda e sai"), dest="help")
    opc("--versao", "--version", action="version", version=f"mala-direta {VERSAO}",
        help=T("mostra a versão e sai"), dest="versao")
    opc("--base", "--data", metavar=T("ARQUIVO"), help=T("base de dados (.csv, .ods ou .odt com tabela)"))
    opc("--tabela", "--table", metavar=T("NOME"), help=T("nome da planilha/tabela (padrão: a primeira)"))
    opc("--sem-cabecalho", "--no-header", action="store_true",
        help=T("a primeira linha da base já é um registro"))
    opc("--modelo", "--template", metavar=T("ARQUIVO"),
        help=T("modelo: .odt (LibreOffice) ou .html/.txt (editor interno)"))
    opc("--gerar", "--generate", metavar=T("PASTA"), help=T("gera sem abrir a janela, nesta pasta"))
    opc("--formato", "--format", choices=("pdf", "odt", "html"), default="pdf",
        help=T("formato de saída (padrão: pdf)"))
    opc("--nome", "--name", default=T("mala-direta"), metavar=T("NOME"),
        help=T("nome do arquivo único (padrão: mala-direta)"))
    opc("--separados", "--separate", metavar=T("PADRAO"),
        help=T("um arquivo por registro, com este nome (ex.: '«#» - «Nome»')"))
    opc("--folha", "--sheet", metavar=T("FOLHA"),
        help=T("vários por página: arquivo .pmc da Pimaco, ODT de etiquetas ou nome de "
               "uma folha pronta (ex.: A4363)"))
    opc("--inicio", "--start", type=int, default=1, metavar="N", help=T("começar na etiqueta nº (padrão 1)"))
    opc("--copias", "--copies", type=int, default=1, metavar="N", help=T("cópias de cada registro (padrão 1)"))
    p.add_argument("--captura", metavar="PNG", help=argparse.SUPPRESS)
    p.add_argument("--aba", type=int, default=0, help=argparse.SUPPRESS)
    return p.parse_args()


def _gerar_cli(a):
    from .campos import Registro, nome_de_arquivo, substituir_texto
    from .dados import ler_base
    if a.base:
        tabelas = ler_base(a.base, not a.sem_cabecalho)
        t = next((t for t in tabelas if t.nome == a.tabela), tabelas[0])
        regs = [Registro(t.colunas, l, i + 1) for i, l in enumerate(t.linhas)]
    else:
        regs = [Registro([], [], 1)]
    if a.folha:
        _gerar_folhas(a, regs)
        return
    os.makedirs(a.gerar, exist_ok=True)
    faltando = set()
    nomes = ([nome_de_arquivo(a.nome)] if not a.separados else
             [nome_de_arquivo(substituir_texto(a.separados, r)) for r in regs])
    if a.modelo.lower().endswith((".odt", ".ott")):
        import tempfile
        from .odt import ModeloODT, converter_pdf
        if a.formato == "html":
            sys.exit(T("erro: com modelo ODT, use --formato pdf ou odt"))
        m = ModeloODT(a.modelo)
        pasta = tempfile.mkdtemp() if a.formato == "pdf" else a.gerar
        odts = [os.path.join(pasta, n + ".odt") for n in nomes]
        if a.separados:
            for r, arq in zip(regs, odts):
                m.gerar(arq, r, faltando)
        else:
            m.gerar_unico(odts[0], regs, faltando)
        if a.formato == "pdf":
            converter_pdf(odts, a.gerar)
    else:
        from PyQt6.QtGui import QGuiApplication, QTextDocument
        from . import editor
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        app = QGuiApplication(sys.argv[:1])  # noqa: F841
        doc = QTextDocument()
        with open(a.modelo, encoding="utf-8") as f:
            conteudo = f.read()
        doc.setPlainText(conteudo) if a.modelo.lower().endswith(".txt") else doc.setHtml(conteudo)
        salvar = {"pdf": editor.salvar_pdf, "odt": editor.salvar_odt, "html": editor.salvar_html}[a.formato]
        if a.separados:
            for r, n in zip(regs, nomes):
                salvar(editor.mesclar(doc, r, faltando), os.path.join(a.gerar, f"{n}.{a.formato}"))
        else:
            salvar(editor.mesclar_todos(doc, regs, faltando), os.path.join(a.gerar, f"{nomes[0]}.{a.formato}"))
    for n in nomes:
        print(os.path.join(a.gerar, f"{n}.{a.formato}"))
    if faltando:
        print(T("aviso: campos que não existem na base: ") + ", ".join(sorted(faltando)), file=sys.stderr)


def _gerar_folhas(a, regs):
    from .etiquetas import achar_layout, distribuir
    from .campos import nome_de_arquivo
    lay = achar_layout(a.folha)
    paginas = distribuir(regs, lay.por_pagina, a.inicio - 1, a.copias)
    os.makedirs(a.gerar, exist_ok=True)
    if a.formato == "html":
        sys.exit(T("erro: com --folha, use --formato pdf ou odt"))
    destino = os.path.join(a.gerar, nome_de_arquivo(a.nome) + "." + a.formato)
    faltando = set()
    import shutil
    import tempfile
    from .odt import ModeloODT, converter_pdf, gerar_etiquetas
    temp = tempfile.mkdtemp(prefix="maladireta-")
    try:
        if a.modelo.lower().endswith((".odt", ".ott")):
            odt = os.path.join(temp if a.formato == "pdf" else a.gerar, nome_de_arquivo(a.nome) + ".odt")
            gerar_etiquetas(ModeloODT(a.modelo), odt, paginas, lay, faltando)
            if a.formato == "pdf":
                converter_pdf([odt], a.gerar)
        else:
            from PyQt6.QtGui import QGuiApplication, QTextDocument
            from . import editor
            os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
            app = QGuiApplication(sys.argv[:1])  # noqa: F841
            doc = QTextDocument()
            with open(a.modelo, encoding="utf-8") as f:
                conteudo = f.read()
            doc.setPlainText(conteudo) if a.modelo.lower().endswith(".txt") else doc.setHtml(conteudo)
            if a.formato == "pdf":
                editor.salvar_pdf_etiquetas(doc, paginas, lay, destino, faltando)
            else:
                etq = os.path.join(temp, "etiqueta.odt")
                editor.salvar_odt(doc, etq)
                gerar_etiquetas(ModeloODT(etq), destino, paginas, lay, faltando)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    print(T("{0}  ({1} folha(s) de {2}: {3})").format(destino, len(paginas), lay.por_pagina, lay.nome))
    if faltando and a.base:
        print(T("aviso: campos que não existem na base: ") + ", ".join(sorted(faltando)), file=sys.stderr)


def main():
    a = _argumentos()
    if a.gerar:
        if not a.modelo or not (a.base or a.folha):
            sys.exit(T("erro: --gerar precisa de --modelo e de --base (ou --folha, para etiquetas iguais)"))
        _gerar_cli(a)
        return
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QApplication
    from .janela import Janela
    app = QApplication(sys.argv[:1])
    if a.captura:
        from PyQt6.QtGui import QIcon
        if not QIcon.themeName() or QIcon.themeName() == "hicolor":   # fora da tela (capturas)
            QIcon.setThemeSearchPaths(QIcon.themeSearchPaths() + ["/usr/share/icons"])
            QIcon.setThemeName("breeze")
    app.setApplicationName(T("Mala Direta"))
    # botões padrão do Qt (Fechar, Cancelar, Sim…) no idioma da interface
    from PyQt6.QtCore import QLibraryInfo, QTranslator
    from .traducao import IDIOMA
    if IDIOMA == "pt":
        tradutor = QTranslator(app)
        if tradutor.load("qtbase_pt_BR", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
            app.installTranslator(tradutor)
    app.setDesktopFileName("mala-direta")
    j = Janela()
    if a.base:
        j.abrir_base(os.path.abspath(a.base), a.tabela)
    if a.modelo:
        if a.modelo.lower().endswith((".odt", ".ott")):
            j.abrir_modelo_odt(os.path.abspath(a.modelo))
            j.rb_odt.setChecked(True)
        else:
            j.abrir_modelo_editor(os.path.abspath(a.modelo))
            j.rb_editor.setChecked(True)
    if a.folha:
        from .etiquetas import achar_layout
        j.aba_pagina.usar(achar_layout(a.folha), a.inicio, a.copias)
    if a.captura:
        j.resize(1100, 830)
    j.abas.setCurrentIndex(a.aba)
    j.show()
    if a.captura:
        def capturar():
            j.grab().save(a.captura)
            j.texto.document().setModified(False)
            app.quit()
        QTimer.singleShot(800, capturar)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
