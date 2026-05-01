# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all

openpyxl_datas, openpyxl_binaries, openpyxl_hiddenimports = collect_all('openpyxl')
etxml_datas, etxml_binaries, etxml_hiddenimports = collect_all('et_xmlfile')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[] + openpyxl_binaries + etxml_binaries,
    datas=[] + openpyxl_datas + etxml_datas,
    hiddenimports=[
        'win32com',
        'win32com.client',
    ] + openpyxl_hiddenimports + etxml_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='ZLOLMM025',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
