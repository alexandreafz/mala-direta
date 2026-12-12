"""Vários registros por página: etiquetas, cartões, crachás.

Todas as medidas em milímetros.
"""

import json
import math
import re
import zipfile
from dataclasses import asdict, dataclass, fields

from .traducao import T
from lxml import etree

NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "style": "urn:oasis:names:tc:opendocument:xmlns:style:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "fo": "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0",
}


def q(prefixo, nome):
    return "{%s}%s" % (NS[prefixo], nome)


PAPEIS = {"A4": (210.0, 297.0), "Carta": (215.9, 279.4), "Ofício": (215.9, 355.6),
          "A5": (148.0, 210.0), "A3": (297.0, 420.0)}


@dataclass
class Layout:
    nome: str = "Personalizado"
    pagina_l: float = 210.0
    pagina_a: float = 297.0
    margem_sup: float = 10.0
    margem_esq: float = 10.0
    etq_l: float = 90.0
    etq_a: float = 50.0
    espaco_h: float = 0.0      # entre colunas
    espaco_v: float = 0.0      # entre linhas
    colunas: int = 2
    linhas: int = 5
    recuo: float = 3.0         # margem interna do conteúdo
    centralizar: bool = True   # conteúdo no meio da etiqueta (vertical)
    reduzir: bool = True       # diminuir o conteúdo que não couber (editor interno)
    contorno: bool = False     # desenhar a borda (linha de corte)

    @property
    def por_pagina(self):
        return max(self.colunas, 0) * max(self.linhas, 0)

    def largura_grade(self):
        return self.colunas * self.etq_l + (self.colunas - 1) * self.espaco_h

    def altura_grade(self):
        return self.linhas * self.etq_a + (self.linhas - 1) * self.espaco_v

    def posicoes(self):
        """Canto superior esquerdo de cada etiqueta, por linha (esquerda → direita)."""
        return [(self.margem_esq + c * (self.etq_l + self.espaco_h),
                 self.margem_sup + r * (self.etq_a + self.espaco_v))
                for r in range(self.linhas) for c in range(self.colunas)]

    def calcular_grade(self):
        """Quantas colunas e linhas cabem na página com as margens atuais."""
        def cabe(total, margem, tam, esp):
            if tam <= 0:
                return 0
            return max(int(math.floor((total - margem + esp + 1e-6) / (tam + esp))), 0)
        self.colunas = max(cabe(self.pagina_l, self.margem_esq, self.etq_l, self.espaco_h), 1)
        self.linhas = max(cabe(self.pagina_a, self.margem_sup, self.etq_a, self.espaco_v), 1)

    def centralizar_na_pagina(self):
        self.margem_esq = round(max((self.pagina_l - self.largura_grade()) / 2, 0), 2)
        self.margem_sup = round(max((self.pagina_a - self.altura_grade()) / 2, 0), 2)

    def problemas(self):
        p = []
        if self.por_pagina <= 0 or self.etq_l <= 0 or self.etq_a <= 0:
            p.append(T("tamanho, colunas ou linhas inválidos"))
        if self.margem_esq + self.largura_grade() > self.pagina_l + 0.05:
            p.append(T("as colunas passam da largura da página em {0:.1f} mm").format(
                self.margem_esq + self.largura_grade() - self.pagina_l))
        if self.margem_sup + self.altura_grade() > self.pagina_a + 0.05:
            p.append(T("as linhas passam da altura da página em {0:.1f} mm").format(
                self.margem_sup + self.altura_grade() - self.pagina_a))
        if 2 * self.recuo >= min(self.etq_l, self.etq_a):
            p.append(T("a margem interna é grande demais para a etiqueta"))
        return p

    def para_dict(self):
        return asdict(self)

    @classmethod
    def de_dict(cls, d):
        nomes = {f.name: f.type for f in fields(cls)}
        conv = {"float": float, "int": int, "bool": bool, "str": str}
        args = {}
        for k, v in d.items():
            if k in nomes:
                tipo = nomes[k] if isinstance(nomes[k], str) else nomes[k].__name__
                args[k] = conv[tipo](v)
        return cls(**args)


