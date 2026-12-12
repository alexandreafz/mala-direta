"""Mesclagem com um modelo ODT feito no LibreOffice Writer.

Os campos ficam no texto como «Nome» ou {{Nome}} (mesmo que a formatação
divida o campo em pedaços) ou como campos de banco de dados do próprio
LibreOffice (text:database-display), que são trocados pelo valor.
"""

import copy
import os
import shutil
import subprocess
import tempfile
import zipfile

from lxml import etree

from .traducao import T
from .campos import PADRAO, Registro, campos_no_texto, chave, nome_do_campo

NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "style": "urn:oasis:names:tc:opendocument:xmlns:style:1.0",
    "fo": "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0",
    "xml": "http://www.w3.org/XML/1998/namespace",
}


def q(prefixo, nome):
    return "{%s}%s" % (NS[prefixo], nome)


PARAGRAFOS = (q("text", "p"), q("text", "h"))
DECLARACOES = {q("text", n) for n in ("variable-decls", "sequence-decls", "user-field-decls",
                                       "dde-connection-decls",
                                       "alphabetical-index-auto-mark-file")}
DECLARACOES |= {q("table", n) for n in ("calculation-settings", "content-validations",
                                         "label-ranges")}
DECLARACOES.add(q("office", "forms"))
XMLS_COM_CAMPOS = ("content.xml", "styles.xml")


class ErroModelo(Exception):
    pass


# ---------------------------------------------------------------- troca no XML

def _fatias(par):
    """Lugares de texto (elemento, 'text'|'tail') do parágrafo, em ordem."""
    saida = [(par, "text")]

    def rec(e):
        for c in e:
            if isinstance(c.tag, str) and c.tag not in PARAGRAFOS:
                saida.append((c, "text"))
                rec(c)
            saida.append((c, "tail"))

    rec(par)
    return saida


def _ler(f):
    el, attr = f
    return (el.text if attr == "text" else el.tail) or ""


def _gravar(f, valor):
    el, attr = f
    setattr(el, attr, valor or None)


def _quebras(f):
    """Troca \\n e \\t do texto por text:line-break e text:tab."""
    el, attr = f
    texto = _ler(f)
    if "\n" not in texto and "\t" not in texto:
        return
    pedacos, seps, atual = [], [], ""
    for ch in texto:
        if ch in "\n\t":
            pedacos.append(atual)
            seps.append(ch)
            atual = ""
        else:
            atual += ch
    pedacos.append(atual)
    novos = []
    for sep, resto in zip(seps, pedacos[1:]):
        n = etree.Element(q("text", "line-break" if sep == "\n" else "tab"))
        n.tail = resto or None
        novos.append(n)
    if attr == "text":
        el.text = pedacos[0] or None
        for i, n in enumerate(novos):
            el.insert(i, n)
    else:
        el.tail = pedacos[0] or None
        pai = el.getparent()
        pos = pai.index(el)
        for i, n in enumerate(novos, 1):
            pai.insert(pos + i, n)


def _campos_nativos(raiz, reg, faltando):
    """Campos de mala direta do próprio LibreOffice (text:database-*)."""
    for el in list(raiz.iter(q("text", "database-display"), q("text", "database-next"),
                             q("text", "database-row-select"), q("text", "database-row-number"),
                             q("text", "database-name"))):
        valor = ""
        if el.tag == q("text", "database-display"):
            nome = el.get(q("text", "column-name"), "")
            valor = reg.get(nome)
            if valor is None:
                faltando.add(nome)
                valor = el.xpath("string()")
        elif el.tag == q("text", "database-row-number"):
            valor = str(reg.numero)
        pai = el.getparent()
        resto = valor + (el.tail or "")
        anterior = el.getprevious()
        if anterior is not None:
            anterior.tail = (anterior.tail or "") + resto
        else:
            pai.text = (pai.text or "") + resto
        pai.remove(el)


