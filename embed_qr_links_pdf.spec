# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for PDF QRコード リンク埋め込みツール

閉域Windows環境で動作するEXEを生成します。
pyzbarが依存するzbarのDLLを自動的にバンドルします。
"""

import os
import sys
import glob
from PyInstaller.utils.hooks import collect_dynamic_libs

block_cipher = None

# pyzbar が必要とする zbar DLL を収集
pyzbar_binaries = collect_dynamic_libs('pyzbar')

# libiconv.dll は pyzbar/zbar の依存だが collect_dynamic_libs では拾えない場合がある。
# pyzbar パッケージディレクトリ、conda 環境、システム PATH 等から探索して追加する。
def _find_libiconv():
    """libiconv.dll を探索し、見つかれば (src, dest) のリストを返す。"""
    import importlib
    candidates = []

    # 1) pyzbar パッケージディレクトリ内を探す
    try:
        pyzbar_pkg = importlib.import_module('pyzbar')
        pkg_dir = os.path.dirname(pyzbar_pkg.__file__)
        candidates += glob.glob(os.path.join(pkg_dir, '**', 'libiconv*.dll'), recursive=True)
    except ImportError:
        pass

    # 2) PATH 上を探す
    for d in os.environ.get('PATH', '').split(os.pathsep):
        candidates += glob.glob(os.path.join(d, 'libiconv*.dll'))

    # 3) conda 環境の Library/bin を探す
    conda_prefix = os.environ.get('CONDA_PREFIX', '')
    if conda_prefix:
        candidates += glob.glob(os.path.join(conda_prefix, 'Library', 'bin', 'libiconv*.dll'))

    seen = set()
    result = []
    for path in candidates:
        name = os.path.basename(path).lower()
        if name not in seen:
            seen.add(name)
            result.append((path, '.'))
    return result

_iconv_bins = _find_libiconv()
if _iconv_bins:
    pyzbar_binaries += _iconv_bins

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
