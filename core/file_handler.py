"""
core/file_handler.py
Handles loading CSV and Excel files into pandas DataFrames.
"""

import pandas as pd
import os


def load_file(filepath: str) -> pd.DataFrame:
    """
    Load a CSV or Excel file and return a pandas DataFrame.

    Args:
        filepath: Full path to the file.

    Returns:
        A pandas DataFrame containing the file data.

    Raises:
        ValueError: If file format is not supported.
        FileNotFoundError: If the file does not exist.
        Exception: For any other read errors.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    ext = os.path.splitext(filepath)[1].lower()

    if ext == ".csv":
        # Try common encodings to handle various CSV files
        for encoding in ["utf-8", "latin-1", "cp1252"]:
            try:
                df = pd.read_csv(filepath, encoding=encoding)
                return df
            except UnicodeDecodeError:
                continue
        raise ValueError("Could not decode CSV file. Try converting to UTF-8.")

    elif ext in [".xlsx", ".xls"]:
        df = pd.read_excel(filepath, engine="openpyxl")
        return df

    else:
        raise ValueError(
            f"Unsupported file format: '{ext}'. Please use .csv or .xlsx files."
        )


def get_file_info(df: pd.DataFrame, filepath: str) -> dict:
    """
    Return basic metadata about a loaded DataFrame.

    Args:
        df: The loaded DataFrame.
        filepath: Path to the original file.

    Returns:
        Dictionary with file name, rows, columns, size.
    """
    file_size = os.path.getsize(filepath)
    size_str = (
        f"{file_size / 1024:.1f} KB"
        if file_size < 1024 * 1024
        else f"{file_size / (1024*1024):.1f} MB"
    )

    return {
        "name": os.path.basename(filepath),
        "rows": len(df),
        "columns": len(df.columns),
        "size": size_str,
        "column_names": list(df.columns),
    }


def save_file(df: pd.DataFrame, filepath: str) -> None:
    """
    Save a DataFrame to CSV or Excel based on the file extension.

    Args:
        df: The cleaned DataFrame.
        filepath: Destination file path.

    Raises:
        ValueError: If file format is unsupported.
    """
    ext = os.path.splitext(filepath)[1].lower()

    if ext == ".csv":
        df.to_csv(filepath, index=False, encoding="utf-8-sig")
    elif ext in [".xlsx", ".xls"]:
        df.to_excel(filepath, index=False, engine="openpyxl")
    else:
        raise ValueError(f"Unsupported export format: '{ext}'")
