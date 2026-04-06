"""
core/cleaner.py
All data cleaning functions. Each function takes a DataFrame and returns a cleaned copy.
"""

import pandas as pd
from typing import List, Optional


def remove_duplicates(df: pd.DataFrame, columns: Optional[List[str]] = None) -> pd.DataFrame:
    """
    Remove duplicate rows from the DataFrame.

    Args:
        df: Input DataFrame.
        columns: Optional list of columns to check duplicates on.
                 If None, all columns are used.

    Returns:
        DataFrame with duplicates removed.
    """
    before = len(df)
    df = df.drop_duplicates(subset=columns if columns else None)
    after = len(df)
    print(f"[remove_duplicates] Removed {before - after} duplicate rows.")
    return df.reset_index(drop=True)


def trim_whitespace(df: pd.DataFrame, columns: Optional[List[str]] = None) -> pd.DataFrame:
    """
    Strip leading/trailing whitespace from string columns.

    Args:
        df: Input DataFrame.
        columns: Columns to trim. If None, all object (string) columns are trimmed.

    Returns:
        DataFrame with trimmed strings.
    """
    target_cols = columns if columns else df.select_dtypes(include=["object"]).columns.tolist()
    for col in target_cols:
        if col in df.columns and df[col].dtype == object:
            df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)
    print(f"[trim_whitespace] Trimmed {len(target_cols)} column(s).")
    return df


def convert_case(df: pd.DataFrame, mode: str, columns: Optional[List[str]] = None) -> pd.DataFrame:
    """
    Convert text case in string columns.

    Args:
        df: Input DataFrame.
        mode: One of 'upper', 'lower', 'title'.
        columns: Columns to convert. If None, all string columns are converted.

    Returns:
        DataFrame with converted text.
    """
    mode = mode.lower()
    if mode not in ("upper", "lower", "title"):
        raise ValueError(f"Invalid mode '{mode}'. Use 'upper', 'lower', or 'title'.")

    target_cols = columns if columns else df.select_dtypes(include=["object"]).columns.tolist()

    for col in target_cols:
        if col in df.columns and df[col].dtype == object:
            if mode == "upper":
                df[col] = df[col].apply(lambda x: x.upper() if isinstance(x, str) else x)
            elif mode == "lower":
                df[col] = df[col].apply(lambda x: x.lower() if isinstance(x, str) else x)
            elif mode == "title":
                df[col] = df[col].apply(lambda x: x.title() if isinstance(x, str) else x)

    print(f"[convert_case] Applied '{mode}' case to {len(target_cols)} column(s).")
    return df


def remove_empty_rows(df: pd.DataFrame) -> pd.DataFrame:
    """
    Remove rows where all values are NaN or empty strings.

    Args:
        df: Input DataFrame.

    Returns:
        DataFrame with empty rows removed.
    """
    before = len(df)
    # Replace empty strings with NaN for uniform detection
    df_check = df.replace(r"^\s*$", pd.NA, regex=True)
    df = df[~df_check.isnull().all(axis=1)].reset_index(drop=True)
    after = len(df)
    print(f"[remove_empty_rows] Removed {before - after} empty rows.")
    return df


def remove_empty_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Remove columns where all values are NaN or empty strings.

    Args:
        df: Input DataFrame.

    Returns:
        DataFrame with empty columns removed.
    """
    before = len(df.columns)
    df_check = df.replace(r"^\s*$", pd.NA, regex=True)
    df = df.loc[:, ~df_check.isnull().all(axis=0)]
    after = len(df.columns)
    print(f"[remove_empty_columns] Removed {before - after} empty columns.")
    return df


def apply_cleaning(df: pd.DataFrame, options: dict, columns: Optional[List[str]] = None) -> pd.DataFrame:
    """
    Apply all selected cleaning operations in a logical order.

    Args:
        df: Input DataFrame.
        options: Dictionary of booleans:
            - remove_duplicates: bool
            - trim_whitespace: bool
            - case_mode: str or None ('upper', 'lower', 'title', or None)
            - remove_empty_rows: bool
            - remove_empty_columns: bool
        columns: Optional list of columns to restrict cleaning to.

    Returns:
        Cleaned DataFrame.
    """
    df = df.copy()

    if options.get("remove_empty_rows"):
        df = remove_empty_rows(df)

    if options.get("remove_empty_columns"):
        df = remove_empty_columns(df)

    if options.get("trim_whitespace"):
        df = trim_whitespace(df, columns=columns)

    if options.get("case_mode"):
        df = convert_case(df, mode=options["case_mode"], columns=columns)

    if options.get("remove_duplicates"):
        df = remove_duplicates(df, columns=columns)

    return df
