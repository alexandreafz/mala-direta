# Mala Direta

🇺🇸 [English](#english) · 🇧🇷 [Português](#português)

---

## English

### What it is

**Mala Direta** ("mail merge" in Portuguese) makes personalized letters, labels, cards and badges,
one for each row of a data source. It is written in Python with Qt 6.

- 📄 **Data source:** a **CSV** file (separator and encoding detected automatically), an **ODS**
  spreadsheet (LibreOffice Calc) or a **table inside an ODT** document (LibreOffice Writer).
- 🗂️ **Create and edit the data in the app:** a new data source with the columns you want; edit
  cells, add and delete rows and columns, rename columns, and save as **CSV**.
- ✍️ **Template:** write it in the **built-in editor** (fonts, bold, colors, alignment), or use a
  **LibreOffice Writer ODT document** with fields written as `«Name»` or `{{Name}}`. The document
  formatting is kept: header, footer, images and tables. LibreOffice's own mail merge fields also work.
- 🏷️ **Several per page:** labels, cards and badges with a fully configurable layout. You can set
  the paper, label size, margins, spacing, columns and rows.
  - Ready-made sheets are included: Pimaco A4363, Pimaco 6180, business card, A6 card, half sheet
    and badge.
  - **Import a Pimaco `.pmc` file** (from Pimaco's online label editor) or a label ODT made with a
    table.
  - Save your own sheets.
  - Start at any label, to reuse a partly used sheet, and print several copies of each record.
  - With no data source open, you get a sheet of identical labels.
- 👀 **Preview:** record by record, or sheet by sheet.
- 📤 **Output:** PDF, ODT or HTML. You get a single file, or one file per record named after the
  fields (e.g. `«#» - «Name»`). You can also print directly.
- ⌨️ **Command line:** `mala-direta --help`.

<img src="docs/page-en.png" alt="Page tab: label sheet layout (Pimaco A4363)" width="800">

<img src="docs/preview-en.png" alt="Preview of a label sheet" width="800">

<details>
<summary>More screenshots</summary>

<img src="docs/data-en.png" alt="Data tab" width="800">
<img src="docs/template-en.png" alt="Template tab with the built-in editor" width="800">
<img src="docs/generate-en.png" alt="Generate tab" width="800">
</details>

### 📥 Download (no building needed)

Download the `.deb` package from the [**latest release**][release] and install it (Debian/Ubuntu):

```sh
sudo apt install ./mala-direta_*_all.deb
```

Open **Mala Direta** from the applications menu, or run `mala-direta`.

Requires Python 3 with PyQt6 and lxml. LibreOffice is needed only to make **PDF from an ODT template**.

> [!NOTE]
> Mala Direta **has only been tested on Debian 13.8** (KDE Plasma 6). It should work on other
> distributions and versions, but they have not been tested.

**Other distributions:** install `python3`, PyQt6 and lxml with your package manager. Then download
the code ([**Code → Download ZIP**][zip] or `git clone`) and run, inside the folder:

```sh
./instalar.sh          # installs for your user: ~/.local/bin/mala-direta + applications menu entry
```

You can also run it straight from the folder with `./mala-direta`.

### Using it

1. **Data:** open the CSV, ODS or ODT file, or click **New data…** and type the column names. The
   first row has the field names. Double-click a cell to edit it (Enter goes to the row below and, on
   the last row, adds a new one; Shift+Enter adds a line break). New rows go at the bottom. Use the buttons or the right-click menu to add or delete rows and columns. **Save**
   writes CSV. Check or uncheck records; the filter searches all columns.
2. **Template:** write the text in the built-in editor and double-click a field to insert it. Or
   open an ODT made in LibreOffice Writer with the fields typed as `«Name»` or `{{Name}}`. Upper or
   lower case does not matter, and `«#»` is the record number.
3. **Page:** choose *one record per page* (letters) or *several per page* (labels, cards). For
   several per page, choose a sheet, import a Pimaco `.pmc` file or type the measurements. The
   drawing shows the sheet: labels you skip are gray, and labels that do not fit on the page are red.
4. **Preview** the result.
5. **Generate** a PDF, ODT or HTML file, or **print** it.

**Labels:** print at **100% scale**, without "fit to page". Test first on plain paper held against
the light over the label sheet.

Command line examples:

```sh
mala-direta --data recipients.csv --template letter.odt --generate ~/out
mala-direta --data recipients.ods --template label.html --sheet A4363.pmc --start 3 --generate ~/out
mala-direta --template card.odt --sheet "business card" --copies 10 --generate ~/out   # identical cards
```

The `exemplos/` folder has sample data and templates (`exemplos/en/` in English).

The interface is in English or Brazilian Portuguese, following the system language. You can force
one with `MALADIRETA_IDIOMA=en` or `MALADIRETA_IDIOMA=pt`. The **Help** menu has a quick guide, the
license and *About*.

### Building the package

```sh
packaging/build-deb.sh      # runs the tests (testes/testes.py) and makes dist/mala-direta_<version>-1_all.deb
```

### ☕ Support the project

If Mala Direta helped you, consider buying me a coffee:

<a href="https://buymeacoffee.com/alexandreafz"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy me a coffee" height="60" width="217"></a>

**Author:** Alexandre Ferreira — [github.com/alexandreafz/alexandreafz](https://github.com/alexandreafz/alexandreafz)

**License:** [MIT](LICENSE). Pimaco is a trademark of its owner; this project is not affiliated
with it and only reads the label measurements.

---

## Português

### O que é

O **Mala Direta** faz cartas, etiquetas, cartões e crachás personalizados, um para cada linha de
uma base de dados. É feito em Python com Qt 6.

- 📄 **Base de dados:** arquivo **CSV** (separador e codificação detectados sozinhos), planilha
  **ODS** (LibreOffice Calc) ou **tabela dentro de um ODT** (LibreOffice Writer).
- 🗂️ **Crie e edite a base no próprio programa:** base nova com as colunas que você quiser;
  edite células, adicione e exclua linhas e colunas, renomeie colunas e salve em **CSV**.
- ✍️ **Modelo:** escreva no **editor interno** (fonte, negrito, cores, alinhamento) ou use um
  **documento ODT do LibreOffice Writer** com os campos escritos como `«Nome»` ou `{{Nome}}`. A
  formatação do documento fica toda: cabeçalho, rodapé, imagens e tabelas. Os campos de mala direta
  do próprio LibreOffice também funcionam.
- 🏷️ **Vários por página:** etiquetas, cartões e crachás com layout todo configurável. Você define
  o papel, o tamanho da etiqueta, as margens, os espaços, as colunas e as linhas.
  - Vêm folhas prontas: Pimaco A4363, Pimaco 6180, cartão de visita, cartão A6, meia folha e crachá.
  - **Importa arquivo `.pmc` da Pimaco** (do editor online de etiquetas da Pimaco) ou um ODT de
    etiquetas feito com tabela.
  - Você pode salvar suas próprias folhas.
  - Dá para começar em qualquer etiqueta, para aproveitar uma folha já usada, e imprimir várias
    cópias de cada registro.
  - Sem base aberta, sai uma folha de etiquetas iguais.
- 👀 **Prévia:** registro por registro, ou folha por folha.
- 📤 **Saída:** PDF, ODT ou HTML. Sai um arquivo só, ou um arquivo por registro com nome tirado dos
  campos (ex.: `«#» - «Nome»`). Também dá para imprimir direto.
- ⌨️ **Linha de comando:** `mala-direta --help`.

<img src="docs/pagina-pt.png" alt="Aba Página: layout da folha de etiquetas (Pimaco A4363)" width="800">

<img src="docs/previa-pt.png" alt="Prévia de uma folha de etiquetas" width="800">

<details>
<summary>Mais capturas</summary>

<img src="docs/dados-pt.png" alt="Aba Dados" width="800">
<img src="docs/modelo-pt.png" alt="Aba Modelo com o editor interno" width="800">
<img src="docs/gerar-pt.png" alt="Aba Gerar" width="800">
</details>

### 📥 Baixar (sem compilar)

Baixe o pacote `.deb` na [**versão mais recente**][release] e instale (Debian/Ubuntu):

```sh
sudo apt install ./mala-direta_*_all.deb
```

Abra o **Mala Direta** pelo menu de aplicativos, ou rode `mala-direta`.

Requer Python 3 com PyQt6 e lxml. O LibreOffice só é preciso para gerar **PDF a partir de modelo ODT**.

> [!NOTE]
> O Mala Direta **só foi testado no Debian 13.8** (KDE Plasma 6). Em outras distribuições e versões
> deve funcionar, mas não foi testado.

**Outras distribuições:** instale `python3`, PyQt6 e lxml pelo gerenciador de pacotes. Depois baixe
o código ([**Code → Download ZIP**][zip] ou `git clone`) e rode, dentro da pasta:

```sh
./instalar.sh          # instala para o seu usuário: ~/.local/bin/mala-direta + atalho no menu
```

Também dá para rodar direto da pasta com `./mala-direta`.

### Como usar

1. **Dados:** abra o arquivo CSV, ODS ou ODT, ou clique em **Nova base…** e digite os nomes das
   colunas. A primeira linha tem os nomes dos campos. Dois cliques numa célula editam (Enter
   vai para a linha de baixo e, na última, cria uma linha nova; Shift+Enter quebra a linha). As
   linhas novas entram embaixo. Os botões e o menu do botão direito adicionam e excluem
   linhas e colunas. **Salvar** grava em CSV. Marque ou desmarque registros; o filtro procura em
   todas as colunas.
2. **Modelo:** escreva o texto no editor interno e dê dois cliques num campo para inseri-lo. Ou
   abra um ODT feito no LibreOffice Writer com os campos digitados como `«Nome»` ou `{{Nome}}`.
   Maiúsculas e minúsculas tanto faz, e `«#»` é o número do registro.
3. **Página:** escolha *um registro por página* (cartas) ou *vários por página* (etiquetas,
   cartões). No vários por página, escolha uma folha, importe um `.pmc` da Pimaco ou digite as
   medidas. O desenho mostra a folha: as etiquetas puladas ficam em cinza, e as que não cabem na
   página ficam em vermelho.
4. **Prévia** do resultado.
5. **Gerar** um arquivo PDF, ODT ou HTML, ou **imprimir**.

**Etiquetas:** imprima em **escala 100%**, sem "ajustar à página". Teste antes numa folha comum
contra a luz, sobre a folha de etiquetas.

Exemplos na linha de comando:

```sh
mala-direta --base destinatarios.csv --modelo carta.odt --gerar ~/saida
mala-direta --base destinatarios.ods --modelo etiqueta.html --folha A4363.pmc --inicio 3 --gerar ~/saida
mala-direta --modelo cartao.odt --folha "cartão de visita" --copias 10 --gerar ~/saida   # cartões iguais
```

A pasta `exemplos/` tem bases e modelos de exemplo.

A interface segue o idioma do sistema, em português ou inglês. Para forçar um deles, use
`MALADIRETA_IDIOMA=pt` ou `MALADIRETA_IDIOMA=en`. O menu **Ajuda** tem um guia rápido, a licença e
o *Sobre*.

### Gerar o pacote

```sh
packaging/build-deb.sh      # roda os testes (testes/testes.py) e gera dist/mala-direta_<versão>-1_all.deb
```

### ☕ Apoie o projeto

Se o Mala Direta te ajudou, considere me pagar um café:

<a href="https://buymeacoffee.com/alexandreafz"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Me pague um café" height="60" width="217"></a>

**Autor:** Alexandre Ferreira — [github.com/alexandreafz/alexandreafz](https://github.com/alexandreafz/alexandreafz)

**Licença:** [MIT](LICENSE). Pimaco é marca do seu dono; este projeto não tem ligação com ela e só
lê as medidas das etiquetas.

[release]: https://github.com/alexandreafz/mala-direta/releases/latest
[zip]: https://github.com/alexandreafz/mala-direta/archive/refs/heads/main.zip