def _pimaco(nome, papel, sup, esq, larg, alt, eh, ev, col, lin, recuo=2.0):
    pl, pa = PAPEIS[papel]
    return Layout(nome, pl, pa, sup, esq, larg, alt, eh, ev, col, lin, recuo,
                  centralizar=True, reduzir=True, contorno=False)


PREDEFINIDOS = [
    # medidas do arquivo A4363.pmc do editor da Pimaco
    _pimaco(T("Pimaco A4363 — A4, 2×7, 99,0 × 38,1 mm"), "A4", 15.2, 4.7, 99.0, 38.1, 2.6, 0.0, 2, 7, 3.0),
    _pimaco(T("Pimaco 6180 — Carta, 3×10, 66,7 × 25,4 mm"), "Carta", 12.7, 4.8, 66.7, 25.4, 3.2, 0.0, 3, 10),
    Layout(T("Cartão de visita 90 × 50 mm — A4, 2×5"), 210, 297, 23.5, 15.0, 90, 50, 0, 0, 2, 5, 4,
           True, True, True),
    Layout(T("Cartão 4 por folha (A6) — A4, 2×2"), 210, 297, 0, 0, 105, 148.5, 0, 0, 2, 2, 8,
           True, True, True),
    Layout(T("Meia folha (A5 deitado) — A4, 1×2"), 210, 297, 0, 0, 210, 148.5, 0, 0, 1, 2, 12,
           False, True, True),
    Layout(T("Crachá 90 × 60 mm — A4, 2×4"), 210, 297, 28.5, 15.0, 90, 60, 0, 0, 2, 4, 5,
           True, True, True),
]


# ---------------------------------------------------------------- distribuição

def distribuir(registros, por_pagina, pular=0, copias=1):
    """Lista de páginas; cada página é uma lista de por_pagina itens (registro ou None)."""
    itens = [None] * max(pular, 0)
    for r in registros:
        itens.extend([r] * max(copias, 1))
    if por_pagina <= 0:
        return []
    paginas = [itens[i:i + por_pagina] for i in range(0, len(itens), por_pagina)]
    if paginas:
        paginas[-1] += [None] * (por_pagina - len(paginas[-1]))
    return paginas


# ---------------------------------------------------------------- importação

def importar_pmc(caminho) -> Layout:
    """Arquivo .pmc do editor online da Pimaco (medidas em cm)."""
    with open(caminho, encoding="utf-8") as f:
        d = json.load(f)
    cfg = d.get("config", d)
    pg = cfg["page"]
    tag = cfg["tags"][0]
    lay = Layout(
        nome="Pimaco " + re.sub(r"\.pmc$", "", caminho.rsplit("/", 1)[-1], flags=re.I),
        pagina_l=float(pg.get("width", 21)) * 10, pagina_a=float(pg.get("height", 29.7)) * 10,
        margem_sup=float(pg.get("paddingTop", 0)) * 10, margem_esq=float(pg.get("paddingLeft", 0)) * 10,
        etq_l=float(tag["width"]) * 10, etq_a=float(tag["height"]) * 10,
        espaco_h=float(tag.get("margimRight", tag.get("marginRight", 0))) * 10,
        espaco_v=float(tag.get("margimBottom", tag.get("marginBottom", 0))) * 10,
        recuo=3.0)
    for campo in ("pagina_l", "pagina_a", "margem_sup", "margem_esq", "etq_l", "etq_a",
                  "espaco_h", "espaco_v"):
        setattr(lay, campo, round(getattr(lay, campo), 2))
    lay.calcular_grade()
    return lay


def mm(valor) -> float:
    """'1.52cm', '15mm', '0.5in', '12pt' → milímetros."""
    if not valor:
        return 0.0
    m = re.fullmatch(r"\s*(-?[\d.]+)\s*(mm|cm|in|pt|pc|px)?\s*", valor)
    if not m:
        return 0.0
    n = float(m.group(1))
    return round(n * {"mm": 1, "cm": 10, "in": 25.4, "pt": 25.4 / 72, "pc": 25.4 / 6,
                      "px": 25.4 / 96, None: 1}[m.group(2)], 2)


