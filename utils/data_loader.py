"""CSV loading with validation. The raw file is read as text so nothing is altered on load."""
from __future__ import annotations

import io
from pathlib import Path
from typing import Union

import pandas as pd

from utils.config import resolve_data_path
from utils.data_cleaning import CleaningResult, DataValidationError, clean_dataset

Source = Union[str, Path, io.BytesIO, io.StringIO]


def load_raw(source: Source | None = None) -> pd.DataFrame:
    """Read the CSV exactly as stored (all columns as strings, BOM-safe)."""
    source = source if source is not None else resolve_data_path()
    if isinstance(source, (str, Path)) and not Path(source).exists():
        raise FileNotFoundError(
            f"Dataset not found at '{source}'. Place the CSV in the data/ folder or set SUPERMART_DATA_PATH.")
    try:
        raw = pd.read_csv(source, dtype=str, encoding="utf-8-sig", keep_default_na=True)
    except pd.errors.EmptyDataError as exc:
        raise DataValidationError("The file is empty.") from exc
    except UnicodeDecodeError:
        if hasattr(source, "seek"):
            source.seek(0)
        raw = pd.read_csv(source, dtype=str, encoding="latin-1")
    raw.columns = [str(c).strip().lstrip("﻿") for c in raw.columns]
    if raw.empty:
        raise DataValidationError("The file has headers but no records.")
    return raw


def load_dataset(source: Source | None = None) -> tuple[pd.DataFrame, CleaningResult]:
    """Return (raw dataframe, cleaning result)."""
    raw = load_raw(source)
    return raw, clean_dataset(raw)
