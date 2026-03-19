"""
PDF内のQRコードを検出し、デコードしたURLへのハイパーリンクを埋め込むツール。
閉域Windows環境向けEXEとして配布可能。
"""

import os
import sys
import io

# PyInstaller EXE 環境では、バンドルされた DLL (libzbar-64.dll, libiconv.dll 等) を
# pyzbar がロードできるよう、実行ディレクトリを DLL 検索パスに追加する。
# ※ pyzbar を import する前に設定する必要がある。
if getattr(sys, 'frozen', False):
    _bundle_dir = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    if hasattr(os, 'add_dll_directory'):          # Python 3.8+
        os.add_dll_directory(_bundle_dir)
    os.environ['PATH'] = _bundle_dir + os.pathsep + os.environ.get('PATH', '')

import fitz  # PyMuPDF
from pyzbar.pyzbar import decode
from PIL import Image, ImageFilter, ImageEnhance
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import threading


# --- QRコード検出コアロジック ---

# 複数の解像度でスキャンし、検出漏れを防ぐ
DEFAULT_ZOOM_LEVELS = [2.0, 3.0, 4.0]


def preprocess_image(img):
    """画像を前処理してQRコード検出精度を向上させる。"""
    results = [img]

    # グレースケール変換
    gray = img.convert("L")
    results.append(gray)

    # コントラスト強調
    enhancer = ImageEnhance.Contrast(gray)
    high_contrast = enhancer.enhance(2.0)
    results.append(high_contrast)

    # シャープネス強調
    sharpened = gray.filter(ImageFilter.SHARPEN)
    results.append(sharpened)

    return results


def detect_qr_codes_in_page(page, zoom_levels=None, log_callback=None):
    """
    ページ内のQRコードを複数解像度・前処理で検出する。
    重複を除去して返す。

    Returns:
        list of dict: [{"url": str, "rect": fitz.Rect}, ...]
    """
    if zoom_levels is None:
        zoom_levels = DEFAULT_ZOOM_LEVELS

    def log(msg):
        if log_callback:
            log_callback(msg)

    found = {}  # url+rect_key -> {"url": ..., "rect": ...}

    for zoom in zoom_levels:
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        img_data = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_data))

        # 前処理バリエーションでスキャン
        variants = preprocess_image(img)
        for variant in variants:
            qrcodes = decode(variant)
            for qr in qrcodes:
                url = qr.data.decode("utf-8", errors="replace")
                # 座標を元の解像度に変換
                rect = fitz.Rect(
                    qr.rect.left / zoom,
                    qr.rect.top / zoom,
                    (qr.rect.left + qr.rect.width) / zoom,
                    (qr.rect.top + qr.rect.height) / zoom,
                )
                # 重複チェック (同じURLで近い座標は同一QRとみなす)
                key = f"{url}_{int(rect.x0)}_{int(rect.y0)}"
                if key not in found:
                    found[key] = {"url": url, "rect": rect}
                    log(f"     検出: {url} (zoom={zoom}x)")

    return list(found.values())


def embed_qr_links_in_pdf(input_pdf_path, output_pdf_path,
                           zoom_levels=None, log_callback=None):
    """
    PDFファイル内のQRコードを検出し、URLハイパーリンクを埋め込む。

    Args:
        input_pdf_path: 入力PDFファイルパス
        output_pdf_path: 出力PDFファイルパス
        zoom_levels: スキャン解像度のリスト
        log_callback: ログ出力用コールバック関数
    Returns:
        int: 検出・埋め込みしたリンクの総数
    """
    def log(msg):
        if log_callback:
            log_callback(msg)

    total_links = 0
    doc = None

    try:
        doc = fitz.open(input_pdf_path)
        log(f"処理を開始します: {input_pdf_path}")
        log(f"総ページ数: {len(doc)}")

        for page_num, page in enumerate(doc):
            log(f"\n--- {page_num + 1}/{len(doc)} ページ目 ---")

            qr_results = detect_qr_codes_in_page(
                page, zoom_levels=zoom_levels, log_callback=log
            )

            if not qr_results:
                log("   QRコードは見つかりませんでした。")
                continue

            log(f"   {len(qr_results)}個のQRコードを検出しました。")

            for qr in qr_results:
                link_annot = {
                    "kind": fitz.LINK_URI,
                    "from": qr["rect"],
                    "uri": qr["url"],
                }
                page.insert_link(link_annot)
                log(f"   リンク埋め込み完了: {qr['url']}")
                total_links += 1

        doc.save(output_pdf_path)
        log(f"\n処理が完了しました。合計 {total_links} 個のリンクを埋め込みました。")
        log(f"出力ファイル: {output_pdf_path}")

    except Exception as e:
        log(f"エラーが発生しました: {e}")
        raise
    finally:
        if doc:
            doc.close()

    return total_links


