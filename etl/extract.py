"""
extract.py – Handles reading raw CSV files from the data directory.
"""

import os
import pandas as pd
import logging

logger = logging.getLogger(__name__)


def extract_csv(filepath: str) -> pd.DataFrame:
    """
    Read a single CSV file into a DataFrame.

    Args:
        filepath: Absolute or relative path to the CSV file.

    Returns:
        Raw DataFrame.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file is empty.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"CSV file not found: {filepath}")

    df = pd.read_csv(filepath)

    if df.empty:
        raise ValueError(f"CSV file is empty: {filepath}")

    logger.info(f"Extracted {len(df)} rows from {filepath}")
    return df


def extract_all_csvs(data_dir: str) -> pd.DataFrame:
    """
    Read all CSV files in a directory and concatenate them into one DataFrame.

    Args:
        data_dir: Path to the directory containing CSV files.

    Returns:
        Combined DataFrame with a 'source_file' column added.
    """
    csv_files = [f for f in os.listdir(data_dir) if f.endswith(".csv")]

    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in directory: {data_dir}")

    frames = []
    for filename in csv_files:
        filepath = os.path.join(data_dir, filename)
        df = extract_csv(filepath)
        df["source_file"] = filename
        frames.append(df)

    combined = pd.concat(frames, ignore_index=True)
    logger.info(f"Extracted total {len(combined)} rows from {len(csv_files)} file(s).")
    return combined
