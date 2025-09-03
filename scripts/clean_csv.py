import re
import argparse
import pandas as pd
from pathlib import Path

SKIP_TITLES = {"shop on ebay", "explore more"}
RATING_TITLE_RE = re.compile(r"^\s*\d+(?:\.\d+)?\s+out of 5 stars", re.I)

def clean(input_path: str, output_path: str, drop_missing_price: bool = False):
    p = Path(input_path)
    if not p.exists() or p.stat().st_size == 0:
        print(f"[warn] Input CSV is empty or missing: {input_path}")
        Path(output_path).write_text("")
        return

    try:
        df = pd.read_csv(input_path)
    except Exception as e:
        print(f"[warn] Failed to read CSV: {e}")
        Path(output_path).write_text("")
        return

    if df.empty:
        print("[warn] Input CSV has zero rows.")
        Path(output_path).write_text("")
        return

    mask_url = df["url"].astype(str).str.contains(r"/itm/", na=False)
    titles = df["title"].astype(str).fillna("")
    mask_noise = (
        titles.str.lower().isin(SKIP_TITLES) |
        titles.str.contains(RATING_TITLE_RE)
    )
    mask = mask_url & (~mask_noise)
    if drop_missing_price and "price" in df.columns:
        mask = mask & df["price"].notna()

    out = df.loc[mask].copy()
    out.to_csv(output_path, index=False)
    print(f"Input rows: {len(df)} | Kept: {len(out)} | Saved -> {output_path}")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--out", dest="outp", required=True)
    p.add_argument("--drop-missing-price", action="store_true")
    args = p.parse_args()
    clean(args.inp, args.outp, args.drop_missing_price)
