#!/usr/bin/env python3
"""Capture screenshots for each notice item from a 7th district navigation notice page."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import List

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


DEFAULT_ITEM_PATTERN = r"([0-9０-９]{1,4})\s*項"


def normalize_digits(text: str) -> str:
    trans = str.maketrans("０１２３４５６７８９", "0123456789")
    return text.translate(trans)


def slugify(text: str) -> str:
    text = normalize_digits(text)
    text = re.sub(r"\s+", "_", text)
    text = re.sub(r"[^0-9A-Za-z_\-一-龯ぁ-んァ-ヶー]+", "", text)
    return text.strip("_") or "item"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="指定URLのページを解析し、各項ごとの画像を保存します。"
    )
    parser.add_argument("url", help="対象ページのURL")
    parser.add_argument(
        "-o",
        "--output-dir",
        default="captures",
        help="画像保存先ディレクトリ (default: captures)",
    )
    parser.add_argument(
        "--table-selector",
        default="table",
        help="項目候補を拾うCSSセレクタ (default: table)",
    )
    parser.add_argument(
        "--item-pattern",
        default=DEFAULT_ITEM_PATTERN,
        help=r"項番号を抽出する正規表現。最初のキャプチャグループが項番号として使われます。",
    )
    parser.add_argument(
        "--wait-ms",
        type=int,
        default=3000,
        help="読み込み後に待機するミリ秒 (default: 3000)",
    )
    parser.add_argument(
        "--headless",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="ヘッドレス実行の有無 (default: true)",
    )
    parser.add_argument(
        "--save-index",
        action="store_true",
        help="抽出した項目メタデータ(index.json)も保存する",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        item_pattern = re.compile(args.item_pattern)
    except re.error as exc:
        print(f"[ERROR] item-pattern が不正です: {exc}", file=sys.stderr)
        return 2

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=args.headless)
        page = browser.new_page(viewport={"width": 1920, "height": 1080})

        try:
            page.goto(args.url, wait_until="domcontentloaded", timeout=60_000)
            page.wait_for_timeout(args.wait_ms)
        except PlaywrightTimeoutError:
            print("[ERROR] ページ読込がタイムアウトしました。", file=sys.stderr)
            browser.close()
            return 1

        selector = args.table_selector
        candidates = page.locator(selector)
        count = candidates.count()

        captured: List[dict] = []
        used_item_numbers: set[str] = set()

        for i in range(count):
            locator = candidates.nth(i)
            try:
                text = locator.inner_text(timeout=5000)
            except PlaywrightTimeoutError:
                continue

            compact = re.sub(r"\s+", " ", text).strip()
            if not compact:
                continue

            match = item_pattern.search(normalize_digits(compact))
            if not match:
                continue

            item_no = match.group(1)
            if item_no in used_item_numbers:
                continue

            used_item_numbers.add(item_no)
            filename = f"{int(item_no):03d}_{slugify(match.group(0))}.png" if item_no.isdigit() else f"{slugify(item_no)}.png"
            out_path = output_dir / filename

            try:
                locator.scroll_into_view_if_needed(timeout=5000)
                locator.screenshot(path=str(out_path))
            except PlaywrightTimeoutError:
                continue

            captured.append(
                {
                    "item": item_no,
                    "matched_text": match.group(0),
                    "file": filename,
                    "selector_index": i,
                }
            )
            print(f"[OK] 項 {item_no}: {out_path}")

        browser.close()

    if not captured:
        print(
            "[WARN] 項目を検出できませんでした。--table-selector や --item-pattern を調整してください。",
            file=sys.stderr,
        )
        return 1

    if args.save_index:
        index_file = output_dir / "index.json"
        index_file.write_text(json.dumps(captured, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK] index 出力: {index_file}")

    print(f"完了: {len(captured)} 件を保存しました。保存先: {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