def mesclar_xml(raiz, reg: Registro, faltando: set):
    _campos_nativos(raiz, reg, faltando)
    for par in list(raiz.iter(*PARAGRAFOS)):
        fatias = _fatias(par)
        textos = [_ler(f) for f in fatias]
        junto = "".join(textos)
        if "«" not in junto and "{{" not in junto:
            continue
        inicios, pos = [], 0
        for t in textos:
            inicios.append(pos)
            pos += len(t)
        mudadas = set()
        for m in reversed(list(PADRAO.finditer(junto))):
            valor = reg.get(nome_do_campo(m))
            if valor is None:
                faltando.add(nome_do_campo(m))
                continue
            ini, fim = m.span()
            i = max(k for k in range(len(fatias)) if inicios[k] <= ini and textos[k])
            j = max(k for k in range(len(fatias)) if inicios[k] < fim and textos[k])
            if i == j:
                t = textos[i]
                textos[i] = t[:ini - inicios[i]] + valor + t[fim - inicios[i]:]
            else:
                textos[i] = textos[i][:ini - inicios[i]] + valor
                for k in range(i + 1, j):
                    textos[k] = ""
                textos[j] = textos[j][fim - inicios[j]:]
            mudadas.update(range(i, j + 1))
        for k in sorted(mudadas):
            _gravar(fatias[k], textos[k])
        for k in sorted(mudadas, reverse=True):
            _quebras(fatias[k])


# ---------------------------------------------------------------- modelo

class ModeloODT:
    def __init__(self, caminho):
        self.caminho = caminho
        try:
            with zipfile.ZipFile(caminho) as z:
                self.entradas = [(i, z.read(i.filename)) for i in z.infolist()]
        except (zipfile.BadZipFile, OSError) as e:
            raise ErroModelo(T("Não foi possível abrir o modelo: {0}").format(e))
        nomes = [i.filename for i, _ in self.entradas]
        if "content.xml" not in nomes:
            raise ErroModelo(T("O arquivo não é um documento ODT."))
        self.xml = {i.filename: d for i, d in self.entradas if i.filename in XMLS_COM_CAMPOS}

    def campos(self) -> list[str]:
        """Campos usados no modelo, na ordem em que aparecem."""
        vistos = []
        for nome in XMLS_COM_CAMPOS:
            if nome not in self.xml:
                continue
            raiz = etree.fromstring(self.xml[nome])
            for el in raiz.iter(q("text", "database-display")):
                vistos.append(el.get(q("text", "column-name"), ""))
            for par in raiz.iter(*PARAGRAFOS):
                vistos.extend(campos_no_texto("".join(_ler(f) for f in _fatias(par))))
        saida, chaves = [], set()
        for c in vistos:
            k = chave(c)
            if c and k not in chaves:
                chaves.add(k)
                saida.append(c)
        return saida

    def mesclar(self, reg: Registro, faltando: set) -> dict:
        """XMLs mesclados (nome -> árvore) para um registro."""
        saida = {}
        for nome, dados in self.xml.items():
            raiz = etree.fromstring(dados)
            mesclar_xml(raiz, reg, faltando)
            saida[nome] = raiz
        return saida

    def texto(self, reg: Registro) -> list[str]:
        """Parágrafos do corpo mesclado (para a prévia)."""
        from .dados import texto_odf
        raiz = self.mesclar(reg, set())["content.xml"]
        corpo = raiz.find(f"{q('office', 'body')}/{q('office', 'text')}")
        if corpo is None:
            return []
        saida = []
        for el in corpo.iter(*PARAGRAFOS, q("table", "table-row")):
            if el.tag == q("table", "table-row"):
                continue
            # parágrafos dentro de outros parágrafos (caixas de texto) já vieram juntos
            if any(a.tag in PARAGRAFOS for a in el.iterancestors()):
                continue
            saida.append(texto_odf(el))
        return saida

    def _gravar_zip(self, destino, xmls: dict):
        with zipfile.ZipFile(destino, "w") as z:
            for info, dados in self.entradas:
                if info.filename in xmls:
                    dados = etree.tostring(xmls[info.filename], xml_declaration=True,
                                           encoding="UTF-8")
                if info.filename == "mimetype":
                    z.writestr(info, dados, compress_type=zipfile.ZIP_STORED)
                else:
                    z.writestr(info, dados, compress_type=zipfile.ZIP_DEFLATED)

    def gerar(self, destino, reg: Registro, faltando: set):
        self._gravar_zip(destino, self.mesclar(reg, faltando))

    def gerar_unico(self, destino, registros, faltando: set, progresso=None):
        """Um único ODT com todos os registros, cada um começando numa página nova."""
        base = None
        corpo = None
        for n, reg in enumerate(registros):
            xmls = self.mesclar(reg, faltando)
            texto = xmls["content.xml"].find(f"{q('office', 'body')}/{q('office', 'text')}")
            if texto is None:
                raise ErroModelo(T("O modelo não é um documento de texto."))
            for el in texto.iter():
                el.attrib.pop(q("xml", "id"), None)
            if base is None:
                base, corpo = xmls, texto
            else:
                filhos = [c for c in texto if c.tag not in DECLARACOES]
                if filhos:
                    _quebra_de_pagina(base["content.xml"], filhos[0], n)
                corpo.extend(filhos)
            if progresso:
                progresso(n + 1)
        if base is None:
            raise ErroModelo(T("Nenhum registro selecionado."))
        self._gravar_zip(destino, base)


