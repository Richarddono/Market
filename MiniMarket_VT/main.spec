# -*- mode: python ; coding: utf-8 -*-
#
# Receta de PyInstaller para MiniMarket V&T.
# Genera un único MiniMarketVT.exe que no necesita tener Python
# instalado en el equipo donde se use. Se corre con:
#   pyinstaller --noconfirm main.spec
# (normalmente a través de build_installer.bat, no a mano).

from PyInstaller.utils.hooks import collect_submodules

hidden_imports = (
    collect_submodules("customtkinter")
    + collect_submodules("matplotlib.backends")
)

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('logo_boleta.png', '.'),
        ('minimarket.ico', '.'),
    ],
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='MiniMarketVT',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='minimarket.ico',
)
