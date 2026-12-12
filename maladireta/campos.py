"""Campos de mesclagem: «Nome» ou {{Nome}} no modelo."""

from .traducao import T
import re
import unicodedata

# «Campo»  ou  {{Campo}}
_EXCLUIR = "\n\u2028\u2029"
PADRAO = re.compile(f"«\\s*([^«»\\s{_EXCLUIR}][^«»{_EXCLUIR}]*?)\\s*»"
                    f"|\\{{\\{{\\s*([^{{}}\\s{_EXCLUIR}][^{{}}{_EXCLUIR}]*?)\\s*\\}}\\}}")

# caracteres que o XML não aceita (fora \t \n \r)
_CONTROLE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def chave(nome: str) -> str:
    """Forma normalizada do nome do campo: sem diferença de maiúsculas e espaços."""
    nome = unicodedata.normalize("NFC", nome)
    return " ".join(nome.split()).casefold()


def nome_do_campo(m: re.Match) -> str:
    return m.group(1) if m.group(1) is not None else m.group(2)


def limpar(valor: str) -> str:
    return _CONTROLE.sub("", valor.replace("\r\n", "\n").replace("\r", "\n"))


class Registro:
    """Valores de uma linha da base, procurados pelo nome normalizado do campo."""

    def __init__(self, colunas, valores, numero=1):
        self.numero = numero
        self.valores = {}
        for c, v in zip(colunas, valores):
            self.valores.setdefault(chave(c), limpar(v))
        self.valores.setdefault("#", str(numero))

    def get(self, nome):
        return self.valores.get(chave(nome))


def substituir_texto(texto: str, reg: Registro, faltando: set | None = None) -> str:
    """Troca os campos de um texto simples (usado no nome dos arquivos)."""

    def troca(m):
        v = reg.get(nome_do_campo(m))
        if v is None:
            if faltando is not None:
                faltando.add(nome_do_campo(m))
            return m.group(0)
        return v

    return PADRAO.sub(troca, texto)


def campos_no_texto(texto: str) -> list[str]:
    vistos, saida = set(), []
    for m in PADRAO.finditer(texto):
        n = nome_do_campo(m)
        if chave(n) not in vistos:
            vistos.add(chave(n))
            saida.append(n)
    return saida


def nome_de_arquivo(texto: str) -> str:
    texto = texto.replace("\n", " ").replace("/", "-").replace("\\", "-")
    texto = re.sub(r'[<>:"|?*\x00-\x1f]', "", texto).strip(" .")
    return texto[:150] or T("registro")