# --- GUI ---

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF QRコード リンク埋め込みツール")
        self.root.geometry("700x520")
        self.root.resizable(True, True)

        self._build_ui()

    def _build_ui(self):
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack(fill=tk.BOTH, expand=True)

        # 入力ファイル
        tk.Label(frame, text="入力PDFファイル:").grid(
            row=0, column=0, sticky="w", pady=2
        )
        self.input_var = tk.StringVar()
        tk.Entry(frame, textvariable=self.input_var, width=60).grid(
            row=0, column=1, padx=5, pady=2
        )
        tk.Button(frame, text="参照...", command=self._browse_input).grid(
            row=0, column=2, pady=2
        )

        # 出力ファイル
        tk.Label(frame, text="出力PDFファイル:").grid(
            row=1, column=0, sticky="w", pady=2
        )
        self.output_var = tk.StringVar()
        tk.Entry(frame, textvariable=self.output_var, width=60).grid(
            row=1, column=1, padx=5, pady=2
        )
        tk.Button(frame, text="参照...", command=self._browse_output).grid(
            row=1, column=2, pady=2
        )

        # 解像度設定
        tk.Label(frame, text="スキャン解像度(倍率):").grid(
            row=2, column=0, sticky="w", pady=2
        )
        self.zoom_var = tk.StringVar(value="2.0, 3.0, 4.0")
        tk.Entry(frame, textvariable=self.zoom_var, width=60).grid(
            row=2, column=1, padx=5, pady=2
        )
        tk.Label(frame, text="カンマ区切り").grid(
            row=2, column=2, sticky="w", pady=2
        )

        # 実行ボタン
        self.run_button = tk.Button(
            frame, text="実行", command=self._run, width=20, height=2
        )
        self.run_button.grid(row=3, column=0, columnspan=3, pady=10)

        # ログ表示
        tk.Label(frame, text="ログ:").grid(
            row=4, column=0, sticky="w", pady=2
        )
        self.log_text = scrolledtext.ScrolledText(
            frame, width=80, height=18, state=tk.DISABLED
        )
        self.log_text.grid(row=5, column=0, columnspan=3, pady=2, sticky="nsew")

        frame.rowconfigure(5, weight=1)
        frame.columnconfigure(1, weight=1)

    def _browse_input(self):
        path = filedialog.askopenfilename(
            title="入力PDFファイルを選択",
            filetypes=[("PDFファイル", "*.pdf"), ("すべてのファイル", "*.*")],
        )
        if path:
            self.input_var.set(path)
            # 出力ファイル名を自動生成
            base, ext = os.path.splitext(path)
            self.output_var.set(f"{base}_linked{ext}")

    def _browse_output(self):
        path = filedialog.asksaveasfilename(
            title="出力PDFファイルを指定",
            defaultextension=".pdf",
            filetypes=[("PDFファイル", "*.pdf")],
        )
        if path:
            self.output_var.set(path)

    def _log(self, msg):
        """スレッドセーフなログ出力。"""
        def _append():
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, msg + "\n")
            self.log_text.see(tk.END)
            self.log_text.config(state=tk.DISABLED)
        self.root.after(0, _append)

    def _run(self):
        input_path = self.input_var.get().strip()
        output_path = self.output_var.get().strip()

        if not input_path:
            messagebox.showerror("エラー", "入力PDFファイルを指定してください。")
            return
        if not os.path.isfile(input_path):
            messagebox.showerror("エラー", f"ファイルが見つかりません:\n{input_path}")
            return
        if not output_path:
            messagebox.showerror("エラー", "出力PDFファイルを指定してください。")
            return

        # 解像度パース
        try:
            zoom_levels = [
                float(z.strip())
                for z in self.zoom_var.get().split(",")
                if z.strip()
            ]
            if not zoom_levels:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "エラー", "解像度はカンマ区切りの数値で入力してください。\n例: 2.0, 3.0, 4.0"
            )
            return

        self.run_button.config(state=tk.DISABLED, text="処理中...")
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state=tk.DISABLED)

        def worker():
            try:
                count = embed_qr_links_in_pdf(
                    input_path, output_path,
                    zoom_levels=zoom_levels,
                    log_callback=self._log,
                )
                self.root.after(0, lambda: messagebox.showinfo(
                    "完了", f"処理が完了しました。\n{count}個のリンクを埋め込みました。\n\n出力: {output_path}"
                ))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror(
                    "エラー", f"処理中にエラーが発生しました:\n{e}"
                ))
            finally:
                self.root.after(0, lambda: self.run_button.config(
                    state=tk.NORMAL, text="実行"
                ))

        threading.Thread(target=worker, daemon=True).start()


def main_cli():
    """CUI実行用エントリーポイント。"""
    import argparse
    parser = argparse.ArgumentParser(
        description="PDF内のQRコードにハイパーリンクを埋め込みます。"
    )
    parser.add_argument("input_pdf", help="入力PDFファイルパス")
    parser.add_argument(
        "-o", "--output",
        help="出力PDFファイルパス (省略時は <入力ファイル名>_linked.pdf)",
    )
    parser.add_argument(
        "-z", "--zoom",
        default="2.0,3.0,4.0",
        help="スキャン解像度(カンマ区切り、デフォルト: 2.0,3.0,4.0)",
    )
    args = parser.parse_args()

    if args.output:
        output_path = args.output
    else:
        base, ext = os.path.splitext(args.input_pdf)
        output_path = f"{base}_linked{ext}"

    zoom_levels = [float(z.strip()) for z in args.zoom.split(",")]

    embed_qr_links_in_pdf(
        args.input_pdf, output_path,
        zoom_levels=zoom_levels,
        log_callback=print,
    )


def main():
    """メインエントリーポイント。引数があればCLI、なければGUIを起動。"""
    if len(sys.argv) > 1:
        main_cli()
    else:
        root = tk.Tk()
        App(root)
        root.mainloop()


if __name__ == "__main__":
    main()
