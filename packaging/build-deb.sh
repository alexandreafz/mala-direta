#!/usr/bin/env bash
#
# build-deb.sh - gera o pacote Debian do Mala Direta (Python + PyQt6, arquitetura "all")
#
# Uso:  packaging/build-deb.sh            -> dist/mala-direta_<versão>-<revisão>_all.deb
#       REVISION=2 packaging/build-deb.sh
#
# Instalar:    sudo apt install ./dist/mala-direta_<versão>-<revisão>_all.deb
# Desinstalar: sudo apt remove mala-direta

set -euo pipefail
umask 022

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STAGE="${ROOT}/build-deb/stage"
DIST="${ROOT}/dist"
PKG="mala-direta"
VERSION="$(sed -n 's/^VERSAO = "\(.*\)"/\1/p' "${ROOT}/maladireta/__init__.py")"
REVISION="${REVISION:-1}"
DEBVERSION="${VERSION}-${REVISION}"
DEBFILE="${DIST}/${PKG}_${DEBVERSION}_all.deb"

echo "-- Testando ${PKG} ${DEBVERSION}"
python3 "${ROOT}/testes/testes.py" > /dev/null 2>&1 || { echo "erro: os testes falharam (python3 testes/testes.py)"; exit 1; }

echo "-- Montando"
rm -rf "${STAGE}"
SHARE="${STAGE}/usr/share/${PKG}"
mkdir -p "${SHARE}/maladireta" "${STAGE}/usr/bin" "${STAGE}/usr/share/applications"
cp "${ROOT}"/maladireta/*.py "${SHARE}/maladireta/"
install -m 755 "${ROOT}/mala-direta" "${STAGE}/usr/bin/mala-direta"
install -m 644 "${ROOT}/packaging/mala-direta.desktop" "${STAGE}/usr/share/applications/"
mkdir -p "${SHARE}/exemplos" "${SHARE}/icons" "${STAGE}/usr/share/icons/hicolor/scalable/apps"
cp -r "${ROOT}"/exemplos/* "${SHARE}/exemplos/"
install -m 644 "${ROOT}/icons/mala-direta.svg" "${SHARE}/icons/"
install -m 644 "${ROOT}/icons/mala-direta.svg" "${STAGE}/usr/share/icons/hicolor/scalable/apps/"
mkdir -p "${STAGE}/usr/share/man/man1" "${STAGE}/usr/share/man/pt_BR/man1"
gzip -9n -c "${ROOT}/man/mala-direta.1" > "${STAGE}/usr/share/man/man1/mala-direta.1.gz"
gzip -9n -c "${ROOT}/man/mala-direta.pt_BR.1" > "${STAGE}/usr/share/man/pt_BR/man1/mala-direta.1.gz"

DOC="${STAGE}/usr/share/doc/${PKG}"
mkdir -p "${DOC}"
cp "${ROOT}/README.md" "${DOC}/"
cat > "${DOC}/copyright" << EOT
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: mala-direta

Files: *
Copyright: $(date +%Y) Alexandre Ferreira <alexandreafz@users.noreply.github.com>
License: MIT

License: MIT
 Permission is hereby granted, free of charge, to any person obtaining a copy
 of this software and associated documentation files (the "Software"), to deal
 in the Software without restriction, including without limitation the rights
 to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 copies of the Software, and to permit persons to whom the Software is
 furnished to do so, subject to the following conditions:
 .
 The above copyright notice and this permission notice shall be included in all
 copies or substantial portions of the Software.
 .
 THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
EOT
gzip -9n -c > "${DOC}/changelog.gz" << EOT
${PKG} (${DEBVERSION}) unstable; urgency=low

  * Pacote gerado por packaging/build-deb.sh.

 -- Alexandre Ferreira <alexandreafz@users.noreply.github.com>  $(date -R)
EOT

# permissões: tudo legível por todos (os arquivos de origem podem ter vindo com umask 027)
chmod -R u=rwX,go=rX "${STAGE}"
chmod 755 "${STAGE}/usr/bin/mala-direta"
if find "${STAGE}" ! -perm -o=r | grep -q .; then
    echo "erro: há arquivos sem permissão de leitura no pacote"; exit 1
fi

INSTALLED_SIZE="$(du -sk --exclude=DEBIAN "${STAGE}" | cut -f1)"
mkdir -p "${STAGE}/DEBIAN"
cat > "${STAGE}/DEBIAN/control" << EOT
Package: ${PKG}
Version: ${DEBVERSION}
Architecture: all
Maintainer: Alexandre Ferreira <alexandreafz@users.noreply.github.com>
Section: editors
Homepage: https://github.com/alexandreafz/mala-direta
Priority: optional
Installed-Size: ${INSTALLED_SIZE}
Depends: python3 (>= 3.10), python3-pyqt6, python3-lxml
Recommends: libreoffice-writer
Description: Mail merge with Qt6: letters, labels, cards and badges
 Mala Direta makes personalized documents from a data source in CSV, an ODS
 spreadsheet or a table inside an ODT document. The template is written in
 the built-in editor or is a LibreOffice Writer ODT document with fields such
 as «Name» or {{Name}}. Output in PDF, ODT or HTML, one file or one per record,
 or printed directly.
 .
 Several records per page: labels, cards and badges with a configurable
 layout, ready-made sheets (Pimaco A4363 and others), import of Pimaco .pmc
 files and label ODTs, start at any label and copies per record.
 Interface in English or Brazilian Portuguese.
EOT
cat > "${STAGE}/DEBIAN/postinst" << 'EOT'
#!/bin/sh
set -e
command -v py3compile >/dev/null 2>&1 && py3compile -q /usr/share/mala-direta/maladireta || true
EOT
cat > "${STAGE}/DEBIAN/prerm" << 'EOT'
#!/bin/sh
set -e
rm -rf /usr/share/mala-direta/maladireta/__pycache__
EOT
chmod 755 "${STAGE}/DEBIAN/postinst" "${STAGE}/DEBIAN/prerm"

mkdir -p "${DIST}"
dpkg-deb --root-owner-group -Zxz --build "${STAGE}" "${DEBFILE}" > /dev/null
echo "-- Pacote: ${DEBFILE}"
echo
echo "Instalar:    sudo apt install ${DEBFILE}"
echo "Desinstalar: sudo apt remove ${PKG}"
