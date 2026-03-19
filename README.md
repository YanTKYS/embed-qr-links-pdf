# PDF QRコード リンク埋め込みツール

PDFファイル内のQRコードを自動検出し、デコードしたURLへのハイパーリンクを埋め込むWindows向けツールです。
閉域（オフライン）環境でも動作するEXEとして配布できます。

## 機能

- PDF内のQRコードを自動検出
- 複数の解像度（倍率）でスキャンし、検出漏れを低減
- 画像前処理（グレースケール・コントラスト強調・シャープネス）による精度向上
- 検出したQRコードの位置にクリック可能なハイパーリンクを埋め込み
- GUI / CLI 両対応

## 前提条件（ビルド環境）

- Python 3.9 以上
- Windows 10/11
- [Visual C++ Redistributable](https://learn.microsoft.com/ja-jp/cpp/windows/latest-supported-vc-redist) がインストール済み

## ビルド手順

### 1. 依存パッケージのインストールとEXEビルド

```bat
build.bat
```

を実行するだけで、依存パッケージのインストールからEXEビルドまで自動で行われます。

### 2. 手動でビルドする場合

```bat
pip install -r requirements.txt
pyinstaller embed_qr_links_pdf.spec --noconfirm
```

### 3. 出力

```
dist\EmbedQRLinksPDF\EmbedQRLinksPDF.exe
```

`dist\EmbedQRLinksPDF` フォルダごと閉域環境のWindows端末にコピーして使用します。

## 使い方

### GUI モード（ダブルクリック起動）

1. `EmbedQRLinksPDF.exe` をダブルクリック
2. 「参照...」から入力PDFファイルを選択
3. 出力ファイル名は自動生成されます（変更も可能）
4. 必要に応じてスキャン解像度を調整（デフォルト: `2.0, 3.0, 4.0`）
5. 「実行」をクリック

### CLI モード（コマンドライン）

```bat
EmbedQRLinksPDF.exe input.pdf
EmbedQRLinksPDF.exe input.pdf -o output.pdf
EmbedQRLinksPDF.exe input.pdf -z 2.0,3.0,4.0,5.0
```

## QRコードが検出されない場合

スキャン解像度を上げると検出率が向上します。

- GUI: 解像度の欄に `2.0, 3.0, 4.0, 5.0, 6.0` のように高倍率を追加
- CLI: `-z 2.0,3.0,4.0,5.0,6.0` オプションを指定

解像度を上げるとスキャン時間が増加します。

## 技術詳細

- **PDF操作**: PyMuPDF (fitz)
- **QRコード検出**: pyzbar (zbar)
- **画像処理**: Pillow
- **EXE化**: PyInstaller
- **GUI**: tkinter（Python標準ライブラリ）