def _quebra_de_pagina(raiz, el, n):
    """Faz o elemento (parágrafo ou tabela) começar numa página nova."""
    if el.tag in PARAGRAFOS:
        familia, props = "paragraph", "paragraph-properties"
    elif el.tag == q("table", "table"):
        familia, props = "table", "table-properties"
    else:
        novo = etree.Element(q("text", "p"))
        el.addprevious(novo)
        el, familia, props = novo, "paragraph", "paragraph-properties"
    attr = q("text" if familia == "paragraph" else "table", "style-name")
    atual = el.get(attr)
    auto = raiz.find(q("office", "automatic-styles"))
    if auto is None:
        auto = etree.SubElement(raiz, q("office", "automatic-styles"))
        raiz.insert(1, auto)
    estilo = None
    if atual:
        for s in auto.findall(q("style", "style")):
            if s.get(q("style", "name")) == atual and s.get(q("style", "family")) == familia:
                estilo = copy.deepcopy(s)
                break
    if estilo is None:
        estilo = etree.Element(q("style", "style"))
        estilo.set(q("style", "family"), familia)
        if atual:
            estilo.set(q("style", "parent-style-name"), atual)
    nome = f"MalaDiretaQuebra{n}"
    estilo.set(q("style", "name"), nome)
    p = estilo.find(q("style", props))
    if p is None:
        p = etree.SubElement(estilo, q("style", props))
    p.set(q("fo", "break-before"), "page")
    auto.append(estilo)
    el.set(attr, nome)


# ---------------------------------------------------------------- PDF

def soffice():
    return shutil.which("soffice") or shutil.which("libreoffice")


def converter_pdf(arquivos, pasta_saida):
    """Converte ODTs em PDF com o LibreOffice (perfil próprio, sem atrapalhar o que estiver aberto)."""
    prog = soffice()
    if not prog:
        raise ErroModelo(T("O LibreOffice não foi encontrado; não dá para gerar PDF de um modelo ODT."))
    perfil = tempfile.mkdtemp(prefix="maladireta-lo-")
    try:
        for i in range(0, len(arquivos), 50):
            cmd = [prog, f"-env:UserInstallation=file://{perfil}", "--headless",
                   "--convert-to", "pdf", "--outdir", pasta_saida, *arquivos[i:i + 50]]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            if r.returncode != 0:
                raise ErroModelo(T("O LibreOffice falhou ao converter:\n") + r.stderr.strip())
    finally:
        shutil.rmtree(perfil, ignore_errors=True)
    faltam = [a for a in arquivos
              if not os.path.exists(os.path.join(pasta_saida,
                                                 os.path.splitext(os.path.basename(a))[0] + ".pdf"))]
    if faltam:
        raise ErroModelo(T("O LibreOffice não gerou o PDF de: ") + ", ".join(faltam))


# ---------------------------------------------------------------- vários por página

def _num(v):
    return f"{max(v, 0):.2f}mm"


