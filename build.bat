@echo off
chcp 65001 >nul
echo ============================================
echo  PDF QRコード リンク埋め込みツール ビルド
echo ============================================
echo.

REM 依存パッケージのインストール
echo [1/2] 依存パッケージをインストール中...
pip install -r requirements.txt
if %ERRORLEVEL% neq 0 (
    echo エラー: pip install に失敗しました。
    pause
    exit /b 1
)
echo.

REM PyInstallerでEXEをビルド
echo [2/2] EXEをビルド中...
pyinstaller embed_qr_links_pdf.spec --noconfirm
if %ERRORLEVEL% neq 0 (
    echo エラー: ビルドに失敗しました。
    pause
    exit /b 1
)

echo.
echo ============================================
echo  ビルド完了！
echo  出力先: dist\EmbedQRLinksPDF\EmbedQRLinksPDF.exe
echo ============================================
pause
