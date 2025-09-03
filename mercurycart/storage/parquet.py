from pathlib import Path
from typing import Iterable
import pandas as pd
from mercurycart.models.product import Product

def save_parquet(items: Iterable[Product], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([it.model_dump() for it in items])
    df.to_parquet(path, index=False)