def _estilo(auto, nome, familia, filho, attrs, pai_attrs=None):
    s = etree.SubElement(auto, q("style", "style"))
    s.set(q("style", "name"), nome)
    s.set(q("style", "family"), familia)
    for k, v in (pai_attrs or {}).items():
        s.set(k, v)
    p = etree.SubElement(s, q("style", filho))
    for k, v in attrs.items():
        p.set(k, v)
    return s


def _ajustar_pagina(estilos, lay):
    """Página do tamanho do layout, margens da grade, sem cabeçalho/rodapé."""
    direita = lay.pagina_l - lay.margem_esq - lay.largura_grade() - 0.05
    baixo = lay.pagina_a - lay.margem_sup - lay.altura_grade() - 1.0   # ver gerar_etiquetas
    for props in estilos.iter(q("style", "page-layout-properties")):
        props.set(q("fo", "page-width"), _num(lay.pagina_l))
        props.set(q("fo", "page-height"), _num(lay.pagina_a))
        props.set(q("style", "print-orientation"),
                  "landscape" if lay.pagina_l > lay.pagina_a else "portrait")
        props.set(q("fo", "margin-top"), _num(lay.margem_sup))
        props.set(q("fo", "margin-left"), _num(lay.margem_esq))
        props.set(q("fo", "margin-right"), _num(direita))
        props.set(q("fo", "margin-bottom"), _num(baixo))
        for k in ("margin", "padding", "padding-top", "padding-bottom", "padding-left",
                  "padding-right", "border"):
            props.attrib.pop(q("fo", k), None)
    for mp in estilos.iter(q("style", "master-page")):
        for filho in list(mp):
            nome = etree.QName(filho).localname
            if nome.startswith(("header", "footer")):
                mp.remove(filho)


