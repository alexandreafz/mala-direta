"""Idioma da interface: português (a chave) ou inglês.

MALADIRETA_IDIOMA=pt|en força; senão segue o idioma do sistema.
"""

import os


def _detectar():
    forcado = os.environ.get("MALADIRETA_IDIOMA", "").strip().lower()
    if forcado in ("pt", "en"):
        return forcado
    for var in ("LC_ALL", "LC_MESSAGES", "LANGUAGE", "LANG"):
        v = os.environ.get(var, "")
        if v:
            return "pt" if v.lower().startswith("pt") else "en"
    return "pt"


IDIOMA = _detectar()

EN = {
    # ---------------------------------------------------------- geral
    "Mala Direta": "Mala Direta",
    "Mala direta com Qt6": "Mail merge with Qt6",
    "Sair": "Quit",
    "&Arquivo": "&File", "A&juda": "&Help", "&Ajuda": "&Help", "Página do &projeto": "&Project page",
    "&Licença…": "&License…", "&Sobre o {0}…": "&About {0}…", "Ajuda — {0}": "Help — {0}",
    "Licença — {0}": "License — {0}", "Sobre o {0}": "About {0}", "Licença": "License",
    "Página do projeto": "Project page", "<p>Autor: {0} · Licença MIT</p>": "<p>Author: {0} · MIT License</p>",
    "Cartas, etiquetas, cartões e crachás personalizados a partir de uma base de dados em CSV, "
    "planilha ODS ou tabela de um documento ODT.":
        "Personalized letters, labels, cards and badges from a data source in CSV, "
        "an ODS spreadsheet or a table in an ODT document.",
    "&Abrir base de dados…": "&Open data source…",
    # ---------------------------------------------------------- abas
    "1. Dados": "1. Data", "2. Modelo": "2. Template", "3. Página": "3. Page",
    "4. Prévia": "4. Preview", "5. Gerar": "5. Generate",
    # ---------------------------------------------------------- Dados
    "Bases de dados (*.csv *.tsv *.txt *.ods *.odt);;CSV (*.csv *.tsv *.txt);;Planilha ODS (*.ods);;"
    "Documento ODT com tabela (*.odt);;Todos os arquivos (*)":
        "Data sources (*.csv *.tsv *.txt *.ods *.odt);;CSV (*.csv *.tsv *.txt);;ODS spreadsheet (*.ods);;"
        "ODT document with a table (*.odt);;All files (*)",
    "Nenhuma base aberta (CSV, ODS ou ODT com tabela)": "No data source open (CSV, ODS or ODT with a table)",
    "Abrir base…": "Open data…", "Recarregar": "Reload", "Ler o arquivo de novo": "Read the file again",
    "Base de dados:": "Data source:", "Tabela / planilha:": "Table / sheet:",
    "A primeira linha tem os nomes dos campos": "The first row has the field names",
    "Filtrar registros (procura em todas as colunas)…": "Filter records (searches all columns)…",
    "Marcar visíveis": "Check visible", "Desmarcar visíveis": "Uncheck visible", "Inverter": "Invert",
    "Abrir base de dados": "Open data source",
    "Não foi possível ler a base:\n{0}\n\n{1}": "Could not read the data source:\n{0}\n\n{1}",
    "{0}  ({1} registros)": "{0}  ({1} records)",
    "{0} registros, {1} marcados para a mala direta.": "{0} records, {1} checked for the mail merge.",
    "Abra uma base de dados: CSV, planilha ODS ou documento ODT com uma tabela.":
        "Open a data source: CSV, ODS spreadsheet or ODT document with a table.",
    "Nº": "No.",
    # ---------------------------------------------------------- criar e editar a base
    "Nova base…": "New data…", "Criar uma base de dados vazia, com as colunas que você quiser":
        "Create an empty data source, with the columns you want",
    "Salvar": "Save", "Salvar a base em CSV": "Save the data as CSV",
    "Excluir linhas": "Delete rows",
    "Dois cliques editam · Enter: linha de baixo (ou nova) · Shift+Enter: quebra":
        "Double-click to edit · Enter: row below (or new) · Shift+Enter: line break",
    "Adicionar uma linha (registro)": "Add a row (record)", "Excluir as linhas selecionadas": "Delete the selected rows",
    "Adicionar uma coluna (campo)": "Add a column (field)", "Renomear coluna…": "Rename column…",
    "Renomear a coluna atual (ou dois cliques no título)": "Rename the current column (or double-click its title)",
    "Excluir coluna": "Delete column", "Excluir a coluna atual": "Delete the current column",
    "Para editar, dois cliques na célula. Enter vai para a linha de baixo (na última, cria uma nova); Shift+Enter quebra a linha.":
        "To edit, double-click a cell. Enter goes to the row below (on the last one, adds a new row); Shift+Enter adds a line break.",
    "Ver na prévia": "Show in preview", "Adicionar linha": "Add row", "Adicionar coluna…": "Add column…",
    "Salve as alterações da base antes de mudar esta opção.": "Save the data changes before changing this option.",
    "Abra uma base de dados (CSV, planilha ODS ou documento ODT com uma tabela) ou crie uma nova.":
        "Open a data source (CSV, ODS spreadsheet or ODT document with a table) or create a new one.",
    "— alterações não salvas": "— unsaved changes", "(nova base, ainda não salva)": "(new data, not saved yet)",
    "A base de dados foi alterada. Salvar em CSV?": "The data was changed. Save it as CSV?",
    "Nova base de dados": "New data source", "Nomes das colunas (campos), separados por vírgula:":
        "Column (field) names, separated by commas:",
    "Nome, Endereço, Cidade, CEP": "Name, Address, City, ZIP", "Nova base": "New data",
    "Não há base para salvar. Crie uma com “Nova base…”.": "There is no data to save. Create it with “New data…”.",
    "base": "data", "Salvar base de dados": "Save data source", "CSV (*.csv)": "CSV (*.csv)",
    "Base salva em {0}": "Data saved to {0}", "Excluir {0} linhas?": "Delete {0} rows?",
    "Nome da coluna:": "Column name:", "Já existe uma coluna chamada “{0}”.": "There is already a column named “{0}”.",
    "Adicionar coluna": "Add column", "Renomear coluna": "Rename column",
    "Clique numa célula da coluna que quer mudar.": "Click a cell in the column you want to change.",
    "A base precisa de pelo menos uma coluna.": "The data needs at least one column.",
    "Excluir a coluna “{0}” e todos os seus dados?": "Delete the column “{0}” and all its data?",
    # ---------------------------------------------------------- Modelo
    "<p>«Nome»</p><p></p><p>Prezado(a) «Nome»,</p><p>(escreva aqui o texto da carta)</p><p></p>"
    "<p>Atenciosamente,</p>":
        "<p>«Name»</p><p></p><p>Dear «Name»,</p><p>(write the letter here)</p><p></p><p>Sincerely,</p>",
    "Escrever o modelo aqui (editor interno)": "Write the template here (built-in editor)",
    "Usar um documento ODT do LibreOffice Writer como modelo": "Use a LibreOffice Writer ODT document as template",
    "Novo modelo": "New template", "Abrir modelo (HTML)…": "Open template (HTML)…",
    "Salvar modelo": "Save template", "Salvar modelo como…": "Save template as…",
    "Desfazer": "Undo", "Refazer": "Redo", "Negrito": "Bold", "Itálico": "Italic", "Sublinhado": "Underline",
    "Cor do texto…": "Text color…", "Cor do texto": "Text color",
    "Alinhar à esquerda": "Align left", "Centralizar": "Center", "Alinhar à direita": "Align right",
    "Justificar": "Justify",
    "<b>Campos da base</b>": "<b>Data fields</b>", "Campos da base": "Data fields",
    "Dois cliques para inserir o campo no texto": "Double-click to insert the field into the text",
    "Inserir campo": "Insert field",
    "Digite o nome do campo entre « e » ou entre {{ e }}. Em amarelo: campo que existe na base; "
    "em vermelho: campo que a base não tem.":
        "Type the field name between « and » or between {{ and }}. Yellow: the field exists in the data; "
        "red: the data has no such field.",
    "Modo etiquetas: o texto acima tem a largura útil da etiqueta ({0:g} mm); ele é o conteúdo de UMA etiqueta.":
        "Labels mode: the text above has the usable width of the label ({0:g} mm); it is the content of ONE label.",
    "(modelo não salvo)": "(template not saved)", " — modificado": " — modified", "Modelo: {0}{1}": "Template: {0}{1}",
    "Abrir modelo": "Open template", "Modelo (*.html *.htm *.txt);;Todos os arquivos (*)":
        "Template (*.html *.htm *.txt);;All files (*)",
    "Não foi possível abrir o modelo:\n{0}": "Could not open the template:\n{0}",
    "Não foi possível abrir o modelo:\n{0}\n\n{1}": "Could not open the template:\n{0}\n\n{1}",
    "modelo.html": "template.html", "Modelo HTML (*.html)": "HTML template (*.html)",
    "Não foi possível salvar:\n{0}": "Could not save:\n{0}",
    "O modelo do editor foi modificado. Salvar?": "The editor template was modified. Save it?",
    "Nenhum modelo ODT aberto": "No ODT template open", "Abrir modelo ODT…": "Open ODT template…",
    "Editar no LibreOffice": "Edit in LibreOffice",
    "Ler o modelo de novo depois de salvar no LibreOffice": "Read the template again after saving it in LibreOffice",
    "Modelo:": "Template:",
    "No LibreOffice Writer, escreva os campos no documento como <b>«Nome»</b> ou <b>{{Nome}}</b>, usando "
    "o mesmo nome da coluna da base (maiúsculas e minúsculas tanto faz). A formatação do documento (fontes, "
    "cabeçalho, rodapé, imagens, tabelas) é mantida. Também valem os campos de mala direta do próprio "
    "LibreOffice (Inserir ▸ Campo ▸ Banco de dados).":
        "In LibreOffice Writer, write the fields in the document as <b>«Name»</b> or <b>{{Name}}</b>, using "
        "the same name as the data column (upper or lower case does not matter). The document formatting "
        "(fonts, header, footer, images, tables) is kept. LibreOffice's own mail merge fields also work "
        "(Insert ▸ Field ▸ Database).",
    "Copiar «campo» para colar no Writer": "Copy «field» to paste into Writer",
    "Campos usados no modelo": "Fields used in the template",
    "{0} copiado — cole no LibreOffice com Ctrl+V": "{0} copied — paste it into LibreOffice with Ctrl+V",
    "Abrir modelo ODT": "Open ODT template", "Documento ODT (*.odt *.ott);;Todos os arquivos (*)":
        "ODT document (*.odt *.ott);;All files (*)",
    "   (número do registro)": "   (record number)", "   — não existe na base": "   — not in the data",
    # ---------------------------------------------------------- Prévia
    "Registro:": "Record:", "Folha:": "Sheet:",
    "Ver este registro no LibreOffice": "View this record in LibreOffice",
    "Ver as folhas no LibreOffice": "View the sheets in LibreOffice",
    "nenhum registro marcado": "no record checked",
    "de {0} marcados (linha {1} da base)": "of {0} checked (row {1} of the data)",
    "<p><i>Abra um modelo ODT na aba Modelo.</i></p>": "<p><i>Open an ODT template on the Template tab.</i></p>",
    "Abra um modelo ODT na aba Modelo.": "Open an ODT template on the Template tab.",
    "<p style='color:gray'><i>Prévia só do texto — o documento final mantém a formatação do modelo.</i></p><hr>":
        "<p style='color:gray'><i>Text-only preview — the final document keeps the template formatting.</i></p><hr>",
    "Erro: {0}": "Error: {0}",
    "Campos do modelo que não existem na base (ficam como estão): ":
        "Template fields that are not in the data (left as they are): ",
    "Layout inválido — confira a aba Página.": "Invalid layout — check the Page tab.",
    " — sem base aberta: cópias iguais": " — no data open: identical copies",
    "de {0} ({1} por folha){2}": "of {0} ({1} per sheet){2}",
    "Prévia aproximada (só o texto); o resultado usa a formatação do modelo ODT.":
        "Approximate preview (text only); the result uses the formatting of the ODT template.",
    "Campos que não existem na base: ": "Fields that are not in the data: ",
    # ---------------------------------------------------------- Gerar
    "Formato:": "Format:", "Saída:": "Output:",
    "Um arquivo só, com todos os registros (um por página)": "A single file with all records (one per page)",
    "Um arquivo só, com todas as folhas": "A single file with all sheets",
    "Um arquivo para cada registro": "One file for each record",
    "Nome do arquivo:": "File name:", "mala-direta": "mail-merge", "«#» - «Nome»": "«#» - «Name»",
    "Pode usar campos da base; «#» é o número do registro.": "You can use data fields; «#» is the record number.",
    "Nome de cada arquivo:": "Name of each file:", "Escolher…": "Choose…", "Pasta de destino:": "Output folder:",
    "Pasta de destino": "Output folder", "Abrir o resultado ao terminar": "Open the result when done",
    "Gerar mala direta": "Generate mail merge", "Imprimir…": "Print…",
    "Documento ODT (LibreOffice)": "ODT document (LibreOffice)",
    "Com modelo ODT, gere o PDF e imprima por ele.": "With an ODT template, generate the PDF and print it.",
    "nenhum (abra na aba Modelo)": "none (open it on the Template tab)", "editor interno": "built-in editor",
    "nenhuma": "none",
    "<br>Vários por página: {0} — {1} por folha, {2} folha(s), começando na etiqueta {3}, {4} cópia(s) de cada":
        "<br>Several per page: {0} — {1} per sheet, {2} sheet(s), starting at label {3}, {4} copy(ies) of each",
    " (sem base aberta: etiquetas iguais)": " (no data open: identical labels)",
    "<b>{0}</b> registro(s) marcado(s) · base: {1}<br>Modelo: {2}{3}":
        "<b>{0}</b> record(s) checked · data: {1}<br>Template: {2}{3}",
    "Nenhum registro marcado na aba Dados.": "No record checked on the Data tab.",
    "Abra a base de dados na aba Dados.": "Open the data source on the Data tab.",
    "Confira o layout na aba Página.": "Check the layout on the Page tab.",
    "Abra o modelo ODT na aba Modelo.": "Open the ODT template on the Template tab.",
    "Para gerar PDF com modelo ODT é preciso o LibreOffice.": "LibreOffice is needed to generate PDF from an ODT template.",
    "Mesclando registro {0}…": "Merging record {0}…", "Montando a folha {0}…": "Building sheet {0}…",
    "Folha {0}…": "Sheet {0}…", "Gravando…": "Writing…", "Gravando {0}": "Writing {0}",
    "Convertendo para PDF com o LibreOffice…": "Converting to PDF with LibreOffice…",
    "{0} arquivo(s) já existe(m) na pasta e será(ão) substituído(s):\n\n{1}\n\nContinuar?":
        "{0} file(s) already exist in the folder and will be replaced:\n\n{1}\n\nContinue?",
    "ERRO: {0}": "ERROR: {0}", "A geração falhou:\n\n{0}": "Generation failed:\n\n{0}",
    "\nAtenção: campos do modelo que não existem na base: ": "\nWarning: template fields that are not in the data: ",
    "\nPronto: {0} arquivo(s) em {1}": "\nDone: {0} file(s) in {1}",
    "Pronto: {0} arquivo(s) gerado(s).": "Done: {0} file(s) generated.",
    "Espere a geração terminar.": "Wait for the generation to finish.",
    # ---------------------------------------------------------- Página
    "Um registro por página (cartas, declarações, documentos)": "One record per page (letters, certificates, documents)",
    "Vários registros por página (etiquetas, cartões, crachás)": "Several records per page (labels, cards, badges)",
    "Salvar como…": "Save as…", "Excluir": "Delete", "Importar Pimaco (.pmc) ou ODT…": "Import Pimaco (.pmc) or ODT…",
    "Página": "Page", "Papel:": "Paper:", "Deitar / em pé": "Landscape / portrait",
    "Largura:": "Width:", "Altura:": "Height:", "Etiqueta / cartão": "Label / card",
    "Margem superior:": "Top margin:", "Margem esquerda:": "Left margin:",
    "Espaço entre colunas:": "Space between columns:", "Espaço entre linhas:": "Space between rows:",
    "Colunas:": "Columns:", "Linhas:": "Rows:",
    "Calcular colunas e linhas": "Calculate columns and rows",
    "Quantas cabem na página com estas medidas e margens": "How many fit on the page with these sizes and margins",
    "Centralizar na página": "Center on the page",
    "Acerta as margens para a grade ficar no meio da folha": "Sets the margins so the grid is in the middle of the sheet",
    "Conteúdo de cada etiqueta": "Content of each label", "Margem interna:": "Inner margin:",
    "Centralizar na altura": "Center vertically",
    "Diminuir o texto que não couber (editor interno)": "Shrink text that does not fit (built-in editor)",
    "Desenhar o contorno (linha de corte, para cartões em papel comum)":
        "Draw the outline (cut line, for cards on plain paper)",
    "Impressão": "Printing",
    "Para aproveitar uma folha já usada: as etiquetas antes desta ficam em branco":
        "To reuse a partly used sheet: the labels before this one stay blank",
    "Sem base de dados aberta: quantas etiquetas iguais": "With no data source open: how many identical labels",
    "Começar na etiqueta nº:": "Start at label no.:", "Cópias de cada registro:": "Copies of each record:",
    "— escolha uma folha pronta —": "— choose a ready-made sheet —", "Personalizado": "Custom",
    "<b>{0}</b> por folha ({1} × {2}), cada uma com {3:g} × {4:g} mm.":
        "<b>{0}</b> per sheet ({1} × {2}), each {3:g} × {4:g} mm.",
    "<br><span style='color:#b00020'>Atenção: ": "<br><span style='color:#b00020'>Warning: ",
    "<br><small>Na impressão, use escala 100% (sem “ajustar à página”). Teste antes numa folha comum contra "
    "a luz, sobre a folha de etiquetas.</small>":
        "<br><small>When printing, use 100% scale (no “fit to page”). Test first on plain paper held against "
        "the light over the label sheet.</small>",
    "Salvar folha": "Save sheet", "Nome desta folha:": "Name of this sheet:", " (minha)": " (mine)",
    "Excluir a folha “{0}”?": "Delete the sheet “{0}”?",
    "Importar folha de etiquetas": "Import label sheet",
    "Pimaco ou ODT de etiquetas (*.pmc *.odt *.ott);;Pimaco (*.pmc);;ODT com tabela de etiquetas (*.odt *.ott)":
        "Pimaco or label ODT (*.pmc *.odt *.ott);;Pimaco (*.pmc);;ODT with a label table (*.odt *.ott)",
    "Não foi possível ler a folha:\n{0}\n\n{1}": "Could not read the sheet:\n{0}\n\n{1}",
    "Folha importada: {0} × {1} etiquetas de {2:g} × {3:g} mm.\nUse “Salvar como…” para guardá-la na lista.":
        "Sheet imported: {0} × {1} labels of {2:g} × {3:g} mm.\nUse “Save as…” to keep it in the list.",
    # papéis e folhas prontas
    "Carta": "Letter", "Ofício": "Legal",
    "Pimaco A4363 — A4, 2×7, 99,0 × 38,1 mm": "Pimaco A4363 — A4, 2×7, 99.0 × 38.1 mm",
    "Pimaco 6180 — Carta, 3×10, 66,7 × 25,4 mm": "Pimaco 6180 — Letter, 3×10, 66.7 × 25.4 mm",
    "Cartão de visita 90 × 50 mm — A4, 2×5": "Business card 90 × 50 mm — A4, 2×5",
    "Cartão 4 por folha (A6) — A4, 2×2": "Card 4 per sheet (A6) — A4, 2×2",
    "Meia folha (A5 deitado) — A4, 1×2": "Half sheet (A5 landscape) — A4, 1×2",
    "Crachá 90 × 60 mm — A4, 2×4": "Badge 90 × 60 mm — A4, 2×4",
    "tamanho, colunas ou linhas inválidos": "invalid size, columns or rows",
    "as colunas passam da largura da página em {0:.1f} mm": "the columns exceed the page width by {0:.1f} mm",
    "as linhas passam da altura da página em {0:.1f} mm": "the rows exceed the page height by {0:.1f} mm",
    "a margem interna é grande demais para a etiqueta": "the inner margin is too large for the label",
    "o documento não tem uma tabela de etiquetas": "the document has no label table",
    "não foi possível ler as medidas da tabela": "could not read the table measurements",
    "folha não encontrada: {0} (prontas: {1})": "sheet not found: {0} (ready-made: {1})",
    # ---------------------------------------------------------- leitura e geração
    "Coluna {0}": "Column {0}", "Planilha {0}": "Sheet {0}", "Tabela {0}": "Table {0}",
    "Não é um arquivo OpenDocument válido: {0}": "Not a valid OpenDocument file: {0}",
    "A planilha não tem dados.": "The spreadsheet has no data.",
    "O documento não tem nenhuma tabela com dados.\nUse um ODT com uma tabela: a primeira linha com os "
    "nomes dos campos e uma linha por destinatário.":
        "The document has no table with data.\nUse an ODT with a table: the first row with the field "
        "names and one row per recipient.",
    "Não foi possível abrir o modelo: {0}": "Could not open the template: {0}",
    "O arquivo não é um documento ODT.": "The file is not an ODT document.",
    "O modelo não é um documento de texto.": "The template is not a text document.",
    "Nenhum registro selecionado.": "No record selected.",
    "O LibreOffice não foi encontrado; não dá para gerar PDF de um modelo ODT.":
        "LibreOffice was not found; PDF cannot be generated from an ODT template.",
    "O LibreOffice falhou ao converter:\n": "LibreOffice failed to convert:\n",
    "O LibreOffice não gerou o PDF de: ": "LibreOffice did not generate the PDF of: ",
    "não foi possível gravar {0}": "could not write {0}",
    "não foi possível abrir a impressora ou o arquivo": "could not open the printer or the file",
    "registro": "record",
    # ---------------------------------------------------------- linha de comando
    "uso: ": "usage: ", "opções": "options", "mostra esta ajuda e sai": "show this help and exit",
    "mostra a versão e sai": "show the version and exit",
    "Mala direta com Qt6: base CSV, ODS ou ODT (tabela) e modelo do editor interno (HTML) ou ODT do LibreOffice.":
        "Mail merge with Qt6: CSV, ODS or ODT (table) data and a built-in editor (HTML) or LibreOffice ODT template.",
    "Sem --gerar, abre a janela. Campos no modelo: «Nome» ou {{Nome}}; «#» = número do registro.":
        "Without --generate, opens the window. Fields in the template: «Name» or {{Name}}; «#» = record number.",
    "base de dados (.csv, .ods ou .odt com tabela)": "data source (.csv, .ods or .odt with a table)",
    "nome da planilha/tabela (padrão: a primeira)": "name of the sheet/table (default: the first one)",
    "a primeira linha da base já é um registro": "the first row of the data is already a record",
    "modelo: .odt (LibreOffice) ou .html/.txt (editor interno)": "template: .odt (LibreOffice) or .html/.txt (built-in editor)",
    "PASTA": "FOLDER", "ARQUIVO": "FILE", "NOME": "NAME", "gera sem abrir a janela, nesta pasta": "generate without opening the window, in this folder",
    "formato de saída (padrão: pdf)": "output format (default: pdf)",
    "nome do arquivo único (padrão: mala-direta)": "name of the single file (default: mail-merge)",
    "PADRAO": "PATTERN", "um arquivo por registro, com este nome (ex.: '«#» - «Nome»')":
        "one file per record, with this name (e.g. '«#» - «Name»')",
    "FOLHA": "SHEET",
    "vários por página: arquivo .pmc da Pimaco, ODT de etiquetas ou nome de uma folha pronta (ex.: A4363)":
        "several per page: Pimaco .pmc file, label ODT or name of a ready-made sheet (e.g. A4363)",
    "começar na etiqueta nº (padrão 1)": "start at label no. (default 1)",
    "cópias de cada registro (padrão 1)": "copies of each record (default 1)",
    "erro: com --folha, use --formato pdf ou odt": "error: with --sheet, use --format pdf or odt",
    "erro: com modelo ODT, use --formato pdf ou odt": "error: with an ODT template, use --format pdf or odt",
    "aviso: campos que não existem na base: ": "warning: fields that are not in the data: ",
    "erro: --gerar precisa de --modelo e de --base (ou --folha, para etiquetas iguais)":
        "error: --generate needs --template and --data (or --sheet, for identical labels)",
    "{0}  ({1} folha(s) de {2}: {3})": "{0}  ({1} sheet(s) of {2}: {3})",
    "erro: {0}": "error: {0}",
}


def T(texto: str) -> str:
    """Texto da interface no idioma escolhido (o português é a chave)."""
    return EN.get(texto, texto) if IDIOMA == "en" else texto
