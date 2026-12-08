@echo off
setlocal
echo ================================================
echo   MiniMarket V^&T - Generando instalador
echo ================================================
echo.
echo Este script se corre UNA VEZ en un computador con Python,
echo para generar un instalador que despues se puede copiar a
echo cualquier otro computador SIN Python instalado.
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo No se encontro Python en este equipo.
    echo Instala Python 3.10 o superior desde https://www.python.org/downloads/
    echo ^(marca la casilla "Add Python to PATH" durante la instalacion^)
    echo y vuelve a correr este script.
    pause
    exit /b 1
)

echo [1/4] Creando entorno virtual en build_env...
python -m venv build_env
call build_env\Scripts\activate.bat

echo.
echo [2/4] Instalando dependencias ^(puede tardar unos minutos^)...
pip install --upgrade pip >nul
pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo Fallo la instalacion de dependencias. Revisa el error de arriba.
    pause
    exit /b 1
)

echo.
echo [3/4] Generando MiniMarketVT.exe con PyInstaller...
pyinstaller --noconfirm main.spec
if errorlevel 1 (
    echo.
    echo Fallo la generacion del ejecutable. Revisa el error de arriba.
    pause
    exit /b 1
)

echo.
echo [4/4] Generando el instalador ^(Setup.exe^) con Inno Setup...
where iscc >nul 2>nul
if errorlevel 1 (
    echo.
    echo No se encontro Inno Setup ^(iscc.exe^) en el PATH.
    echo Descargalo gratis desde https://jrsoftware.org/isdl.php e instalalo,
    echo despues corre este script de nuevo. O, si prefieres hacerlo a mano,
    echo abre installer.iss con el programa "Inno Setup Compiler" y presiona
    echo el boton Compilar.
    echo.
    echo Por ahora, el programa ya quedo listo en: dist\MiniMarketVT.exe
    echo ^(ese .exe ya funciona solo, sin Python; el instalador es solo
    echo  para que la instalacion sea "siguiente, siguiente, instalar"^)
    pause
    exit /b 0
)
iscc installer.iss

echo.
echo ================================================
echo   Listo! El instalador quedo en: salida\MiniMarketVT_Setup.exe
echo   Ese archivo es el que se copia y se entrega a otros
echo   computadores. No necesitan tener Python instalado.
echo ================================================
pause
