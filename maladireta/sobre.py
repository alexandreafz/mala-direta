"""Sobre, licença e ajuda."""

from . import VERSAO
from .traducao import IDIOMA

NOME = "Mala Direta"
AUTOR = "Alexandre Ferreira"
AUTOR_URL = "https://github.com/alexandreafz/alexandreafz"
PROJETO_URL = "https://github.com/alexandreafz/mala-direta"

LICENCA_MIT = f"""MIT License

Copyright (c) 2026 {AUTOR} ({AUTOR_URL})

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

AJUDA_PT = f"""
<h2>{NOME} {VERSAO}</h2>
<p>Faz cartas, etiquetas, cartões e crachás personalizados, um para cada linha da base de dados.</p>
<h3>1. Dados</h3>
<p>Abra a base: <b>CSV</b> (separador e codificação detectados sozinhos), <b>planilha ODS</b> do
LibreOffice Calc ou <b>documento ODT</b> do Writer com uma <b>tabela</b>. A primeira linha tem os nomes
dos campos. Marque ou desmarque registros; o filtro procura em todas as colunas.</p>
<p>Também dá para <b>criar a base aqui</b>: “Nova base…” pede os nomes das colunas. Dois cliques numa
célula editam (Enter vai para a linha de baixo e, na última, cria uma linha nova; Shift+Enter quebra a linha); os botões e o menu do botão direito
adicionam e excluem linhas e colunas, e dois cliques no título renomeiam a coluna. “Salvar” grava em
<b>CSV</b> (bases ODS/ODT são salvas como um novo arquivo CSV).</p>
<h3>2. Modelo</h3>
<ul>
<li><b>Editor interno</b>: escreva o texto com formatação. Dois cliques num campo da lista inserem
<code>«Campo»</code>. Em amarelo, campos que existem na base; em vermelho, os que não existem.</li>
<li><b>Documento ODT</b>: no LibreOffice Writer, escreva os campos como <code>«Nome»</code> ou
<code>{{{{Nome}}}}</code>. A formatação do documento é mantida.</li>
</ul>
<p>Maiúsculas e minúsculas no nome do campo tanto faz. <code>«#»</code> é o número do registro.</p>
<h3>3. Página</h3>
<p><b>Um registro por página</b> (cartas) ou <b>vários por página</b> (etiquetas, cartões, crachás).
Escolha uma folha pronta (ex.: Pimaco A4363), importe um arquivo <code>.pmc</code> do editor online da
Pimaco ou um ODT de etiquetas feito com tabela, ou digite as medidas: papel, tamanho da etiqueta,
margens, espaços, colunas e linhas. “Salvar como…” guarda a folha na lista. “Começar na etiqueta nº”
aproveita uma folha já usada. Sem base aberta, saem etiquetas iguais (quantidade = cópias).</p>
<h3>4. Prévia</h3>
<p>Mostra registro por registro, ou folha por folha no modo vários por página.</p>
<h3>5. Gerar</h3>
<p>PDF, ODT ou HTML; um arquivo só ou um por registro, com nome tirado dos campos
(ex.: <code>«#» - «Nome»</code>). “Imprimir…” manda direto para a impressora.</p>
<p><b>Etiquetas:</b> imprima em escala 100%, sem “ajustar à página”. Teste antes numa folha comum
contra a luz, sobre a folha de etiquetas.</p>
<p>A interface segue o idioma do sistema; force com <code>MALADIRETA_IDIOMA=pt</code> ou
<code>en</code>. Linha de comando: <code>mala-direta --help</code>.</p>
"""

AJUDA_EN = f"""
<h2>{NOME} {VERSAO}</h2>
<p>Makes personalized letters, labels, cards and badges, one for each row of the data source.</p>
<h3>1. Data</h3>
<p>Open the data: <b>CSV</b> (separator and encoding detected automatically), a LibreOffice Calc
<b>ODS spreadsheet</b> or a Writer <b>ODT document</b> with a <b>table</b>. The first row has the field
names. Check or uncheck records; the filter searches all columns.</p>
<p>You can also <b>create the data here</b>: “New data…” asks for the column names. Double-click a cell
to edit it (Enter goes to the row below and, on the last row, adds a new one; Shift+Enter adds a line break); the buttons and the right-click menu add and
delete rows and columns, and double-clicking a column title renames it. “Save” writes <b>CSV</b>
(ODS/ODT data is saved as a new CSV file).</p>
<h3>2. Template</h3>
<ul>
<li><b>Built-in editor</b>: write the formatted text. Double-click a field in the list to insert
<code>«Field»</code>. Yellow fields exist in the data; red ones do not.</li>
<li><b>ODT document</b>: in LibreOffice Writer, write the fields as <code>«Name»</code> or
<code>{{{{Name}}}}</code>. The document formatting is kept.</li>
</ul>
<p>Upper or lower case in field names does not matter. <code>«#»</code> is the record number.</p>
<h3>3. Page</h3>
<p><b>One record per page</b> (letters) or <b>several per page</b> (labels, cards, badges). Choose a
ready-made sheet (e.g. Pimaco A4363), import a <code>.pmc</code> file from Pimaco's online editor or a
label ODT made with a table, or type the measurements: paper, label size, margins, spacing, columns
and rows. “Save as…” keeps the sheet in the list. “Start at label no.” reuses a partly used sheet.
With no data open, you get identical labels (quantity = copies).</p>
<h3>4. Preview</h3>
<p>Shows record by record, or sheet by sheet in several-per-page mode.</p>
<h3>5. Generate</h3>
<p>PDF, ODT or HTML; a single file or one per record, named from the fields
(e.g. <code>«#» - «Name»</code>). “Print…” sends it straight to the printer.</p>
<p><b>Labels:</b> print at 100% scale, without “fit to page”. Test first on plain paper held against
the light over the label sheet.</p>
<p>The interface follows the system language; force it with <code>MALADIRETA_IDIOMA=en</code> or
<code>pt</code>. Command line: <code>mala-direta --help</code>.</p>
"""


def ajuda_html():
    return AJUDA_EN if IDIOMA == "en" else AJUDA_PT
