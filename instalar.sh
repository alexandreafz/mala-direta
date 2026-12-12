#!/bin/sh
# Installs Mala Direta for the current user (any distribution)
# Instala o Mala Direta para o usuário atual (qualquer distribuição)
# Needs / Precisa: python3, PyQt6, lxml (LibreOffice: PDF from ODT templates / PDF de modelos ODT)
set -e
here=$(cd "$(dirname "$0")" && pwd)
dest="$HOME/.local/share/mala-direta"
rm -rf "$dest/maladireta"
mkdir -p "$dest/maladireta" "$dest/icons" "$dest/exemplos" "$HOME/.local/bin" \
         "$HOME/.local/share/applications" "$HOME/.local/share/icons/hicolor/scalable/apps"
cp -f "$here"/maladireta/*.py "$dest/maladireta/"
cp -f "$here/icons/mala-direta.svg" "$dest/icons/"
cp -f "$here/icons/mala-direta.svg" "$HOME/.local/share/icons/hicolor/scalable/apps/"
cp -rf "$here"/exemplos/* "$dest/exemplos/"
cat > "$HOME/.local/bin/mala-direta" << EOT
#!/bin/sh
export PYTHONPATH="$dest\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m maladireta "\$@"
EOT
chmod +x "$HOME/.local/bin/mala-direta"
cp -f "$here/packaging/mala-direta.desktop" "$HOME/.local/share/applications/"
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
python3 -c "import PyQt6.QtWidgets, lxml" 2>/dev/null || \
    echo "Install PyQt6 and lxml / Instale PyQt6 e lxml (Debian/Ubuntu: sudo apt install python3-pyqt6 python3-lxml)"
echo "OK: mala-direta (~/.local/bin/mala-direta)"