def gerar_etiquetas(modelo: "ModeloODT", destino, paginas, lay, faltando: set, progresso=None):
    """ODT com as folhas de etiquetas: uma tabela por folha, uma célula por etiqueta.

    O conteúdo do modelo (o corpo do documento) é o conteúdo de UMA etiqueta.
    """
    raiz = etree.fromstring(modelo.xml["content.xml"])
    corpo = raiz.find(f"{q('office', 'body')}/{q('office', 'text')}")
    if corpo is None:
        raise ErroModelo(TB("O modelo não é um documento de texto."))
    for c in list(corpo):
        if c.tag not in DECLARACOES:
            corpo.remove(c)
    auto = raiz.find(q("office", "automatic-styles"))
    if auto is None:
        auto = etree.Element(q("office", "automatic-styles"))
        corpo.getparent().addprevious(auto)

    TB, S, FO = (lambda n: q("table", n)), (lambda n: q("style", n)), (lambda n: q("fo", n))
    larg = _num(lay.largura_grade())
    _estilo(auto, "MDEtqTabela", "table", "table-properties",
            {S("width"): larg, TB("align"): "left", FO("margin-left"): "0mm",
             FO("margin-top"): "0mm", FO("margin-bottom"): "0mm"})
    _estilo(auto, "MDEtqTabelaQ", "table", "table-properties",
            {S("width"): larg, TB("align"): "left", FO("margin-left"): "0mm",
             FO("margin-top"): "0mm", FO("margin-bottom"): "0mm", FO("break-before"): "page"})
    _estilo(auto, "MDEtqCol", "table-column", "table-column-properties",
            {S("column-width"): _num(lay.etq_l)})
    _estilo(auto, "MDEtqColG", "table-column", "table-column-properties",
            {S("column-width"): _num(lay.espaco_h)})
    # sem 1 mm de folga embaixo, o Writer manda a última linha para outra página:
    # nas folhas que vão até a borda, cada linha fica um tiquinho mais baixa
    sobra = lay.pagina_a - lay.margem_sup - lay.altura_grade()
    alt_linha = lay.etq_a - max(0.0, 1.0 - sobra) / max(lay.linhas, 1)
    _estilo(auto, "MDEtqLin", "table-row", "table-row-properties",
            {S("row-height"): _num(alt_linha), FO("keep-together"): "always"})
    _estilo(auto, "MDEtqLinG", "table-row", "table-row-properties",
            {S("row-height"): _num(lay.espaco_v), FO("keep-together"): "always"})
    borda = "0.1mm solid #9a9a9a" if lay.contorno else "none"
    _estilo(auto, "MDEtqCel", "table-cell", "table-cell-properties",
            {S("vertical-align"): "middle" if lay.centralizar else "top",
             FO("padding"): _num(lay.recuo), FO("border"): borda})
    _estilo(auto, "MDEtqCelG", "table-cell", "table-cell-properties",
            {FO("padding"): "0mm", FO("border"): "none"})
    s = _estilo(auto, "MDEtqVazio", "paragraph", "paragraph-properties",
                {FO("margin-top"): "0mm", FO("margin-bottom"): "0mm", FO("line-height"): "0.1mm"})
    t = etree.SubElement(s, S("text-properties"))
    t.set(FO("font-size"), "1pt")

    def vazio(estilo_cel):
        cel = etree.Element(TB("table-cell"))
        cel.set(TB("style-name"), estilo_cel)
        p = etree.SubElement(cel, q("text", "p"))
        p.set(q("text", "style-name"), "MDEtqVazio")
        return cel

    cache = {}

    def conteudo(reg):
        if id(reg) not in cache:
            r = etree.fromstring(modelo.xml["content.xml"])
            mesclar_xml(r, reg, faltando)
            c = r.find(f"{q('office', 'body')}/{q('office', 'text')}")
            filhos = [f for f in c if f.tag not in DECLARACOES]
            for f in filhos:
                for el in f.iter():
                    el.attrib.pop(q("xml", "id"), None)
            cache.clear()               # só guarda o último (cópias seguidas)
            cache[id(reg)] = filhos
        return [copy.deepcopy(f) for f in cache[id(reg)]]

    gap_h, gap_v = lay.espaco_h > 0.05, lay.espaco_v > 0.05
    for n, pagina in enumerate(paginas):
        tab = etree.SubElement(corpo, TB("table"))
        tab.set(TB("name"), f"Etiquetas{n + 1}")
        tab.set(TB("style-name"), "MDEtqTabelaQ" if n else "MDEtqTabela")
        for c in range(lay.colunas):
            if c and gap_h:
                etree.SubElement(tab, TB("table-column")).set(TB("style-name"), "MDEtqColG")
            etree.SubElement(tab, TB("table-column")).set(TB("style-name"), "MDEtqCol")
        for r in range(lay.linhas):
            if r and gap_v:
                tr = etree.SubElement(tab, TB("table-row"))
                tr.set(TB("style-name"), "MDEtqLinG")
                for c in range(lay.colunas * 2 - 1 if gap_h else lay.colunas):
                    tr.append(vazio("MDEtqCelG"))
            tr = etree.SubElement(tab, TB("table-row"))
            tr.set(TB("style-name"), "MDEtqLin")
            for c in range(lay.colunas):
                if c and gap_h:
                    tr.append(vazio("MDEtqCelG"))
                reg = pagina[r * lay.colunas + c]
                if reg is None:
                    tr.append(vazio("MDEtqCel"))
                    continue
                cel = etree.SubElement(tr, TB("table-cell"))
                cel.set(TB("style-name"), "MDEtqCel")
                cel.set(q("office", "value-type"), "string")
                filhos = conteudo(reg) or [etree.Element(q("text", "p"))]
                cel.extend(filhos)
        if progresso:
            progresso(n + 1)
    if not paginas:
        raise ErroModelo(T("Nenhum registro selecionado."))
    # o Writer sempre tem um parágrafo depois da última tabela: que seja quase invisível
    etree.SubElement(corpo, q("text", "p")).set(q("text", "style-name"), "MDEtqVazio")
    estilos = etree.fromstring(modelo.xml["styles.xml"]) if "styles.xml" in modelo.xml else None
    xmls = {"content.xml": raiz}
    if estilos is not None:
        _ajustar_pagina(estilos, lay)
        xmls["styles.xml"] = estilos
    modelo._gravar_zip(destino, xmls)
