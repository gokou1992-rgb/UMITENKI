# 七管区水路通報 各項キャプチャーツール

指定した七管区水路通報ページ URL を開き、ページ内の「◯項」を含む表を自動検出して、項目ごとにスクリーンショット保存する CLI ツールです。

## セットアップ

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

## 使い方

```bash
python notice_capture.py \
  'https://www1.kaiho.mlit.go.jp/TUHO/tuho/cgi/local_notice_display.cgi?KANKU=7&YEAR=2026&GOSU=11' \
  --output-dir out \
  --save-index
```

## 主なオプション

- `--table-selector` : 項目候補を抽出する CSS セレクタ（デフォルト `table`）
- `--item-pattern` : 項番号を抽出する正規表現（デフォルト `([0-9０-９]{1,4})\s*項`）
- `--wait-ms` : ページ読み込み後の待機時間（ミリ秒）
- `--save-index` : `index.json` も保存

## 補足

- ページ構造が変更された場合、`--table-selector` と `--item-pattern` を調整してください。
- 初回のみ `playwright install chromium` が必要です。
