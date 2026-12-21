@echo off
title Construction de MiniCAD3D.exe
cd /d "%~dp0"
echo.
echo  === Construction de MiniCAD3D.exe ===
echo.

set PY=
py -3 --version >nul 2>&1 && set PY=py -3
if not defined PY python --version >nul 2>&1 && set PY=python
if not defined PY (
  echo  Python n'est pas installe sur ce PC.
  echo  1. La page de telechargement va s'ouvrir : installez Python 3.12
  echo  2. IMPORTANT : cochez "Add python.exe to PATH" pendant l'installation
  echo  3. Relancez ensuite ce fichier.
  start https://www.python.org/downloads/windows/
  pause
  exit /b 1
)

echo  [1/3] Installation des composants (quelques minutes la premiere fois)...
%PY% -m pip install --upgrade pip >nul
%PY% -m pip install PySide6 numpy manifold3d ezdxf pyinstaller || goto erreur

echo  [2/3] Compilation de l'executable...
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --collect-all manifold3d --collect-all ezdxf --name MiniCAD3D minicad3d.py || goto erreur

echo  [3/3] Finalisation...
copy /y "dist\MiniCAD3D.exe" "MiniCAD3D.exe" >nul || goto erreur
rmdir /s /q build >nul 2>&1
del /q MiniCAD3D.spec >nul 2>&1

echo.
echo  Termine ! MiniCAD3D.exe est pret dans ce dossier.
echo  Vous pouvez le copier ou vous voulez et le lancer d'un double-clic.
echo.
explorer /select,"%~dp0MiniCAD3D.exe"
pause
exit /b 0

:erreur
echo.
echo  Une erreur est survenue. Copiez le message ci-dessus et envoyez-le-moi.
pause
exit /b 1