def importar_odt(caminho) -> Layout:
    """Lê o layout de um ODT de etiquetas feito com uma tabela (página + 1ª tabela)."""
    with zipfile.ZipFile(caminho) as z:
        estilos = etree.fromstring(z.read("styles.xml"))
        conteudo = etree.fromstring(z.read("content.xml"))
    # página: a do estilo de página "Standard" ou a primeira
    layouts = {pl.get(q("style", "name")): pl for pl in estilos.iter(q("style", "page-layout"))}
    pl = None
    for mp in estilos.iter(q("style", "master-page")):
        pl = layouts.get(mp.get(q("style", "page-layout-name")))
        if pl is not None:
            break
    if pl is None and layouts:
        pl = next(iter(layouts.values()))
    props = pl.find(q("style", "page-layout-properties")) if pl is not None else None
    g = (lambda k: props.get(q("fo", k)) if props is not None else None)
    lay = Layout(nome=caminho.rsplit("/", 1)[-1].rsplit(".", 1)[0],
                 pagina_l=mm(g("page-width")) or 210, pagina_a=mm(g("page-height")) or 297,
                 margem_sup=mm(g("margin-top")), margem_esq=mm(g("margin-left")))

    tabela = next(conteudo.iter(q("table", "table")), None)
    if tabela is None:
        raise ValueError(T("o documento não tem uma tabela de etiquetas"))
    est = {}
    for s in conteudo.iter(q("style", "style")):
        est[(s.get(q("style", "family")), s.get(q("style", "name")))] = s

    def prop(familia, nome, filho, attr, ns="style"):
        s = est.get((familia, nome))
        if s is None:
            return None
        p = s.find(q("style", filho))
        return p.get(q(ns, attr)) if p is not None else None

    larguras = []
    for col in tabela.iter(q("table", "table-column")):
        w = mm(prop("table-column", col.get(q("table", "style-name")), "table-column-properties",
                    "column-width"))
        larguras += [w] * int(col.get(q("table", "number-columns-repeated"), "1"))
    alturas = []
    celula = None
    for tr in tabela.iter(q("table", "table-row")):
        nome = tr.get(q("table", "style-name"))
        h = mm(prop("table-row", nome, "table-row-properties", "row-height")
               or prop("table-row", nome, "table-row-properties", "min-row-height"))
        alturas += [h] * int(tr.get(q("table", "number-rows-repeated"), "1"))
        if celula is None:
            celula = tr.find(q("table", "table-cell"))
    if not larguras or not alturas:
        raise ValueError(T("não foi possível ler as medidas da tabela"))
    lay.etq_l = max(larguras)
    etq = [w for w in larguras if abs(w - lay.etq_l) < 0.5]
    gaps = [w for w in larguras if abs(w - lay.etq_l) >= 0.5]
    lay.colunas = len(etq)
    lay.espaco_h = gaps[0] if gaps and lay.colunas > 1 else 0.0
    lay.etq_a = max(alturas)
    etq = [h for h in alturas if abs(h - lay.etq_a) < 0.5]
    gaps = [h for h in alturas if abs(h - lay.etq_a) >= 0.5]
    lay.linhas = len(etq)
    lay.espaco_v = gaps[0] if gaps and lay.linhas > 1 else 0.0
    margem = mm(prop("table", tabela.get(q("table", "style-name")), "table-properties",
                     "margin-left", "fo"))
    lay.margem_esq = round(lay.margem_esq + margem, 2)
    if celula is not None:
        lay.recuo = mm(prop("table-cell", celula.get(q("table", "style-name")),
                            "table-cell-properties", "padding-left", "fo")) or lay.recuo
    return lay


def achar_layout(texto) -> Layout:
    """Layout por arquivo (.pmc/.odt) ou por parte do nome de uma folha pronta (ex.: A4363)."""
    import os
    if os.path.exists(texto):
        return importar_pmc(texto) if texto.lower().endswith(".pmc") else importar_odt(texto)
    for l in PREDEFINIDOS:
        if texto.casefold() in l.nome.casefold():
            return Layout.de_dict(l.para_dict())
    raise ValueError(T("folha não encontrada: {0} (prontas: {1})").format(
        texto, "; ".join(l.nome for l in PREDEFINIDOS)))
