# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for PDF QRコード リンク埋め込みツール

閉域Windows環境で動作するEXEを生成します。
pyzbarが依存するzbarのDLLを自動的にバンドルします。
"""

import os
import sys
from PyInstaller.utils.hooks import collect_dynamic_libs

block_cipher = None

# pyzbar が必要とする zbar DLL を収集
pyzbar_binaries = collect_dynamic_libs('pyzbar')

a = Analysis(
    ['embed_qr_links_pdf.py'],
    pathex=[],
    binaries=pyzbar_binaries,
    datas=[],
    hiddenimports=[
        'pyzbar.pyzbar',
        'PIL',
        'PIL.Image',
        'PIL.ImageFilter',
        'PIL.ImageEnhance',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='EmbedQRLinksPDF',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # GUIアプリのためコンソール非表示
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='EmbedQRLinksPDF',
)
